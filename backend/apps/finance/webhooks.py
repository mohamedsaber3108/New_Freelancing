"""
Inbound payment webhooks. The view verifies the signature first, then calls `handle_event`.

Each verified event is stored once in PaymentWebhookEvent (unique provider + event id). A replay
returns without reprocessing. Amount and currency are checked against our own PaymentIntent, and a
disagreement parks the intent as NEEDS_REVIEW instead of settling it.

shortcut: events are processed inline in the request. The design wants a Celery task on the
`critical` queue; that queue and its worker are not set up yet. Move `_process` into a task then.
"""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction

from apps.core.events import emit

from . import commerce, governance
from .models import PaymentIntent, PaymentStatus


def _minor_units(amount: Decimal) -> int:
    return int((amount * Decimal("100")).to_integral_value())


def _process(event, provider: str, etype: str, obj: dict) -> None:
    gateway_ref = obj.get("id", "")
    intent = PaymentIntent.objects.filter(gateway=provider, gateway_ref=gateway_ref).first()
    if intent is None:
        return  # not ours; stored for audit only
    if etype == "payment_intent.succeeded":
        sent_amount = obj.get("amount_received", obj.get("amount"))
        sent_currency = str(obj.get("currency") or "").upper()
        if sent_amount != _minor_units(intent.amount) or sent_currency != intent.currency.upper():
            commerce._flag_for_review(
                intent,
                f"event amount={sent_amount} {sent_currency} vs "
                f"ours={_minor_units(intent.amount)} {intent.currency}",
            )
            return
        commerce.settle_intent(intent, PaymentStatus.SUCCEEDED)
        emit("payment.succeeded", "payment_intent", gateway_ref, {})
    elif etype == "payment_intent.payment_failed":
        commerce.settle_intent(intent, PaymentStatus.FAILED)
        emit("payment.failed", "payment_intent", gateway_ref, {})


def handle_event(provider: str, event: dict, *, verified: bool, raw: dict | None = None) -> bool:
    """Store and process one event. Returns False for a replay (already stored).

    `verified` is True only when the provider signature was checked; `raw` is the JSON body.
    """
    etype = event.get("type", "")
    obj = (event.get("data", {}) or {}).get("object", {}) or {}
    event_id = str(event.get("id") or f"{etype}:{obj.get('id', '')}")
    with transaction.atomic():
        row, created = governance.ingest_webhook(
            provider,
            event_id,
            event_type=etype,
            signature_verified=verified,
            payload=raw if raw is not None else dict(event),
        )
        if not created:
            return False
        _process(row, provider, etype, obj)
        row.processed = True
        row.save(update_fields=["processed", "updated_at"])
    return True
