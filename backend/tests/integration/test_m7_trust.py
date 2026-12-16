"""M7 integration: trust profile, reviews, reputation, and the full trust chain
(milestone -> QA -> accept -> outcome -> proof -> reputation)."""

from datetime import date
from decimal import Decimal

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tests.factories import UserFactory

pytestmark = pytest.mark.integration


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


@pytest.fixture
def funded_project(db):
    """A project with a provider and one milestone, escrow funded in the ledger."""
    from apps.engagement.models import Deliverable, Milestone, Project, ProjectOutcome
    from apps.finance import ledger
    from apps.finance.models import AccountType
    from apps.talent.models import Provider

    client = UserFactory(role="individual_client")
    provider_user = UserFactory(role="freelancer")
    provider = Provider.objects.create(
        owner_user=provider_user,
        provider_type="freelancer",
        slug="ada",
        name="Ada Dev",
        rating=0,
        review_count=0,
    )
    project = Project.objects.create(
        client_user=client,
        provider=provider,
        reference="PRJ-T1",
        name="Trust build",
        client_name=client.email,
        provider_name="Ada Dev",
        engagement_type="project",
        state="in_progress",
        health="healthy",
        progress=50,
        currency="USD",
        budget_amount=Decimal("10000"),
        started_at=date(2026, 8, 1),
        due_at=date(2026, 10, 1),
    )
    m = Milestone.objects.create(
        project=project,
        name="Phase 1",
        amount=Decimal("5000"),
        currency="USD",
        payment="funded",
        acceptance="in_review",
        progress=90,
        position=0,
    )
    Deliverable.objects.create(project=project, milestone=m, name="Build", status="in_review")
    ProjectOutcome.objects.create(
        project=project,
        metric="Conversion",
        baseline="2%",
        target="3%",
        current="3.2%",
        acceptance="measuring",
    )
    # Seed escrow so release has funds.
    escrow = ledger.get_account("escrow", AccountType.ASSET)
    liab = ledger.get_account("client_funds", AccountType.LIABILITY, user=client)
    ledger.post(
        "SEED",
        [(escrow, Decimal("5000"), Decimal("0")), (liab, Decimal("0"), Decimal("5000"))],
        kind="escrow",
    )
    return client, provider, provider_user, project, m


def test_trust_profile_shape(db):
    user = UserFactory()
    resp = _auth(user).get("/api/v1/platform/trust")
    assert resp.status_code == 200
    data = resp.json()["data"]
    for key in ("score", "tier", "explanation", "factors", "tracks"):
        assert key in data
    assert len(data["tracks"]) >= 1
    for t in data["tracks"]:
        assert set(t.keys()) >= {"id", "name", "description", "status", "requirements"}


def test_reputation_empty_for_non_provider(db):
    user = UserFactory()
    data = _auth(user).get("/api/v1/freelancer/reputation").json()["data"]
    assert data["score"] == 0
    assert data["reviews"] == []


def test_milestone_accept_runs_full_chain(funded_project):
    client, provider, provider_user, project, m = funded_project
    resp = _auth(client).post(
        "/api/v1/engagement/milestone-accept",
        {"milestoneId": str(m.uuid), "measured": "3.2%"},
        format="json",
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["qa"]["status"] == "passed"
    assert data["accepted"] is True
    assert data["projectState"] == "accepted"  # only milestone -> project accepted
    assert data["outcome"]["status"] == "verified"  # 3.2% >= 3% target
    assert data["proof"].startswith("POW-")
    assert data["reputation"]["score"] >= 0

    # Side effects: milestone released, escrow moved to provider earnings, proof + reputation exist.
    m.refresh_from_db()
    assert m.acceptance == "accepted" and m.payment == "released"
    from apps.finance import ledger

    assert ledger.account_balance("provider_earnings", user=provider_user) == Decimal("5000.00")
    assert provider.proofs_of_work.count() == 1
    assert provider.reputation_snapshots.count() == 1


def test_only_client_can_accept(funded_project):
    client, provider, provider_user, project, m = funded_project
    intruder = UserFactory()
    resp = _auth(intruder).post(
        "/api/v1/engagement/milestone-accept", {"milestoneId": str(m.uuid)}, format="json"
    )
    # A user who cannot see the project gets 404, so ids are not revealed.
    assert resp.status_code == 404


def test_submit_review_updates_reputation(funded_project):
    """Spec 09: a review needs a completed contract and is hidden until both sides submit.
    (Before: any user could review any project at once. The old test sent one review on an
    in-progress project and read it back straight away.)"""
    client, provider, provider_user, project, m = funded_project
    criteria = {
        "quality": 5,
        "communication": 4,
        "timeliness": 5,
        "value": 4,
        "would_rehire": 5,
    }
    early = _auth(client).post(
        "/api/v1/platform/review-submit",
        {"projectId": str(project.uuid), "criteria": criteria, "body": "Excellent delivery"},
        format="json",
    )
    assert early.status_code == 409  # contract not completed yet
    project.state = "accepted"
    project.save(update_fields=["state"])
    resp = _auth(client).post(
        "/api/v1/platform/review-submit",
        {"projectId": str(project.uuid), "criteria": criteria, "body": "Excellent delivery"},
        format="json",
    )
    assert resp.status_code == 200
    assert "id" in resp.json()["data"]
    # Double-blind: the provider has not reviewed yet, so the client review is still hidden.
    rep = _auth(provider_user).get("/api/v1/freelancer/reputation").json()["data"]
    assert rep["reviews"] == []
    back = _auth(provider_user).post(
        "/api/v1/platform/review-submit",
        {"projectId": str(project.uuid), "criteria": criteria, "body": "Great client"},
        format="json",
    )
    assert back.status_code == 200
    rep = _auth(provider_user).get("/api/v1/freelancer/reputation").json()["data"]
    assert len(rep["reviews"]) == 1
    assert rep["reviews"][0]["rating"] == 4.6
    # One contract only: no public number yet.
    assert rep["dss"]["visible"] is False and rep["score"] == 0


def test_review_subjects_lists_accepted_projects(funded_project):
    client, provider, provider_user, project, m = funded_project
    project.state = "accepted"
    project.save(update_fields=["state"])
    subjects = _auth(client).get("/api/v1/platform/reviews").json()["data"]["results"]
    assert len(subjects) == 1
    assert subjects[0]["counterparty"] == "Ada Dev"
