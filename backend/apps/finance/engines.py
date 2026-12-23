"""
Payment and escrow engines (spec 06). All run on the `critical` queue (money).

    payment.process_webhook     apply one stored Paymob callback (one run per event)
    payment.process_mpgs_event  Retrieve Order for one stored MPGS notification, then settle
    payment.process_event       apply one stored Stripe-style event (one run per event)
    payment.poll_stuck_intents  every 10 min: settle intents stuck in `processing` over 15 min
    escrow.auto_release_scan    hourly: reminders at T-3/T-1 days, then system acceptance
    escrow.release_warranties   daily: release warranty holds whose window ended
    finance.reconcile_daily     daily: provider vs payment vs ledger, open mismatches block payouts

Imports are lazy so this module loads before the apps are ready.
"""

from __future__ import annotations

from apps.engine.registry import register

_RUN_KEY = lambda p: p["run_key"]  # noqa: E731


@register(
    "payment.process_webhook",
    queue="critical",
    timeout_s=60,
    max_retries=4,
    budget="none",
    idem_key_fn=lambda p: p["event_uuid"],
)
def process_webhook(payload: dict) -> dict:
    from . import webhooks

    return {"value": webhooks.process_paymob_event(payload["event_uuid"])}


@register(
    "payment.process_mpgs_event",
    queue="critical",
    timeout_s=60,
    max_retries=4,
    budget="none",
    idem_key_fn=lambda p: p["event_uuid"],
)
def process_mpgs_event(payload: dict) -> dict:
    from . import webhooks

    return {"value": webhooks.process_mpgs_event(payload["event_uuid"])}


@register(
    "payment.process_event",
    queue="critical",
    timeout_s=60,
    max_retries=4,
    budget="none",
    idem_key_fn=lambda p: p["event_uuid"],
)
def process_event(payload: dict) -> dict:
    from . import webhooks

    return {"value": webhooks.process_event(payload["event_uuid"])}


@register(
    "payment.poll_stuck_intents",
    queue="critical",
    timeout_s=300,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def poll_stuck_intents(payload: dict) -> dict:
    from . import polling

    return polling.poll_stuck_intents()


@register(
    "escrow.auto_release_scan",
    queue="critical",
    timeout_s=600,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def auto_release_scan(payload: dict) -> dict:
    from . import escrow

    return escrow.auto_release_scan()


@register(
    "escrow.release_warranties",
    queue="critical",
    timeout_s=600,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def release_warranties(payload: dict) -> dict:
    from . import escrow

    return escrow.release_due_warranties()


@register(
    "finance.reconcile_daily",
    queue="critical",
    timeout_s=900,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def reconcile_daily(payload: dict) -> dict:
    from django.conf import settings

    from . import reconciliation

    if getattr(settings, "PAYMENT_GATEWAY", "mock") != "paymob":
        return {"value": "skipped: PAYMENT_GATEWAY is not paymob"}
    run = reconciliation.reconcile_paymob()
    return {"run": str(run.uuid), "checked": run.items_checked, "mismatches": run.mismatches_found}
