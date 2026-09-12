"""
Payment gateway abstraction (spec 09: provider-abstracted payments).

A PaymentGateway settles a PaymentIntent behind a stable interface. M5 ships a deterministic
MockGateway (always succeeds, no external calls) so the full commerce flow is testable and
correct end to end. Real gateways (Stripe, PayPal, local rails) implement the same interface
and are selected by name later — no caller changes required.
"""
from __future__ import annotations

import uuid as uuidlib
from decimal import Decimal

from .models import PaymentIntent, PaymentStatus


class PaymentGateway:
    name = "base"

    def charge(self, intent: PaymentIntent) -> PaymentIntent:  # pragma: no cover - interface
        raise NotImplementedError

    def refund(self, intent: PaymentIntent, amount: Decimal) -> PaymentIntent:  # pragma: no cover
        raise NotImplementedError


class MockGateway(PaymentGateway):
    """Deterministic in-process gateway. Succeeds immediately; assigns a synthetic ref."""

    name = "mock"

    def charge(self, intent: PaymentIntent) -> PaymentIntent:
        intent.gateway = self.name
        intent.gateway_ref = f"mock_{uuidlib.uuid4().hex[:16]}"
        intent.status = PaymentStatus.SUCCEEDED
        intent.save(update_fields=["gateway", "gateway_ref", "status", "updated_at"])
        return intent

    def refund(self, intent: PaymentIntent, amount: Decimal) -> PaymentIntent:
        intent.status = PaymentStatus.REFUNDED
        intent.save(update_fields=["status", "updated_at"])
        return intent


_GATEWAYS = {"mock": MockGateway()}


def get_gateway(name: str = "mock") -> PaymentGateway:
    return _GATEWAYS.get(name, _GATEWAYS["mock"])
