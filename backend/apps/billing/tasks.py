"""
Celery tasks for recurring billing + payout processing (spec 09/10).

Scheduled via Celery beat (registered in config): the billing cycle bills all due
subscriptions/retainers and applies dunning; payouts process eligible provider balances.
Runnable synchronously in tests via the underlying engine functions.
"""

from __future__ import annotations

from celery import shared_task

from . import engine


@shared_task(name="usam.billing.run_billing_cycle")
def run_billing_cycle() -> dict:
    """Bill all due subscriptions + retainers (with dunning on failure)."""
    return engine.run_billing_cycle()


@shared_task(name="usam.billing.process_payouts")
def process_payouts() -> dict:
    """Process payouts for every provider with an eligible earnings balance."""
    batch = engine.process_all_payouts()
    return {
        "reference": batch.reference,
        "total": str(batch.total_amount),
        "count": batch.item_count,
    }
