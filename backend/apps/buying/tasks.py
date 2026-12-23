"""Celery entries for the hourly Spec 11 engines (beat rows seeded by migration 0002)."""

from celery import shared_task

from apps.engine.tasks import run_scheduled


@shared_task(bind=True, name="usam.buying.close_estimates")
def close_estimates(self, run_uuid: str | None = None):
    return run_scheduled(self, "buying.close_estimates", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.discovery.purge_anonymous")
def purge_anonymous(self, run_uuid: str | None = None):
    return run_scheduled(self, "discovery.purge_anonymous", run_uuid=run_uuid)
