"""SV-01 / ADMIN 4.3: services wait for staff approval; staff decisions are audited."""

import uuid
from datetime import datetime, timedelta

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.models import AuditLog
from apps.marketplace.models import ModerationDecision, Service, ServiceStatus
from apps.talent.models import ProfileVisibility, Provider
from tests.factories import UserFactory

pytestmark = pytest.mark.integration

QUEUE = "/api/v1/staff/moderation/services"
SAVE = "/api/v1/freelancer/services/save"


def _client(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _freelancer(slug):
    user = UserFactory(role="freelancer")
    prov = Provider.objects.create(
        owner_user=user,
        provider_type="freelancer",
        slug=slug,
        name=slug,
        visibility=ProfileVisibility.MARKETPLACE,
    )
    return user, prov


@pytest.fixture
def owner(db):
    return _freelancer("owner-one")


@pytest.fixture
def staff(db):
    return UserFactory(role="platform_admin", is_staff=True)


def _submit(user, title="Logo design"):
    c = _client(user)
    sid = c.post(SAVE, {"title": title}, format="json").json()["data"]["id"]
    resp = c.post(SAVE, {"id": sid, "status": "published"}, format="json")
    return sid, resp.json()["data"]


def _decide(staff_user, sid, action, reason=""):
    return _client(staff_user).post(
        f"{QUEUE}/{sid}/decision", {"action": action, "reason": reason}, format="json"
    )


def _public_count():
    return len(APIClient().get("/api/v1/services").json()["data"]["results"])


def test_new_service_hidden_until_approved(owner, staff):
    user, _ = owner
    sid, data = _submit(user)
    assert data["status"] == "review"
    assert _public_count() == 0
    resp = _decide(staff, sid, "approve")
    assert resp.status_code == 200
    assert Service.objects.get(uuid=sid).status == ServiceStatus.PUBLISHED
    assert _public_count() == 1
    row = ModerationDecision.objects.get(service_uuid=sid)
    assert (row.action, row.from_status, row.to_status) == ("approve", "review", "published")
    assert row.reviewer_id == staff.id
    assert AuditLog.objects.filter(action="service.moderation.approve", resource_id=sid).exists()


def test_reject_needs_reason_and_owner_sees_it_then_resubmits(owner, staff):
    user, _ = owner
    sid, _ = _submit(user)
    assert _decide(staff, sid, "reject").status_code == 400
    assert Service.objects.get(uuid=sid).status == ServiceStatus.REVIEW
    assert _decide(staff, sid, "reject", "Add 3 clear deliverables").status_code == 200
    detail = _client(user).get(f"/api/v1/freelancer/services/{sid}").json()["data"]
    assert detail["status"] == "draft"
    assert detail["moderation"]["action"] == "reject"
    assert detail["moderation"]["reason"] == "Add 3 clear deliverables"
    assert _public_count() == 0
    # Resubmit goes back to the queue.
    again = _client(user).post(SAVE, {"id": sid, "status": "published"}, format="json")
    assert again.json()["data"]["status"] == "review"
    assert _decide(staff, sid, "approve").status_code == 200
    assert ModerationDecision.objects.filter(service_uuid=sid).count() == 2


def test_owner_sees_bilingual_in_review_and_rejected_states(owner, staff):
    user, _ = owner
    sid, data = _submit(user)
    assert data["moderation"]["state"] == {
        "key": "in_review",
        "labelEn": "In review",
        "labelAr": "قيد المراجعة",
        "reason": "",
    }
    _decide(staff, sid, "reject", "Add 3 clear deliverables")
    state = (
        _client(user)
        .get(f"/api/v1/freelancer/services/{sid}")
        .json()["data"]["moderation"]["state"]
    )
    assert state["key"] == "rejected"
    assert state["labelEn"] == "Rejected: Add 3 clear deliverables"
    assert state["labelAr"] == "مرفوض: Add 3 clear deliverables"
    listed = _client(user).get("/api/v1/freelancer/services").json()["data"]["results"]
    assert listed[0]["moderation"]["state"]["key"] == "rejected"
    # A resubmit shows "In review" again, not the old rejection.
    again = _client(user).post(SAVE, {"id": sid, "status": "published"}, format="json")
    assert again.json()["data"]["moderation"]["state"]["key"] == "in_review"
    _decide(staff, sid, "approve")
    live = _client(user).get(f"/api/v1/freelancer/services/{sid}").json()["data"]
    assert live["moderation"]["state"] is None


def test_hide_and_restore_keep_content(owner, staff):
    user, _ = owner
    sid, _ = _submit(user)
    _decide(staff, sid, "approve")
    assert _decide(staff, sid, "hide").status_code == 400  # reason required
    assert _decide(staff, sid, "hide", "Reported as copied").status_code == 200
    svc = Service.objects.get(uuid=sid)
    assert svc.status == ServiceStatus.PAUSED and svc.title == "Logo design"
    assert _public_count() == 0
    assert _decide(staff, sid, "restore").status_code == 200
    assert _public_count() == 1


def test_audit_actor_is_the_staff_user_for_every_decision(owner, staff):
    user, _ = owner
    sid, _ = _submit(user, "Audit one")
    _decide(staff, sid, "reject", "Add detail")
    _client(user).post(SAVE, {"id": sid, "status": "published"}, format="json")
    _decide(staff, sid, "approve")
    _decide(staff, sid, "hide", "Copied")
    _decide(staff, sid, "restore")
    rows = AuditLog.objects.filter(resource_id=sid, action__startswith="service.moderation.")
    assert {r.action.rsplit(".", 1)[1] for r in rows} == {"approve", "reject", "hide", "restore"}
    assert {(r.actor_id, r.actor_type) for r in rows} == {(str(staff.uuid), "user")}


def test_restore_refused_when_owner_paused_it(owner, staff):
    user, prov = owner
    svc = Service.objects.create(
        provider=prov, slug="paused-by-owner", title="P", status=ServiceStatus.PAUSED
    )
    assert _decide(staff, str(svc.uuid), "restore").status_code == 409


def test_wrong_state_is_409_and_unknown_is_404(owner, staff):
    user, prov = owner
    svc = Service.objects.create(provider=prov, slug="d1", title="D", status=ServiceStatus.DRAFT)
    assert _decide(staff, str(svc.uuid), "approve").status_code == 409
    assert _decide(staff, str(uuid.uuid4()), "approve").status_code == 404
    assert _decide(staff, str(svc.uuid), "delete").status_code == 400


def test_non_staff_gets_403_everywhere(owner):
    user, prov = owner
    sid, _ = _submit(user)
    other, _ = _freelancer("other-two")
    for who in (user, other, UserFactory(role="individual_client")):
        c = _client(who)
        assert c.get(QUEUE).status_code == 403
        assert _decide(who, sid, "approve").status_code == 403
    assert APIClient().get(QUEUE).status_code in (401, 403)
    assert Service.objects.get(uuid=sid).status == ServiceStatus.REVIEW
    assert not ModerationDecision.objects.exists()


def test_owner_cannot_publish_directly_or_read_other_owners_reason(owner, staff):
    user, _ = owner
    sid, data = _submit(user)
    assert data["status"] == "review"
    _decide(staff, sid, "reject", "Not clear")
    other, _ = _freelancer("other-three")
    assert _client(other).get(f"/api/v1/freelancer/services/{sid}").status_code == 404
    # Another owner cannot overwrite it through save either (own-services scope).
    resp = _client(other).post(SAVE, {"id": sid, "title": "Hijack"}, format="json")
    assert Service.objects.get(uuid=sid).title == "Logo design"
    assert resp.status_code == 200  # creates their own new service, never touches this one


def test_queue_lists_review_oldest_first_and_filters(owner, staff):
    user, _ = owner
    a, _ = _submit(user, "First")
    b, _ = _submit(user, "Second")
    rows = _client(staff).get(QUEUE).json()["data"]["results"]
    assert [r["id"] for r in rows] == [a, b]
    assert rows[0]["providerName"] == "owner-one"
    due = datetime.fromisoformat(rows[0]["reviewDueAt"])
    sub = datetime.fromisoformat(rows[0]["submittedAt"])
    assert due - sub == timedelta(hours=48)  # default SERVICE_REVIEW_TARGET_HOURS
    assert _client(staff).get(f"{QUEUE}?status=draft").status_code == 400
    _decide(staff, a, "approve")
    pub = _client(staff).get(f"{QUEUE}?status=published").json()["data"]["results"]
    assert [r["id"] for r in pub] == [a]
    assert pub[0]["lastDecision"]["action"] == "approve"


def test_setting_off_publishes_directly(owner, settings):
    settings.SERVICE_APPROVAL_REQUIRED = False
    user, _ = owner
    _, data = _submit(user)
    assert data["status"] == "published"
