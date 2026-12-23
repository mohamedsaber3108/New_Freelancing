"""Celery entry for the hourly lifecycle scan (beat row seeded by migration 0002)."""

from celery import shared_task

from apps.engine.tasks import run_scheduled


@shared_task(bind=True, name="usam.growth.lifecycle_scan")
def lifecycle_scan(self, run_uuid: str | None = None):
    return run_scheduled(self, "growth.lifecycle_scan", run_uuid=run_uuid)
