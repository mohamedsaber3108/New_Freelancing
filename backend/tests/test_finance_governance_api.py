"""
Finance governance API + provider + reconciliation tests (prompt §17/§19/§26/§27/§29).
"""

from decimal import Decimal

import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Role
from apps.core.models import MakerChecker
from apps.finance import gateways, governance
from apps.finance.models import Chargeback, PaymentIntent, PaymentStatus, RefundCase
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _client(user):
    from rest_framework.test import APIClient

    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _finance_admin():
    return UserFactory(email="finadmin@usam.test", role=Role.PLATFORM_ADMIN, is_staff=True)


# ── Refund API (state only via services) ──────────────────────────────────────
@pytest.mark.integration
def test_refund_create_and_list_owner(user):
    client = _client(user)
    res = client.post("/api/v1/refunds", {"amountRequested": "100.00"}, format="json")
    assert res.status_code == 201
    assert res.json()["data"]["currency"] == "EGP"
    lst = client.get("/api/v1/refunds")
    assert lst.json()["data"]["count"] == 1


@pytest.mark.security
def test_refund_approve_requires_finance_permission(user):
    case = RefundCase.objects.create(user=user, amount_requested=Decimal("100"))
    # Ordinary user cannot approve.
    res = _client(user).post(f"/api/v1/refunds/{case.uuid}/approve", {}, format="json")
    assert res.status_code == 403


@pytest.mark.integration
def test_refund_approve_execute_flow_finance_admin(user):
    admin = _finance_admin()
    case = RefundCase.objects.create(user=user, amount_requested=Decimal("100"))
    client = _client(admin)
    approved = client.post(
        f"/api/v1/refunds/{case.uuid}/approve", {"engagementState": "before_work"}, format="json"
    )
    assert approved.status_code == 200
    assert approved.json()["data"]["amountApproved"] == "100.00"
    # Executing a refund moves money: it needs a recent step-up (T5).
    proof = client.post("/api/v1/auth/step-up", {"password": "testpass12345"}, format="json")
    executed = client.post(
        f"/api/v1/refunds/{case.uuid}/execute",
        {"reason": "customer asked"},
        format="json",
        HTTP_X_STEP_UP_TOKEN=proof.json()["data"]["stepUpToken"],
    )
    # Spec 12: the first admin only opens a request; a different admin approves it.
    assert executed.status_code == 202
    case.refresh_from_db()
    assert case.status == "approved"
    row = MakerChecker.objects.get(resource_id=str(case.uuid))
    assert row.status == "pending" and row.maker == admin


# ── Chargeback API ────────────────────────────────────────────────────────────
@pytest.mark.security
def test_chargeback_list_requires_finance_permission(user):
    assert _client(user).get("/api/v1/chargebacks").status_code == 403


@pytest.mark.integration
def test_chargeback_transition_api(user):
    admin = _finance_admin()
    cb = Chargeback.objects.create(amount=Decimal("50"), status="received")
    client = _client(admin)
    r1 = client.post(
        f"/api/v1/chargebacks/{cb.uuid}/transition/evidence_required", {}, format="json"
    )
    assert r1.status_code == 200
    # Illegal jump rejected.
    r2 = client.post(f"/api/v1/chargebacks/{cb.uuid}/transition/won", {}, format="json")
    assert r2.status_code == 409


# ── Mock payment provider (deterministic) ─────────────────────────────────────
@pytest.mark.integration
def test_mock_gateway_success_and_deterministic_failure():
    gw = gateways.get_gateway("mock")
    ok = PaymentIntent.objects.create(reference="ok:1", amount=Decimal("10"), currency="EGP")
    gw.charge(ok)
    ok.refresh_from_db()
    assert ok.status == PaymentStatus.SUCCEEDED

    bad = PaymentIntent.objects.create(reference="fail:1", amount=Decimal("10"), currency="EGP")
    gw.charge(bad)
    bad.refresh_from_db()
    assert bad.status == PaymentStatus.FAILED


@pytest.mark.integration
def test_mock_gateway_refund_failure_is_deterministic():
    gw = gateways.get_gateway("mock")
    intent = PaymentIntent.objects.create(
        reference="failrf:1", amount=Decimal("10"), currency="EGP"
    )
    with pytest.raises(RuntimeError):
        gw.refund(intent, Decimal("10"))


@pytest.mark.integration
def test_mock_gateway_webhook_signature():
    gw = gateways.get_gateway("mock")
    assert gw.verify_webhook({"X-Mock-Signature": "valid"}, b"{}") is True
    assert gw.verify_webhook({"X-Mock-Signature": "nope"}, b"{}") is False


# ── Webhook idempotency (hardening) ───────────────────────────────────────────
@pytest.mark.integration
def test_webhook_duplicate_is_idempotent():
    _, c1 = governance.ingest_webhook("mock", "evt_1", signature_verified=True)
    _, c2 = governance.ingest_webhook("mock", "evt_1", signature_verified=True)
    assert c1 is True and c2 is False


# ── Reconciliation ────────────────────────────────────────────────────────────
@pytest.mark.integration
def test_reconciliation_matching_and_mismatches():
    PaymentIntent.objects.create(reference="P1", amount=Decimal("100"), currency="EGP")
    PaymentIntent.objects.create(reference="P2", amount=Decimal("50"), currency="EGP")
    provider_records = [
        {"reference": "P1", "provider_reference": "x1", "amount": "100", "currency": "EGP"},
        {"reference": "P2", "provider_reference": "x2", "amount": "999", "currency": "EGP"},
        {"reference": "P3", "provider_reference": "x3", "amount": "10", "currency": "EGP"},
    ]
    run = governance.reconcile("mock", provider_records)
    types = set(run.mismatches.values_list("mismatch_type", flat=True))
    assert "amount_mismatch" in types  # P2
    assert "missing_internal" in types  # P3
    assert run.status == "completed"


@pytest.mark.integration
def test_reconciliation_does_not_mutate_ledger():
    from apps.finance.models import LedgerTransaction

    PaymentIntent.objects.create(reference="P9", amount=Decimal("100"), currency="EGP")
    before = LedgerTransaction.objects.count()
    governance.reconcile("mock", [])  # provider missing everything
    assert LedgerTransaction.objects.count() == before  # investigation only, no auto-correct
