"""
Stuck-intent poller (spec 06 req 2.3). A Paymob intent that is still `processing` after 15
minutes gets a status inquiry, and the answer is applied the same way a callback is.

An intent with no transaction id has no callback and cannot be looked up (an abandoned checkout, or
a lost callback). It is NOT failed: the buyer may have paid. It gets one open reconciliation
mismatch for staff, and stays `processing`.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from . import gateways, webhooks
from .models import (
    PaymentIntent,
    PaymentStatus,
    PaymentWebhookEvent,
    ReconciliationMismatch,
    ReconciliationRun,
)
from .paymob import event_state, minor_units

logger = logging.getLogger(__name__)

STUCK_AFTER = timedelta(minutes=15)
EVENT_RETRY_AFTER = timedelta(minutes=5)


def _flag_no_transaction(intent: PaymentIntent) -> bool:
    if ReconciliationMismatch.objects.filter(
        payment_reference=intent.reference, status__in=["open", "investigating"]
    ).exists():
        return False
    run = ReconciliationRun.objects.create(
        provider="paymob", status="completed", mismatches_found=1, note="stuck intent"
    )
    ReconciliationMismatch.objects.create(
        run=run,
        mismatch_type="status_mismatch",
        payment_reference=intent.reference,
        provider_reference=intent.gateway_ref,
        detail="Still processing after 15 minutes and no transaction id to look up.",
    )
    return True


def poll_stuck_intents(gateway=None) -> dict:
    gateway = gateway or gateways.get_gateway("paymob")
    now = timezone.now()
    settled = flagged = errors = 0
    stuck = PaymentIntent.objects.filter(
        gateway="paymob", status=PaymentStatus.PROCESSING, updated_at__lt=now - STUCK_AFTER
    )
    for intent in stuck:
        if not (intent.provider_data or {}).get("transaction_id"):
            flagged += int(_flag_no_transaction(intent))
            continue
        try:
            txn = gateway.inquire(intent)
        except Exception as exc:  # noqa: BLE001 - try again on the next run
            logger.warning("inquiry failed for %s: %s", intent.reference, exc)
            errors += 1
            continue
        with transaction.atomic():
            locked = PaymentIntent.objects.select_for_update().get(pk=intent.pk)
            outcome = webhooks._apply_paymob(locked, txn, event_state(txn), minor_units)
        settled += int(outcome in ("succeeded", "failed"))
    # A verified callback that was stored but never applied (worker down) is applied now.
    retried = 0
    for event in PaymentWebhookEvent.objects.filter(
        provider="paymob",
        processed=False,
        signature_verified=True,
        created_at__lt=now - EVENT_RETRY_AFTER,
    ):
        webhooks.process_paymob_event(event.uuid)
        retried += 1
    return {"settled": settled, "flagged": flagged, "errors": errors, "events_retried": retried}
