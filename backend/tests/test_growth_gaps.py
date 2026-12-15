"""Spec 15 gap closing: staff referral review, the contract_signed funnel step."""

from __future__ import annotations

import uuid

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import step_up
from apps.accounts.models import Role
from apps.core.models import AuditLog, OutboxEvent
from apps.engagement.models import ContractRecord, Signature
from apps.engine import runner
from apps.engine.dispatch import event_payload
from apps.growth import analytics, referrals
from apps.growth.models import AnalyticsEvent, Referral, ReferralCode, ReferralStatus
from apps.legal import services as legal
from apps.legal.models import ConsentPurpose
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

LIST = "/api/v1/staff/growth/referrals"


def _held():
    referrer, referred = UserFactory(), UserFactory()
    code = ReferralCode.objects.create(user=referrer, code=uuid.uuid4().hex[:8].upper())
    return Referral.objects.create(
        code=code, referrer=referrer, referred=referred, status=ReferralStatus.HELD,
        flags=["device_reuse"],
    )  # fmt: skip


def _staff():
    admin = UserFactory(is_staff=True, role=Role.PLATFORM_ADMIN)
    c = APIClient()
    c.credentials(
        HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(admin).access_token}",
        HTTP_X_STEP_UP_TOKEN=step_up.issue(admin),
    )
    return admin, c


def test_staff_list_shows_held_referrals_only_to_staff_and_is_audited():
    held = _held()
    other = _held()
    Referral.objects.filter(pk=other.pk).update(status=ReferralStatus.PENDING)
    plain = APIClient()
    plain.credentials(
        HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(UserFactory()).access_token}"
    )
    assert plain.get(LIST).status_code == 403
    assert APIClient().get(LIST).status_code == 401
    admin, staff = _staff()
    rows = staff.get(LIST).json()["data"]["results"]
    assert [r["uuid"] for r in rows] == [str(held.uuid)]
    assert rows[0]["flags"] == ["device_reuse"]
    assert AuditLog.objects.filter(action="staff.growth.referrals.list", actor_id=str(admin.uuid))
    assert staff.get(LIST + "?status=nope").status_code == 400


def test_release_moves_to_pending_with_audit_and_reason():
    held = _held()
    admin, staff = _staff()
    url = f"{LIST}/{held.uuid}/review"
    assert staff.post(url, {"decision": "release"}, format="json").status_code == 400  # no reason
    resp = staff.post(url, {"decision": "release", "reason": "checked, same office"}, format="json")
    assert resp.status_code == 200
    held.refresh_from_db()
    assert held.status == ReferralStatus.PENDING and "released_by_staff" in held.flags
    row = AuditLog.objects.get(action="growth.referral.reviewed")
    assert row.before == {"status": "held"} and row.after == {"status": "pending"}
    assert row.reason == "checked, same office"


def test_reject_closes_it_and_a_second_review_is_refused():
    held = _held()
    _, staff = _staff()
    url = f"{LIST}/{held.uuid}/review"
    assert (
        staff.post(url, {"decision": "reject", "reason": "fraud"}, format="json").status_code == 200
    )
    held.refresh_from_db()
    assert held.status == ReferralStatus.REJECTED
    again = staff.post(url, {"decision": "release", "reason": "oops"}, format="json")
    assert again.status_code == 400
    held.refresh_from_db()
    assert held.status == ReferralStatus.REJECTED


def test_review_without_step_up_is_refused():
    held = _held()
    admin = UserFactory(is_staff=True, role=Role.PLATFORM_ADMIN)
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(admin).access_token}")
    resp = c.post(
        f"{LIST}/{held.uuid}/review", {"decision": "release", "reason": "ok ok"}, format="json"
    )
    assert resp.status_code == 403
    held.refresh_from_db()
    assert held.status == ReferralStatus.HELD


def test_review_held_refuses_a_pending_referral():
    held = _held()
    Referral.objects.filter(pk=held.pk).update(status=ReferralStatus.PENDING)
    held.refresh_from_db()
    with pytest.raises(referrals.ReferralError):
        referrals.review_held(held, "release")


# ── contract_signed funnel step ──────────────────────────────────────────────
def test_contract_signed_is_a_funnel_step_between_proposal_and_funded():
    steps = list(analytics.FUNNEL_STEPS)
    assert steps.index("proposal_sent") < steps.index("contract_signed") < steps.index("funded")
    assert analytics.SOURCE_EVENTS["contract.signed"] == "contract_signed"


def test_contract_signed_event_is_stored_for_the_signer_only_with_consent():
    signer, other = UserFactory(), UserFactory()
    legal.set_consent(signer, ConsentPurpose.COOKIE_ANALYTICS, True)
    contract = ContractRecord.objects.create(
        reference="C-9", title="Deal", owner_user=signer, provider_user=other
    )
    Signature.objects.create(contract=contract, user=signer, role="client", content_sha256="a" * 64)
    event = OutboxEvent.objects.create(
        event_type="contract.signed", aggregate_type="contract",
        aggregate_id=str(contract.uuid), payload={"role": "client"},
    )  # fmt: skip
    out = runner.execute("growth.capture_funnel_event", event_payload(event))
    assert out is not None
    rows = AnalyticsEvent.objects.all()
    assert [r.name for r in rows] == ["contract_signed"]
    assert rows[0].user_hash == analytics.user_hash(signer)


def test_contract_signed_without_a_signature_row_stores_nothing():
    contract = ContractRecord.objects.create(reference="C-8", title="Deal")
    event = OutboxEvent.objects.create(
        event_type="contract.signed", aggregate_type="contract",
        aggregate_id=str(contract.uuid), payload={"role": "client"},
    )  # fmt: skip
    runner.execute("growth.capture_funnel_event", event_payload(event))
    assert AnalyticsEvent.objects.count() == 0
