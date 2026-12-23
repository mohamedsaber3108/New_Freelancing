"""
Payment gateway abstraction (spec 09: provider-abstracted payments).

A PaymentGateway settles a PaymentIntent behind a stable interface.
- MockGateway (DEFAULT) — deterministic, in-process, no external calls. Keeps the full commerce
  flow correct and testable offline; used in dev/test and whenever no real gateway is configured.
- PaymobGateway (apps.finance.paymob) — Egypt, selected with PAYMENT_GATEWAY=paymob. Off by default.
- MpgsGateway (apps.finance.mpgs) — Egypt, Bank of Alexandria, PAYMENT_GATEWAY=mpgs. Off by default.
- StripeGateway — real provider, selected via PAYMENT_GATEWAY=stripe + STRIPE_SECRET_KEY. On any
  configuration/transport error it degrades safely (raises a clear error to the caller rather
  than silently succeeding — money must never be faked).

Selection: a PaymentProviderConfig row for the currency, else the PAYMENT_GATEWAY setting.
"""

from __future__ import annotations

import logging
import uuid as uuidlib
from decimal import Decimal

from django.conf import settings

from .models import PaymentIntent, PaymentStatus

logger = logging.getLogger(__name__)


def _move(intent: PaymentIntent, transition: str) -> None:
    """Run an intent transition if the machine allows it from the current state.

    A provider that reports the state we are already in changes nothing. A transition the
    machine refuses (for example refunding a payment that never succeeded) is left alone.
    """
    from django_fsm import can_proceed

    method = getattr(intent, transition)
    if can_proceed(method):
        method()


class PaymentGateway:
    name = "base"

    def charge(self, intent: PaymentIntent) -> PaymentIntent:  # pragma: no cover - interface
        raise NotImplementedError

    def refund(
        self, intent: PaymentIntent, amount: Decimal, attempt_id: str | None = None
    ) -> PaymentIntent:  # pragma: no cover
        """`attempt_id` is our stable id for this refund. Sending it again must not refund twice."""
        raise NotImplementedError


class MockGateway(PaymentGateway):
    """
    Deterministic in-process gateway for dev/test (spec §17). Behaviour is driven by the intent's
    reference prefix so tests are fully deterministic (no randomness):
      - "fail:"   → failed payment
      - "failrf:" → refund fails
      everything else → success.
    Also exposes webhook verify/normalize + payout helpers for the hardened webhook flow.
    """

    name = "mock"

    def _should_fail(self, intent: PaymentIntent) -> bool:
        return (intent.reference or "").startswith("fail:")

    def charge(self, intent: PaymentIntent) -> PaymentIntent:
        intent.gateway = self.name
        intent.gateway_ref = f"mock_{uuidlib.uuid4().hex[:16]}"
        _move(intent, "fail" if self._should_fail(intent) else "succeed")
        intent.save(update_fields=["gateway", "gateway_ref", "status", "updated_at"])
        return intent

    def refund(
        self, intent: PaymentIntent, amount: Decimal, attempt_id: str | None = None
    ) -> PaymentIntent:
        if (intent.reference or "").startswith("failrf:"):
            raise RuntimeError("Mock refund failure (deterministic).")
        if amount >= intent.amount:  # a part-refund leaves the payment itself as it was
            _move(intent, "refund")
            intent.save(update_fields=["status", "updated_at"])
        return intent

    # ── Extended provider contract (deterministic, no network) ──────────────
    def get_payment_status(self, gateway_ref: str) -> str:
        intent = PaymentIntent.objects.filter(gateway_ref=gateway_ref).first()
        return intent.status if intent else "unknown"

    def verify_webhook(self, headers: dict, body: bytes | str) -> bool:
        """Deterministic signature check for tests: header 'X-Mock-Signature' must equal 'valid'."""
        return (headers or {}).get("X-Mock-Signature") == "valid"

    def normalize_webhook(self, payload: dict) -> dict:
        """Map a provider payload to the canonical shape used by domain services."""
        return {
            "event_id": payload.get("id", ""),
            "event_type": payload.get("type", ""),
            "amount": payload.get("amount"),
            "currency": payload.get("currency", ""),
            "gateway_ref": payload.get("payment_intent", ""),
        }

    def create_payout(self, reference: str, amount: Decimal, currency: str) -> dict:
        failed = reference.startswith("failpo:")
        return {
            "reference": f"mockpo_{uuidlib.uuid4().hex[:12]}",
            "status": "failed" if failed else "paid",
        }


class StripeGateway(PaymentGateway):
    """
    Real Stripe gateway. Creates a PaymentIntent on Stripe and records its id + status.

    Uses the `stripe` SDK if installed and STRIPE_SECRET_KEY is set. If Stripe confirms
    synchronously the intent is SUCCEEDED; otherwise it stays PROCESSING until the webhook
    (`/api/v1/webhooks/stripe`) settles it. We never fabricate a success.
    """

    name = "stripe"

    @property
    def _key(self) -> str:
        # Read at call time (not __init__) so env/override_settings is always respected.
        return getattr(settings, "STRIPE_SECRET_KEY", "") or ""

    def _client(self):
        import stripe  # imported lazily so the SDK is optional

        stripe.api_key = self._key
        return stripe

    def charge(self, intent: PaymentIntent) -> PaymentIntent:
        if not self._key:
            raise RuntimeError("Stripe is selected but STRIPE_SECRET_KEY is not configured.")
        stripe = self._client()
        pi = stripe.PaymentIntent.create(
            amount=int((intent.amount * Decimal("100")).to_integral_value()),
            currency=intent.currency.lower(),
            metadata={"reference": intent.reference},
            automatic_payment_methods={"enabled": True},
        )
        intent.gateway = self.name
        intent.gateway_ref = pi["id"]
        if pi["status"] == "succeeded":
            _move(intent, "succeed")
        intent.save(update_fields=["gateway", "gateway_ref", "status", "updated_at"])
        return intent

    def refund(
        self, intent: PaymentIntent, amount: Decimal, attempt_id: str | None = None
    ) -> PaymentIntent:
        if not self._key:
            raise RuntimeError("Stripe is selected but STRIPE_SECRET_KEY is not configured.")
        stripe = self._client()
        if intent.gateway_ref:
            extra = {"idempotency_key": str(attempt_id)} if attempt_id else {}
            stripe.Refund.create(
                payment_intent=intent.gateway_ref,
                amount=int((amount * Decimal("100")).to_integral_value()),
                **extra,
            )
        if amount >= intent.amount:
            _move(intent, "refund")
            intent.save(update_fields=["status", "updated_at"])
        return intent

    def settle_from_webhook(self, gateway_ref: str, status: str) -> PaymentIntent | None:
        """Called by the webhook handler to finalize an async payment (via settle_intent)."""
        from .commerce import settle_intent

        intent = PaymentIntent.objects.filter(gateway_ref=gateway_ref).first()
        if not intent:
            return None
        verdict = PaymentStatus.SUCCEEDED if status == "succeeded" else PaymentStatus.FAILED
        return settle_intent(intent, verdict)


_GATEWAYS = {"mock": MockGateway(), "stripe": StripeGateway()}


def _paymob() -> PaymentGateway:
    from .paymob import PaymobGateway

    return PaymobGateway()


def _mpgs() -> PaymentGateway:
    from .mpgs import MpgsGateway

    return MpgsGateway()


def configured_provider(currency: str) -> str | None:
    """The provider an operator turned on for this currency in PaymentProviderConfig, if any.

    A row counts only when it is active, marked configured, has its credentials present and lists
    the currency. With no such row the caller falls back to the PAYMENT_GATEWAY setting, so a
    fresh install behaves exactly as before. Rows are read in provider order, so the answer is
    stable when two providers list the same currency.
    """
    from .models import PaymentProviderConfig

    wanted = (currency or "").upper()
    rows = PaymentProviderConfig.objects.filter(
        is_active=True, status="configured", credentials_present=True
    )
    for row in rows:
        if row.provider in ("mock", "stripe", "paymob", "mpgs") and wanted in [
            str(c).upper() for c in (row.supported_currencies or [])
        ]:
            return row.provider
    return None


def get_gateway(name: str | None = None, currency: str | None = None) -> PaymentGateway:
    """
    Return the gateway to use. Order: an explicit `name`; then, when `currency` is given, the
    provider an operator configured for it in PaymentProviderConfig; then PAYMENT_GATEWAY
    (default 'mock'). Falls back to mock for unknown names so the platform never breaks on
    misconfiguration.
    """
    selected = name or (configured_provider(currency) if currency else None)
    selected = selected or getattr(settings, "PAYMENT_GATEWAY", "mock") or "mock"
    if selected == "paymob":
        return _paymob()
    if selected == "mpgs":
        return _mpgs()
    return _GATEWAYS.get(selected, _GATEWAYS["mock"])
