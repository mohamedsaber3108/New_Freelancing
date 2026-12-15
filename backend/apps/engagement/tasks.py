"""Celery entries for the scheduled engagement engines. Beat rows: apps.engine migration 0005."""

from __future__ import annotations

from celery import shared_task

from apps.engine.tasks import run_scheduled


@shared_task(bind=True, name="usam.core.expire_proposals")
def expire_proposals(self, run_uuid: str | None = None):
    return run_scheduled(self, "engagement.expire_proposals", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.core.auto_approve_timesheets")
def auto_approve_timesheets(self, run_uuid: str | None = None):
    return run_scheduled(self, "engagement.auto_approve_timesheets", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.core.risk_scan")
def risk_scan(self, run_uuid: str | None = None):
    return run_scheduled(self, "engagement.risk_scan", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.core.progress_digest")
def progress_digest(self, run_uuid: str | None = None):
    return run_scheduled(self, "engagement.progress_digest", run_uuid=run_uuid)
