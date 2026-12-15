"""
Celery tasks for recurring billing + payout processing (spec 09/10).

Scheduled via Celery beat (django-celery-beat rows seeded by apps.engine). The logic runs as
registered engines (apps/engine/builtin.py) so every run has an EngineRun row, retries and
dead-lettering. Task names are unchanged.
"""

from __future__ import annotations

from celery import shared_task

from apps.engine.tasks import run_scheduled


@shared_task(bind=True, name="usam.billing.run_billing_cycle")
def run_billing_cycle(self, run_uuid: str | None = None) -> dict:
    """Bill all due subscriptions + retainers (with dunning on failure)."""
    return run_scheduled(self, "billing.run_billing_cycle", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.billing.process_payouts")
def process_payouts(self, run_uuid: str | None = None) -> dict:
    """Process payouts for every provider with an eligible earnings balance."""
    return run_scheduled(self, "billing.process_payouts", run_uuid=run_uuid)
