"""Celery entry points for platform jobs (beat rows call these by name)."""

from celery import shared_task


@shared_task(bind=True, name="usam.notify.send_digests")
def send_digests(self, frequency: str = "daily", run_uuid: str | None = None):
    """Daily 08:00 and weekly Sunday 08:00 (Africa/Cairo) email digests."""
    from apps.engine.tasks import run_scheduled

    return run_scheduled(self, "notify.send_digests", {"frequency": frequency}, run_uuid=run_uuid)


@shared_task(bind=True, name="usam.freelancer.pricing_stats")
def pricing_stats(self, run_uuid: str | None = None):
    """Nightly: accepted-proposal price quartiles per skill cluster and scope."""
    from apps.engine.tasks import run_scheduled

    return run_scheduled(self, "pricing.stats", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.freelancer.alerts_digest")
def alerts_digest(self, run_uuid: str | None = None):
    """Daily: one notification per user for the saved-search matches that waited."""
    from apps.engine.tasks import run_scheduled

    return run_scheduled(self, "alerts.send_digest", run_uuid=run_uuid)
