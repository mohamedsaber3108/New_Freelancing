"""M6 integration: project workspace, client requests, disputes, contracts, freelancer projects,
engagement interview/proposal builders."""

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
def project_for(db):
    def _make(user):
        from apps.engagement.models import Deliverable, Milestone, Project, ProjectOutcome, QACheck

        p = Project.objects.create(
            client_user=user,
            reference="PRJ-1",
            name="Checkout rebuild",
            client_name="Acme",
            provider_name="Ada Dev",
            engagement_type="project",
            state="in_progress",
            health="at_risk",
            health_explanation="One milestone late",
            progress=45,
            summary="Rebuild checkout",
            currency="USD",
            budget_amount=Decimal("20000"),
            paid_amount=Decimal("8000"),
            started_at=date(2026, 8, 1),
            due_at=date(2026, 10, 1),
        )
        Milestone.objects.create(
            project=p,
            name="Phase 1",
            amount=Decimal("10000"),
            payment="released",
            acceptance="accepted",
            progress=100,
            position=0,
        )
        Milestone.objects.create(
            project=p,
            name="Phase 2",
            amount=Decimal("10000"),
            payment="funded",
            acceptance="in_review",
            progress=40,
            position=1,
        )
        Deliverable.objects.create(project=p, name="Design", status="accepted", reviewer="Acme")
        QACheck.objects.create(project=p, label="Accessibility", status="passed", detail="WCAG AA")
        ProjectOutcome.objects.create(
            project=p,
            metric="Conversion",
            baseline="2%",
            target="3%",
            current="2.4%",
            confidence=0.7,
            acceptance="measuring",
        )
        return p

    return _make


def test_org_projects_workspace_shape(project_for):
    user = UserFactory()
    project_for(user)
    resp = _auth(user).get("/api/v1/org/projects")
    assert resp.status_code == 200
    results = resp.json()["data"]["results"]
    assert len(results) == 1
    w = results[0]
    for key in (
        "id",
        "name",
        "client",
        "provider",
        "health",
        "progress",
        "milestones",
        "deliverables",
        "qa",
        "risks",
        "aiPm",
        "contract",
        "finance",
        "outcome",
        "changeRequests",
        "tasks",
        "dependencies",
    ):
        assert key in w
    assert len(w["milestones"]) == 2
    assert w["milestones"][0]["amount"] == "$10,000"
    assert w["milestones"][0]["payment"] == "released"
    assert w["qa"][0]["check"] == "Accessibility"
    assert w["outcome"]["metric"] == "Conversion"
    assert w["finance"]["payouts"] == "$8,000"


def test_org_project_detail(project_for):
    user = UserFactory()
    p = project_for(user)
    resp = _auth(user).get(f"/api/v1/org/projects/{p.uuid}")
    assert resp.status_code == 200
    assert resp.json()["data"]["id"] == str(p.uuid)


def test_projects_are_ownership_filtered(project_for):
    owner = UserFactory()
    other = UserFactory()
    project_for(owner)
    resp = _auth(other).get("/api/v1/org/projects")
    assert resp.json()["data"]["results"] == []


def test_open_dispute(project_for):
    user = UserFactory()
    p = project_for(user)
    api = _auth(user)
    resp = api.post(
        "/api/v1/org/dispute-open",
        {"project": str(p.uuid), "reason": "Deliverable not accepted"},
        format="json",
    )
    assert resp.status_code == 200
    d = resp.json()["data"]
    assert d["status"] == "open"
    assert d["reason"] == "Deliverable not accepted"
    # Appears in the dispute list.
    assert len(api.get("/api/v1/org/disputes").json()["data"]["results"]) == 1


def test_client_request_answer_clarification(db):
    user = UserFactory()
    from apps.engagement.models import ClientRequest

    r = ClientRequest.objects.create(
        owner_user=user,
        reference="REQ-1",
        title="Need MVP",
        clarifications=[{"id": "q1", "question": "Budget?", "answer": ""}],
    )
    api = _auth(user)
    resp = api.post(
        "/api/v1/org/request-answer",
        {"id": str(r.uuid), "questionId": "q1", "answer": "$20k"},
        format="json",
    )
    assert resp.status_code == 200
    clar = resp.json()["data"]["clarifications"]
    assert clar[0]["answer"] == "$20k"


def test_platform_contracts(db):
    user = UserFactory()
    from apps.engagement.models import ContractRecord

    ContractRecord.objects.create(
        owner_user=user,
        reference="CTR-1",
        title="Build",
        counterparty="Ada Dev",
        status="active",
        contract_type="Fixed",
        value_amount=Decimal("20000"),
        currency="USD",
        scope=["Build feature"],
        milestones=[
            {"id": "m1", "name": "P1", "amount": "$10,000", "due": "2026-10-01", "status": "funded"}
        ],
    )
    api = _auth(user)
    contracts = api.get("/api/v1/platform/contracts").json()["data"]["results"]
    assert len(contracts) == 1
    assert contracts[0]["value"] == "$20,000"
    assert contracts[0]["status"] == "active"


def test_freelancer_projects(project_for, db):
    from apps.engagement.models import Project
    from apps.talent.models import Provider

    provider_user = UserFactory(role="freelancer")
    provider = Provider.objects.create(
        owner_user=provider_user, provider_type="freelancer", slug="ada", name="Ada Dev"
    )
    Project.objects.create(
        provider=provider,
        reference="PRJ-2",
        name="API build",
        client_name="Beta",
        engagement_type="project",
        state="qa",
        progress=70,
        health="healthy",
        budget_amount=Decimal("15000"),
        paid_amount=Decimal("7500"),
    )
    resp = _auth(provider_user).get("/api/v1/freelancer/projects")
    assert resp.status_code == 200
    results = resp.json()["data"]["results"]
    assert len(results) == 1
    assert results[0]["state"] == "qa"
    assert results[0]["health"] == "on_track"  # healthy -> on_track mapping
    assert results[0]["budget"] == 15000.0


def test_engagement_interview_kit(db):
    api = APIClient()
    resp = api.post(
        "/api/v1/engagement/interview",
        {
            "candidate": {"id": "c1", "name": "Ada"},
            "brief": {"goal": "Build API", "skills": ["Python", "Django"]},
        },
        format="json",
    )
    assert resp.status_code == 200
    kit = resp.json()["data"]
    assert kit["candidateName"] == "Ada"
    assert len(kit["questions"]) >= 3
    assert sum(s["weight"] for s in kit["scorecard"]) == 100


def test_engagement_proposal_draft(db):
    api = APIClient()
    resp = api.post(
        "/api/v1/engagement/proposal",
        {
            "candidate": {"id": "c1", "name": "Ada", "indicativePrice": 12000},
            "brief": {"goal": "Build API", "skills": ["Python"], "currency": "USD"},
            "blueprint": {
                "scope": ["Build"],
                "deliverables": ["Ship"],
                "weeks": 8,
                "milestones": [{"name": "P1", "weeks": 4}],
                "budget": {"high": 15000},
            },
        },
        format="json",
    )
    assert resp.status_code == 200
    draft = resp.json()["data"]
    for key in (
        "id",
        "candidateId",
        "scope",
        "approach",
        "timeline",
        "price",
        "currency",
        "assumptions",
        "exclusions",
        "risks",
        "deliverables",
        "validUntil",
    ):
        assert key in draft
    assert draft["price"] == 15000.0


def test_freelancer_generate_proposal(db):
    user = UserFactory(role="freelancer")
    resp = _auth(user).post(
        "/api/v1/freelancer/proposals/generate",
        {"opportunityId": "opp1", "tone": "confident"},
        format="json",
    )
    assert resp.status_code == 200
    doc = resp.json()["data"]
    assert doc["opportunityId"] == "opp1"
    assert doc["status"] == "draft"


def test_fund_spawns_delivery_project(db):
    """M6 exit criterion: hire -> fund -> project appears in /org/projects with milestones."""
    user = UserFactory(role="individual_client")
    api = _auth(user)
    quote = api.post(
        "/api/v1/engagement/quote", {"base": 6000, "currency": "USD", "weeks": 8}, format="json"
    ).json()["data"]
    blueprint = {
        "scope": ["Build"],
        "deliverables": ["Ship"],
        "milestones": [
            {"name": "P1", "weeks": 4, "payoutPct": 50, "acceptance": "ok"},
            {"name": "P2", "weeks": 4, "payoutPct": 50, "acceptance": "ok"},
        ],
    }
    contract = api.post(
        "/api/v1/engagement/contract",
        {
            "quote": quote,
            "providerName": "Ada Dev",
            "engagement": "Build feature",
            "blueprint": blueprint,
        },
        format="json",
    ).json()["data"]
    checkout = api.post(
        "/api/v1/engagement/checkout", {"contract": contract, "quote": quote}, format="json"
    ).json()["data"]
    funding = api.post(
        "/api/v1/engagement/fund",
        {
            "checkoutId": checkout["id"],
            "method": "card",
            "providerName": "Ada Dev",
            "engagement": "Build feature",
            "amount": quote["total"],
            "currency": "USD",
        },
        format="json",
    ).json()["data"]
    assert funding["projectId"].startswith("PRJ-")

    projects = api.get("/api/v1/org/projects").json()["data"]["results"]
    match = [p for p in projects if p["name"] == "Build feature"]
    assert len(match) == 1
    assert len(match[0]["milestones"]) == 2
    assert match[0]["milestones"][0]["payment"] == "funded"
