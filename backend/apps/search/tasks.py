"""Celery entry points for the beat schedule (rows seeded by migration 0003)."""

from __future__ import annotations

from celery import shared_task

from apps.engine.tasks import run_scheduled


@shared_task(bind=True, name="usam.search.check_match_requests")
def check_match_requests(self, run_uuid: str | None = None):
    return run_scheduled(self, "match.check_deadlines", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.search.nightly_metrics")
def nightly_metrics(self, run_uuid: str | None = None):
    return run_scheduled(self, "search.nightly_metrics", run_uuid=run_uuid)
