"""
Financial governance tests (prompt §31): refund idempotency + ledger balance, refund uses the
policy version stored on the case (not today's), chargeback transition + compensating ledger
entry, EGP base currency, FX preserves source amount/currency, webhook idempotency.
"""

from decimal import Decimal

import pytest
from django.conf import settings

from apps.finance import governance
from apps.finance.models import (
    Chargeback,
    RefundCase,
    RefundPolicy,
    RefundPolicyVersion,
    base_currency,
)

pytestmark = pytest.mark.django_db


# ── Base currency ─────────────────────────────────────────────────────────────
@pytest.mark.unit
def test_base_currency_is_egp():
    assert settings.BASE_CURRENCY == "EGP"
    assert base_currency() == "EGP"


@pytest.mark.integration
def test_new_money_fields_default_to_egp(user):
    case = RefundCase.objects.create(user=user, amount_requested=Decimal("100.00"))
    assert case.currency == "EGP"  # new row picks up the configured base currency


# ── Refund policy versioning + evaluation ────────────────────────────────────
@pytest.mark.integration
def test_refund_uses_policy_version_stored_on_case(user):
    policy = RefundPolicy.objects.create(code="svc", engagement_type="service")
    v1 = RefundPolicyVersion.objects.create(
        policy=policy,
        semantic_version="1.0",
        rules={"in_progress": {"outcome": "partial_refund", "pct": 80}},
    )
    governance.publish_refund_policy(v1)
    # Case locked to v1 (80%).
    case = RefundCase.objects.create(
        user=user,
        amount_requested=Decimal("100.00"),
        policy_version=v1,
    )
    # A newer, stingier version is published later — must NOT affect this case.
    v2 = RefundPolicyVersion.objects.create(
        policy=policy,
        semantic_version="2.0",
        rules={"in_progress": {"outcome": "partial_refund", "pct": 10}},
    )
    governance.publish_refund_policy(v2)

    decision = governance.evaluate_refund(case, "in_progress")
    assert decision.amount == Decimal("80.00")  # v1 applied, not v2


@pytest.mark.integration
def test_refund_execution_is_idempotent_and_balances_ledger(user):
    case = RefundCase.objects.create(
        user=user,
        amount_requested=Decimal("100.00"),
        amount_approved=Decimal("100.00"),
        status="approved",
        order_reference="ORD-1",
    )
    a1 = governance.execute_refund(case)
    a2 = governance.execute_refund(case)  # second call must not double-refund
    assert a1.id == a2.id
    assert case.attempts.count() == 1
    # Ledger transaction posted + balanced (poster raises if unbalanced).
    from apps.finance.models import LedgerTransaction

    txn = LedgerTransaction.objects.get(reference=f"refund:{case.uuid}")
    debit = sum(e.debit for e in txn.entries.all())
    credit = sum(e.credit for e in txn.entries.all())
    assert debit == credit == Decimal("100.00")


# ── Chargebacks ────────────────────────────────────────────────────────────────
@pytest.mark.integration
def test_chargeback_illegal_transition_rejected():
    cb = Chargeback.objects.create(amount=Decimal("50.00"), status="received")
    with pytest.raises(ValueError):
        governance.transition_chargeback(cb, "won")  # cannot jump received → won


@pytest.mark.integration
def test_chargeback_lost_posts_compensating_ledger_entry():
    cb = Chargeback.objects.create(amount=Decimal("50.00"), status="received")
    governance.transition_chargeback(cb, "evidence_required")
    governance.transition_chargeback(cb, "responded")
    governance.transition_chargeback(cb, "lost")
    cb.refresh_from_db()
    assert cb.status == "lost"
    assert cb.ledger_transaction_ref  # compensating transaction recorded


# ── FX ──────────────────────────────────────────────────────────────────────────
@pytest.mark.integration
def test_fx_conversion_preserves_source_amount_and_currency():
    quote = governance.create_fx_quote("USD", "EGP", rate=Decimal("49.00"))
    conv = governance.convert(quote, Decimal("10.00"))
    # Source preserved exactly; destination computed; nothing silently mutated.
    assert conv.source_amount == Decimal("10.00")
    assert conv.source_currency == "USD"
    assert conv.destination_currency == "EGP"
    assert conv.destination_amount == Decimal("490.00")


@pytest.mark.integration
def test_fx_expired_quote_rejected():
    quote = governance.create_fx_quote("USD", "EGP", rate=Decimal("49.00"), ttl_minutes=-1)
    with pytest.raises(ValueError):
        governance.convert(quote, Decimal("10.00"))


# ── Webhook idempotency ──────────────────────────────────────────────────────────
@pytest.mark.integration
def test_webhook_ingest_is_idempotent():
    _, created1 = governance.ingest_webhook("stripe", "evt_123", signature_verified=True)
    _, created2 = governance.ingest_webhook("stripe", "evt_123", signature_verified=True)
    assert created1 is True
    assert created2 is False  # replayed event does not create a duplicate
    from apps.finance.models import PaymentWebhookEvent

    assert PaymentWebhookEvent.objects.filter(provider="stripe", event_id="evt_123").count() == 1
