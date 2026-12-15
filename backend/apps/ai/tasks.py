"""Celery entry points of the AI app (beat rows call these)."""

from celery import shared_task

from apps.engine.tasks import run_scheduled


@shared_task(bind=True, name="usam.ai.progress_digest_daily")
def progress_digest_daily(self, run_uuid: str | None = None):
    """Daily client digests (beat 07:00 Africa/Cairo). Does nothing while the engine is off."""
    return run_scheduled(self, "progress.digest_daily", run_uuid=run_uuid)
