"""Celery entry points for the trust engines. Named `usam.engine.*` so they use the default queue
route; the engine itself runs on its own queue."""

from celery import shared_task

from apps.engine.tasks import run_scheduled


@shared_task(bind=True, name="usam.engine.reviews_reveal")
def reviews_reveal(self, run_uuid: str | None = None):
    return run_scheduled(self, "reviews.reveal", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.engine.evaluate_levels")
def evaluate_levels(self, run_uuid: str | None = None):
    return run_scheduled(self, "trust.evaluate_levels", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.engine.dispute_deadlines")
def dispute_deadlines(self, run_uuid: str | None = None):
    return run_scheduled(self, "disputes.run_deadlines", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.engine.fraud_scan")
def fraud_scan(self, run_uuid: str | None = None):
    return run_scheduled(self, "fraud.scan", run_uuid=run_uuid)
