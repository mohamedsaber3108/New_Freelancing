"""P0 money and access: accept a milestone once, only by the right people; requests are private."""

from datetime import date
from decimal import Decimal

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.engagement.models import ClientRequest, Milestone, Project
from apps.finance import ledger
from apps.finance.models import AccountType, LedgerTransaction
from apps.organizations.models import Membership, Organization, OrgRole
from apps.talent.models import Provider
from apps.trust.models import Acceptance
from tests.factories import UserFactory

pytestmark = pytest.mark.integration

ACCEPT = "/api/v1/engagement/milestone-accept"


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _project(client=None, organization=None, payment="funded", slug="ada"):
    provider_user = UserFactory(role="freelancer")
    provider = Provider.objects.create(
        owner_user=provider_user, provider_type="freelancer", slug=slug, name="Ada Dev"
    )
    project = Project.objects.create(
        client_user=client,
        organization=organization,
        provider=provider,
        reference=f"PRJ-{slug}",
        name="Build",
        state="in_progress",
        currency="USD",
        budget_amount=Decimal("5000"),
        started_at=date(2026, 8, 1),
    )
    milestone = Milestone.objects.create(
        project=project,
        name="Phase 1",
        amount=Decimal("5000"),
        currency="USD",
        payment=payment,
        acceptance="in_review",
        position=0,
    )
    # Escrow is funded for the client who owns the money.
    payer = client or (organization.owner if organization else UserFactory())
    escrow = ledger.get_account("escrow", AccountType.ASSET)
    liability = ledger.get_account("client_funds", AccountType.LIABILITY, user=payer)
    ledger.post(
        f"SEED-{slug}",
        [(escrow, Decimal("5000"), Decimal("0")), (liability, Decimal("0"), Decimal("5000"))],
        kind="escrow",
    )
    return provider_user, project, milestone


def _accept(user, milestone):
    return _auth(user).post(ACCEPT, {"milestoneId": str(milestone.uuid)}, format="json")


def _releases():
    return LedgerTransaction.objects.filter(kind="release").count()


def _org_with_member(permissions):
    owner = UserFactory()
    org = Organization.objects.create(name="Acme", owner=owner)
    role = OrgRole.objects.create(
        organization=org, key="custom", label="Custom", permissions=permissions
    )
    member = UserFactory()
    Membership.objects.create(user=member, organization=org, role=role, status="active")
    return owner, org, member


# ── Requirement 1: exactly once ─────────────────────────────────────────────
def test_second_accept_pays_nothing_more(db):
    client = UserFactory()
    provider_user, project, milestone = _project(client)
    assert _accept(client, milestone).status_code == 200
    assert _releases() == 1
    earned = ledger.account_balance("provider_earnings", user=provider_user)

    again = _accept(client, milestone)
    assert again.status_code == 200
    assert again.json()["data"]["alreadyAccepted"] is True
    assert _releases() == 1
    assert Acceptance.objects.filter(milestone=milestone).count() == 1
    assert ledger.account_balance("provider_earnings", user=provider_user) == earned
    project.refresh_from_db()
    assert project.paid_amount == Decimal("5000")


def test_unfunded_milestone_is_409_and_posts_nothing(db):
    client = UserFactory()
    _, _, milestone = _project(client, payment="unfunded")
    resp = _accept(client, milestone)
    assert resp.status_code == 409
    assert resp.json()["code"] == "MILESTONE_NOT_FUNDED"
    assert _releases() == 0
    assert Acceptance.objects.count() == 0


def test_engine_called_twice_still_pays_once(db):
    """The engine itself is safe, not only the view."""
    from apps.trust import engines

    client = UserFactory()
    _, _, milestone = _project(client)
    first = engines.accept_milestone(milestone, user=client)
    second = engines.accept_milestone(Milestone.objects.get(pk=milestone.pk), user=client)
    assert first.pk == second.pk
    assert _releases() == 1


def test_release_reference_uses_the_full_id(db):
    client = UserFactory()
    _, _, milestone = _project(client)
    _accept(client, milestone)
    ref = LedgerTransaction.objects.get(kind="release").reference
    assert ref == f"REL-{milestone.uuid.hex.upper()}"


# ── Requirement 2: only the right people ────────────────────────────────────
def test_unrelated_user_gets_404_not_403(db):
    client = UserFactory()
    _, _, milestone = _project(client)
    assert _accept(UserFactory(), milestone).status_code == 404
    assert _releases() == 0


def test_provider_can_see_but_not_accept(db):
    client = UserFactory()
    provider_user, _, milestone = _project(client)
    assert _accept(provider_user, milestone).status_code == 403
    assert _releases() == 0


def test_project_without_client_or_organization_cannot_be_accepted(db):
    provider_user, _, milestone = _project(client=None)
    # The provider sees the project but nobody may accept it.
    assert _accept(provider_user, milestone).status_code == 403
    assert _accept(UserFactory(), milestone).status_code == 404
    assert _releases() == 0
    assert milestone.__class__.objects.get(pk=milestone.pk).acceptance == "in_review"


def test_org_member_needs_both_permissions(db):
    _, org, member = _org_with_member(["milestone.accept"])
    _, _, milestone = _project(organization=org)
    assert _accept(member, milestone).status_code == 403
    assert _releases() == 0


def test_org_member_with_both_permissions_can_accept(db):
    _, org, member = _org_with_member(["milestone.accept", "payment.release"])
    _, _, milestone = _project(organization=org)
    assert _accept(member, milestone).status_code == 200
    assert _releases() == 1


def test_removed_org_member_cannot_accept(db):
    _, org, member = _org_with_member(["milestone.accept", "payment.release"])
    Membership.objects.filter(user=member).update(status="removed")
    _, _, milestone = _project(organization=org)
    assert _accept(member, milestone).status_code == 404


# ── Requirement 5: requests are private ─────────────────────────────────────
def _request(owner=None, organization=None):
    return ClientRequest.objects.create(
        owner_user=owner,
        organization=organization,
        reference="R-1",
        title="Shop",
        status="matching",
        clarifications=[{"id": "q1", "question": "Budget?", "answer": ""}],
    )


def _detail(user, req):
    return _auth(user).get(f"/api/v1/org/requests/{req.uuid}")


def _answer(user, req):
    return _auth(user).post(
        "/api/v1/org/request-answer",
        {"id": str(req.uuid), "questionId": "q1", "answer": "5000"},
        format="json",
    )


def test_other_user_cannot_read_a_request(db):
    req = _request(owner=UserFactory())
    assert _detail(UserFactory(), req).status_code == 404


def test_owner_can_read_and_answer(db):
    owner = UserFactory()
    req = _request(owner=owner)
    assert _detail(owner, req).status_code == 200
    assert _answer(owner, req).status_code == 200


def test_other_user_cannot_answer_and_nothing_changes(db):
    req = _request(owner=UserFactory())
    assert _answer(UserFactory(), req).status_code == 404
    req.refresh_from_db()
    assert req.clarifications[0]["answer"] == ""


def test_org_member_reads_but_needs_permission_to_answer(db):
    _, org, viewer = _org_with_member([])
    req = _request(organization=org)
    assert _detail(viewer, req).status_code == 200
    assert _answer(viewer, req).status_code == 403
    _, org2, writer = _org_with_member(["engagement.create"])
    req2 = _request(organization=org2)
    assert _answer(writer, req2).status_code == 200


def test_bad_request_id_is_404(db):
    resp = _auth(UserFactory()).get("/api/v1/org/requests/not-a-uuid")
    assert resp.status_code == 404
