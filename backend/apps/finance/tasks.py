"""Celery entries for the scheduled payment engines. Beat rows are seeded by apps.engine 0004.
All names start with `usam.finance.` so they route to the `critical` queue."""

from __future__ import annotations

from celery import shared_task

from apps.engine.tasks import run_scheduled


@shared_task(bind=True, name="usam.finance.poll_stuck_intents")
def poll_stuck_intents(self, run_uuid: str | None = None):
    return run_scheduled(self, "payment.poll_stuck_intents", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.finance.auto_release_scan")
def auto_release_scan(self, run_uuid: str | None = None):
    return run_scheduled(self, "escrow.auto_release_scan", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.finance.release_warranties")
def release_warranties(self, run_uuid: str | None = None):
    return run_scheduled(self, "escrow.release_warranties", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.finance.reconcile_daily")
def reconcile_daily(self, run_uuid: str | None = None):
    return run_scheduled(self, "finance.reconcile_daily", run_uuid=run_uuid)
