"""P1: Stripe gateway selection, charge (mocked SDK), webhook settlement, mock stays default."""

import sys
import types
from decimal import Decimal

import pytest
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


def _intent(amount="100.00"):
    from apps.finance.models import PaymentIntent, PaymentStatus

    return PaymentIntent.objects.create(
        reference="PAY-T", amount=Decimal(amount), currency="USD", status=PaymentStatus.PROCESSING
    )


def test_default_gateway_is_mock():
    from apps.finance import gateways

    assert gateways.get_gateway().name == "mock"


@override_settings(PAYMENT_GATEWAY="stripe", STRIPE_SECRET_KEY="sk_test_x")
def test_stripe_selected_when_configured():
    from apps.finance import gateways

    assert gateways.get_gateway().name == "stripe"


@override_settings(PAYMENT_GATEWAY="stripe", STRIPE_SECRET_KEY="sk_test_x")
def test_stripe_charge_creates_intent(monkeypatch):
    # Inject a fake `stripe` module so no real SDK/network is needed.
    fake = types.ModuleType("stripe")

    class _PI:
        @staticmethod
        def create(**kwargs):
            return {"id": "pi_123", "status": "succeeded"}

    fake.PaymentIntent = _PI
    fake.Refund = types.SimpleNamespace(create=lambda **k: {"id": "re_1"})
    monkeypatch.setitem(sys.modules, "stripe", fake)

    from apps.finance import gateways
    from apps.finance.models import PaymentStatus

    settled = gateways.get_gateway().charge(_intent())
    assert settled.gateway == "stripe"
    assert settled.gateway_ref == "pi_123"
    assert settled.status == PaymentStatus.SUCCEEDED


@override_settings(PAYMENT_GATEWAY="stripe", STRIPE_SECRET_KEY="")
def test_stripe_without_key_raises():
    from apps.finance import gateways

    with pytest.raises(RuntimeError):
        gateways.get_gateway().charge(_intent())


@override_settings(STRIPE_WEBHOOK_ALLOW_UNSIGNED=True)
def test_stripe_async_intent_settled_by_webhook(monkeypatch):
    from apps.finance.models import PaymentIntent, PaymentStatus

    pi = PaymentIntent.objects.create(
        reference="PAY-W",
        amount=Decimal("50"),
        currency="USD",
        status=PaymentStatus.PROCESSING,
        gateway="stripe",
        gateway_ref="pi_async",
    )
    api = APIClient()
    # No webhook secret set -> body is trusted directly (dev mode).
    with TestCase.captureOnCommitCallbacks(execute=True):  # the engine is queued on commit
        resp = api.post(
            "/api/v1/webhooks/stripe",
            {
                "id": "evt_async",
                "type": "payment_intent.succeeded",
                "data": {"object": {"id": "pi_async", "amount": 5000, "currency": "usd"}},
            },
            format="json",
        )
    assert resp.status_code == 200
    pi.refresh_from_db()
    assert pi.status == PaymentStatus.SUCCEEDED


def test_full_commerce_flow_still_works_on_mock(db):
    """Regression: default mock gateway keeps the M5 flow green."""
    from apps.finance import commerce, pricing

    quote = pricing.build_quote({"base": 1000, "currency": "USD", "weeks": 4})
    contract = commerce.build_contract(
        {"quote": quote, "providerName": "P", "engagement": "E", "blueprint": {"milestones": []}}
    )
    checkout = commerce.build_checkout({"contract": contract, "quote": quote})
    funding = commerce.fund_order(
        {
            "checkoutId": checkout["id"],
            "method": "card",
            "providerName": "P",
            "engagement": "E",
            "amount": quote["total"],
            "currency": "USD",
        }
    )
    assert funding["projectId"].startswith("PRJ-")
