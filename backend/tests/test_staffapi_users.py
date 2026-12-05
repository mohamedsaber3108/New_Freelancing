"""FRL-ADM-04: staff users, organisations, verification queue, suspend and decision writes."""

from __future__ import annotations

import pytest
from django.db import connection
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import step_up
from apps.accounts.models import AccountStatus, Role, VerificationCase
from apps.core.models import AuditLog
from apps.talent.models import Provider
from tests.factories import MembershipFactory, OrganizationFactory, OrgRoleFactory, UserFactory

pytestmark = pytest.mark.django_db

BASE = "/api/v1/staff/"
PW = "testpass12345"


def _client(user=None, step=False):
    c = APIClient()
    if user is not None:
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
        if step:
            c.credentials(
                HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}",
                HTTP_X_STEP_UP_TOKEN=step_up.issue(user),
            )
    return c


def _staff(**kw):
    kw.setdefault("role", Role.PLATFORM_ADMIN)
    kw.setdefault("status", AccountStatus.ACTIVE)
    return UserFactory(is_staff=True, **kw)


def _target():
    return UserFactory(status=AccountStatus.ACTIVE, role=Role.FREELANCER)


def _case(user=None, **kw):
    kw.setdefault("tier", "identity")
    kw.setdefault("status", "pending")
    return VerificationCase.objects.create(user=user or _target(), **kw)


# ── reads: paging, filters, detail with organisations ──────────────────────────
def test_users_paging_and_filters():
    for _ in range(25):
        _target()
    client = _client(_staff())
    page1 = client.get(BASE + "users?page_size=10")
    assert page1.status_code == 200 and len(page1.data["results"]) == 10
    assert page1.data["count"] == 26
    assert len(client.get(BASE + "users?page_size=10&page=3").data["results"]) == 6
    assert client.get(BASE + "users?role=freelancer").data["count"] == 25
    assert client.get(BASE + "users?status=suspended").data["count"] == 0


def test_user_detail_lists_organisations():
    user = _target()
    org = OrganizationFactory(owner=user, name="Acme Ltd")
    MembershipFactory(user=user, organization=org, role=OrgRoleFactory(organization=org))
    resp = _client(_staff()).get(f"{BASE}users/{user.uuid}")
    assert resp.status_code == 200
    assert [o["name"] for o in resp.data["organisations"]] == ["Acme Ltd"]
    assert resp.data["organisations"][0]["is_owner"] is True


def test_organizations_list_and_filter():
    owner = _target()
    org = OrganizationFactory(owner=owner, name="Zed Co")
    MembershipFactory(user=owner, organization=org, role=OrgRoleFactory(organization=org))
    OrganizationFactory(owner=owner, name="Other")
    client = _client(_staff())
    resp = client.get(BASE + "organizations?q=zed")
    assert resp.status_code == 200 and resp.data["count"] == 1
    assert resp.data["results"][0]["member_count"] == 1
    assert AuditLog.objects.filter(action="staff.organizations.list").exists()


def test_verification_queue_defaults_to_pending_and_hides_evidence():
    pending = _case()
    _case(status="verified", tier="basic")
    resp = _client(_staff()).get(BASE + "verifications")
    assert resp.status_code == 200 and resp.data["count"] == 1
    assert resp.data["results"][0]["uuid"] == str(pending.uuid)
    assert "note" not in resp.data["results"][0]


def test_evidence_view_is_audited_each_time():
    staff = _staff()
    case = _case(note="passport scan ref 123")
    client = _client(staff)
    for _ in range(2):
        resp = client.get(f"{BASE}verifications/{case.uuid}/evidence")
        assert resp.status_code == 200 and resp.data["note"] == "passport scan ref 123"
    rows = AuditLog.objects.filter(
        action="staff.verifications.evidence_view", actor_id=str(staff.uuid)
    )
    assert rows.count() == 2
    assert "passport" not in str(rows.first().after)


# ── 401 / 403 ───────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("path", ["organizations", "verifications"])
def test_new_reads_401_and_403(path):
    assert _client().get(BASE + path).status_code == 401
    assert _client(UserFactory(role=Role.PLATFORM_ADMIN)).get(BASE + path).status_code == 403
    assert _client(_staff(role=Role.INDIVIDUAL_CLIENT)).get(BASE + path).status_code == 403


def _suspend_url(user, verb="suspend"):
    return f"{BASE}users/{user.uuid}/{verb}"


def test_writes_401_and_403():
    target = _target()
    case = _case()
    body = {"reason": "x"}
    dec = {"decision": "approve", "reason": "ok"}
    assert _client().post(_suspend_url(target), body, format="json").status_code == 401
    assert (
        _client().post(f"{BASE}verifications/{case.uuid}/decision", dec, format="json").status_code
        == 401
    )
    weak = _staff(role=Role.INDIVIDUAL_CLIENT)
    assert _client(weak, True).post(_suspend_url(target), body, format="json").status_code == 403
    resp = _client(weak, True).post(f"{BASE}verifications/{case.uuid}/decision", dec, format="json")
    assert resp.status_code == 403
    nonstaff = UserFactory(role=Role.PLATFORM_ADMIN)
    assert (
        _client(nonstaff, True).post(_suspend_url(target), body, format="json").status_code == 403
    )
    target.refresh_from_db()
    assert target.status == AccountStatus.ACTIVE


def test_mfa_claim_required_for_writes(settings):
    settings.STAFF_MFA_REQUIRED = True
    staff = _staff()
    resp = _client(staff, True).post(_suspend_url(_target()), {"reason": "x"}, format="json")
    assert resp.status_code == 403


# ── suspend / unsuspend ───────────────────────────────────────────────────────────
def test_suspend_requires_step_up():
    staff, target = _staff(), _target()
    resp = _client(staff).post(_suspend_url(target), {"reason": "fraud"}, format="json")
    assert resp.status_code == 403
    target.refresh_from_db()
    assert target.status == AccountStatus.ACTIVE and target.is_active
    assert not AuditLog.objects.filter(action="staff.users.suspend").exists()


def test_suspend_requires_reason():
    resp = _client(_staff(), True).post(_suspend_url(_target()), {}, format="json")
    assert resp.status_code == 400
    resp = _client(_staff(), True).post(_suspend_url(_target()), {"reason": "  "}, format="json")
    assert resp.status_code == 400


def test_suspend_blocks_login_hides_listing_and_is_reversible():
    staff, target = _staff(), _target()
    provider = Provider.objects.create(
        owner_user=target, provider_type="expert", slug="t-1", name="T One"
    )
    anon = APIClient()
    login = {"email": target.email, "password": PW}
    assert anon.post("/api/v1/auth/login", login, format="json").status_code == 200
    assert len(anon.get("/api/v1/providers").json()["data"]["results"]) == 1

    client = _client(staff, True)
    resp = client.post(_suspend_url(target), {"reason": "chargeback abuse"}, format="json")
    assert resp.status_code == 200
    assert resp.data["status"] == "suspended" and resp.data["is_active"] is False
    assert anon.post("/api/v1/auth/login", login, format="json").status_code == 400
    assert anon.get("/api/v1/providers").json()["data"]["results"] == []
    assert anon.get(f"/api/v1/providers/{provider.uuid}").status_code == 404
    row = AuditLog.objects.get(action="staff.users.suspend")
    assert row.actor_id == str(staff.uuid) and row.reason == "chargeback abuse"
    assert row.before == {"status": "active", "is_active": True}
    assert row.after == {"status": "suspended", "is_active": False}

    resp = client.post(_suspend_url(target, "unsuspend"), {"reason": "appeal won"}, format="json")
    assert resp.status_code == 200
    assert anon.post("/api/v1/auth/login", login, format="json").status_code == 200
    assert len(anon.get("/api/v1/providers").json()["data"]["results"]) == 1
    row = AuditLog.objects.get(action="staff.users.unsuspend")
    assert row.before["status"] == "suspended" and row.after["status"] == "active"


def test_suspend_own_account_refused():
    staff = _staff()
    resp = _client(staff, True).post(_suspend_url(staff), {"reason": "x"}, format="json")
    assert resp.status_code == 403
    staff.refresh_from_db()
    assert staff.is_active and staff.status == AccountStatus.ACTIVE


def test_suspend_wrong_state_is_409():
    client = _client(_staff(), True)
    target = _target()
    assert (
        client.post(_suspend_url(target, "unsuspend"), {"reason": "x"}, format="json").status_code
        == 409
    )
    client.post(_suspend_url(target), {"reason": "x"}, format="json")
    assert client.post(_suspend_url(target), {"reason": "x"}, format="json").status_code == 409


def test_suspend_unknown_user_404():
    resp = _client(_staff(), True).post(
        BASE + "users/00000000-0000-0000-0000-000000000000/suspend", {"reason": "x"}, format="json"
    )
    assert resp.status_code == 404


# ── verification decision ─────────────────────────────────────────────────────────
def _decide(client, case, **body):
    return client.post(f"{BASE}verifications/{case.uuid}/decision", body, format="json")


def test_decision_requires_step_up():
    case = _case()
    resp = _decide(_client(_staff()), case, decision="approve", reason="ok")
    assert resp.status_code == 403
    case.refresh_from_db()
    assert case.status == "pending"


def test_decision_requires_reason_and_valid_choice():
    client = _client(_staff(), True)
    case = _case()
    assert _decide(client, case, decision="approve").status_code == 400
    assert _decide(client, case, decision="approve", reason="").status_code == 400
    assert _decide(client, case, decision="maybe", reason="x").status_code == 400
    case.refresh_from_db()
    assert case.status == "pending"


def test_approve_writes_audit_with_before_after():
    staff = _staff()
    case = _case()
    resp = _decide(_client(staff, True), case, decision="approve", reason="ID matches")
    assert resp.status_code == 200 and resp.data["status"] == "verified"
    case.refresh_from_db()
    assert case.status == "verified"
    row = AuditLog.objects.get(action="staff.verifications.decide")
    assert row.actor_id == str(staff.uuid) and row.reason == "ID matches"
    assert row.before["status"] == "pending" and row.after["status"] == "verified"
    assert row.resource_id == str(case.uuid)


def test_reject_keeps_evidence_note_and_audits_reason():
    case = _case(note="blurry photo")
    resp = _decide(_client(_staff(), True), case, decision="reject", reason="Photo unreadable")
    assert resp.status_code == 200 and resp.data["status"] == "rejected"
    case.refresh_from_db()
    assert case.status == "rejected" and case.note == "blurry photo"
    row = AuditLog.objects.get(action="staff.verifications.decide")
    assert row.after["status"] == "rejected" and row.reason == "Photo unreadable"
    assert "blurry" not in str(row.before) + str(row.after)


# ── parallel decisions: row lock means exactly one winner ─────────────────────────
def _race(fn):
    import threading

    from django.db import connection

    out = []

    def run():
        try:
            out.append(fn())
        finally:
            connection.close()

    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return sorted(out)


# Run with DATABASE_URL pointing at PostgreSQL to execute the parallel tests.
@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="row locks need PostgreSQL; SQLite cannot run parallel writers",
)
@pytest.mark.django_db(transaction=True)
def test_parallel_decisions_one_200_one_409_one_audit_row():
    staff = _staff()
    case = _case()
    codes = _race(
        lambda: _decide(_client(staff, True), case, decision="approve", reason="ok").status_code
    )
    assert codes == [200, 409]
    assert AuditLog.objects.filter(action="staff.verifications.decide").count() == 1


# Run with DATABASE_URL pointing at PostgreSQL to execute the parallel tests.
@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="row locks need PostgreSQL; SQLite cannot run parallel writers",
)
@pytest.mark.django_db(transaction=True)
def test_parallel_suspends_one_200_one_409_one_audit_row():
    staff = _staff()
    target = _target()
    codes = _race(
        lambda: _client(staff, True)
        .post(_suspend_url(target), {"reason": "x"}, format="json")
        .status_code
    )
    assert codes == [200, 409]
    assert AuditLog.objects.filter(action="staff.users.suspend").count() == 1


def test_decision_on_own_case_refused_and_decided_case_is_409():
    staff = _staff()
    own = _case(user=staff)
    client = _client(staff, True)
    assert _decide(client, own, decision="approve", reason="x").status_code == 403
    other = _case()
    assert _decide(client, other, decision="approve", reason="x").status_code == 200
    assert _decide(client, other, decision="reject", reason="x").status_code == 409
    own.refresh_from_db()
    assert own.status == "pending"
