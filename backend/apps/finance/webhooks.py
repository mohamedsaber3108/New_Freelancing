"""
Inbound payment webhooks. The view verifies the signature first, then calls `handle_event`.

Each verified event is stored once in PaymentWebhookEvent (unique provider + event id). A replay
returns without reprocessing. Amount and currency are checked against our own PaymentIntent, and a
disagreement parks the intent as NEEDS_REVIEW instead of settling it.

Applying an event is the `payment.process_event` engine on the `critical` queue, queued by the
view after the event row is stored (Paymob uses `payment.process_webhook` the same way).
"""

from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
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


def store_event(provider: str, event: dict, *, verified: bool, raw: dict | None = None):
    """Store one provider event once. Returns (row, created); a replay returns created=False.

    `verified` is True only when the provider signature was checked; `raw` is the JSON body.
    Nothing is applied here: the `payment.process_event` engine (queue `critical`) does that.
    """
    etype = event.get("type", "")
    obj = (event.get("data", {}) or {}).get("object", {}) or {}
    event_id = str(event.get("id") or f"{etype}:{obj.get('id', '')}")
    return governance.ingest_webhook(
        provider,
        event_id,
        event_type=etype,
        signature_verified=verified,
        payload=raw if raw is not None else dict(event),
    )


def process_event(event_pk) -> str:
    """Apply one stored provider event. Safe to run twice: a processed event is skipped."""
    from .models import PaymentWebhookEvent

    with transaction.atomic():
        row = PaymentWebhookEvent.objects.select_for_update().get(uuid=event_pk)
        if row.processed:
            return "already_processed"
        obj = ((row.payload or {}).get("data", {}) or {}).get("object", {}) or {}
        _process(row, row.provider, row.event_type, obj)
        row.processed = True
        row.save(update_fields=["processed", "updated_at"])
    return "processed"


# ── Paymob (spec 06 task 3) ───────────────────────────────────────────────────
def store_paymob_callback(obj: dict, *, verified: bool):
    """Store one HMAC-verified Paymob transaction callback. Returns (row, created).

    The event id is the Paymob transaction id plus what it reported (success, failed, refunded,
    voided, pending, auth), because one transaction can call back more than once.
    """
    from .paymob import event_state

    state = event_state(obj)
    event_id = f"{obj.get('id')}:{state}"
    amount = obj.get("amount_cents")
    return governance.ingest_webhook(
        "paymob",
        event_id,
        event_type=f"transaction.{state}",
        signature_verified=verified,
        amount=(Decimal(int(amount)) / Decimal(100)) if isinstance(amount, int) else None,
        currency=str(obj.get("currency") or "").upper(),
        payload={"obj": obj},
    )


def _paymob_intent(obj: dict) -> PaymentIntent | None:
    """Find our intent from the reference we sent (special_reference, echoed as
    order.merchant_order_id). A body cannot pick an intent any other way."""
    ref = (obj.get("order") or {}).get("merchant_order_id")
    try:
        return PaymentIntent.objects.select_for_update().filter(uuid=ref).first() if ref else None
    except (ValueError, TypeError, DjangoValidationError):
        return None


def process_paymob_event(event_pk) -> str:
    """Apply one stored Paymob event. Safe to run twice: a processed event is skipped."""
    from .models import PaymentWebhookEvent
    from .paymob import event_state, minor_units

    with transaction.atomic():
        row = PaymentWebhookEvent.objects.select_for_update().get(uuid=event_pk)
        if row.processed:
            return "already_processed"
        if not row.signature_verified:
            return "unverified"
        obj = (row.payload or {}).get("obj") or {}
        state = event_state(obj)
        intent = _paymob_intent(obj)
        outcome = "not_ours"
        if intent is not None:
            outcome = _apply_paymob(intent, obj, state, minor_units)
        row.processed = True
        row.save(update_fields=["processed", "updated_at"])
    return outcome


def _apply_paymob(intent: PaymentIntent, obj: dict, state: str, minor_units) -> str:
    data = dict(intent.provider_data or {})
    if obj.get("id") and not data.get("transaction_id"):
        data["transaction_id"] = obj["id"]
        PaymentIntent.objects.filter(pk=intent.pk).update(provider_data=data)
        intent.provider_data = data
    if state in ("pending",):
        return "pending"
    if state in ("voided", "refunded", "auth"):
        # We never create auth-only payments and we post refunds ourselves. A callback for one
        # we did not start goes to a human, never to the ledger.
        if intent.status != PaymentStatus.REFUNDED:
            commerce._flag_for_review(intent, f"Paymob reported {state} for this payment.")
        return "needs_review"
    if state == "failed":
        commerce.settle_intent(intent, PaymentStatus.FAILED)
        emit("payment.failed", "payment_intent", str(intent.uuid), {})
        return "failed"
    sent_amount = obj.get("amount_cents")
    sent_currency = str(obj.get("currency") or "").upper()
    if sent_amount != minor_units(intent.amount) or sent_currency != intent.currency.upper():
        commerce._flag_for_review(
            intent,
            f"event amount={sent_amount} {sent_currency} vs "
            f"ours={minor_units(intent.amount)} {intent.currency}",
        )
        return "needs_review"
    commerce.settle_intent(intent, PaymentStatus.SUCCEEDED)
    emit("payment.succeeded", "payment_intent", str(intent.uuid), {})
    return "succeeded"
