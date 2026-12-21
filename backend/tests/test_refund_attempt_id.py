"""Refund attempt id and provider fee reaching the gateway (finance gaps, item 2)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.utils import timezone

from apps.finance import gateways, refunds
from apps.finance.models import (
    LedgerTransaction,
    PaymentIntent,
    RefundPolicy,
    RefundPolicyVersion,
)
from tests.factories import UserFactory
from tests.payments_helpers import make_project, make_provider

pytestmark = pytest.mark.django_db


def _paid_milestone(amount="100.00"):
    client = UserFactory()
    _, provider = make_provider()
    _, ms = make_project(client, provider, (amount,), fee="0.00")
    PaymentIntent.objects.create(
        amount=Decimal(amount),
        currency="EGP",
        status="succeeded",
        gateway="mock",
        reference="PAY-RF",
        milestone_uuid=ms[0].uuid,
    )
    return client, ms[0]


def _record_refunds(monkeypatch, fail_first=False):
    calls = []
    real = gateways.MockGateway.refund

    def spy(self, intent, amount, attempt_id=None):
        calls.append((amount, attempt_id))
        if fail_first and len(calls) == 1:
            raise RuntimeError("provider down")
        return real(self, intent, amount, attempt_id=attempt_id)

    monkeypatch.setattr(gateways.MockGateway, "refund", spy)
    return calls


def test_the_gateway_gets_a_stable_attempt_id_for_the_refund(monkeypatch):
    client, ms = _paid_milestone()
    calls = _record_refunds(monkeypatch)
    refunds.cancel_before_start(ms, client)
    assert calls == [(Decimal("100.00"), f"RFD-cancel-{ms.uuid.hex.upper()}")]
    # the id is the ledger reference of the refund posting
    assert LedgerTransaction.objects.filter(
        kind="refund", reference=f"RFD-cancel-{ms.uuid.hex.upper()}"
    ).exists()


def test_a_retry_after_a_provider_failure_sends_the_same_id_and_posts_once(monkeypatch):
    client, ms = _paid_milestone()
    calls = _record_refunds(monkeypatch, fail_first=True)
    with pytest.raises(RuntimeError):
        refunds.cancel_before_start(ms, client)
    assert not LedgerTransaction.objects.filter(kind="refund").exists()  # rolled back
    refunds.cancel_before_start(ms, client)
    assert len(calls) == 2 and calls[0][1] == calls[1][1]
    assert LedgerTransaction.objects.filter(kind="refund").count() == 1


def test_the_client_bearing_the_fee_gets_less_back_from_the_gateway(monkeypatch):
    policy = RefundPolicy.objects.create(code="ms-fee", engagement_type="milestone")
    RefundPolicyVersion.objects.create(
        policy=policy,
        semantic_version="1.0.0",
        status="published",
        published_at=timezone.now(),
        rules={"provider_fee": {"pct": "2.5", "bearer": "client"}},
    )
    client, ms = _paid_milestone()
    calls = _record_refunds(monkeypatch)
    refunds.cancel_before_start(ms, client)
    assert calls[0][0] == Decimal("97.50")
