"""Celery entry points of the AI app (beat rows call these)."""

from celery import shared_task

from apps.engine.tasks import run_scheduled


@shared_task(bind=True, name="usam.ai.progress_digest_daily")
def progress_digest_daily(self, run_uuid: str | None = None):
    """Daily client digests (beat 07:00 Africa/Cairo). Does nothing while the engine is off."""
    return run_scheduled(self, "progress.digest_daily", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.ai.progress_digest_poll")
def progress_digest_poll(self, run_uuid: str | None = None):
    """Read finished provider batches of digests (beat every 10 min). No-op with no open batch."""
    return run_scheduled(self, "progress.digest_poll", run_uuid=run_uuid)
