"""
Core Celery tasks: the outbox sweeper.

`emit()` queues `usam.engine.dispatch_event` when the transaction commits, so events normally
publish within seconds. `publish_outbox` is the safety net: beat runs it every 10 s with
`min_age_s=30` and it publishes events whose on_commit enqueue was lost (worker down, broker
blip). It also retries FAILED events, up to 8 attempts, then marks them DEAD_LETTER. Rows are
locked with SKIP LOCKED so concurrent sweepers never double-publish, and it is safe to repeat.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from .models import OutboxEvent

logger = logging.getLogger("usam")

_BATCH = 100
_OPEN = (OutboxEvent.STATUS_PENDING, OutboxEvent.STATUS_FAILED)


def _due(min_age_s: int):
    cutoff = timezone.now() - timedelta(seconds=min_age_s)
    return OutboxEvent.objects.filter(status__in=_OPEN, available_at__lte=cutoff)


@shared_task(bind=True, name="usam.core.publish_outbox")
def publish_outbox(self, min_age_s: int = 0, run_uuid: str | None = None) -> int:
    """Publish unpublished outbox events older than `min_age_s`. Returns the number published.

    Runs as the registered engine `core.publish_outbox` (an EngineRun row per sweep). A tick with
    nothing to publish returns 0 without a row, so the 10 s beat does not write 8,640 empty runs
    a day.
    """
    from apps.engine.tasks import run_scheduled

    if run_uuid is None and not _due(min_age_s).exists():
        return 0
    return run_scheduled(self, "core.publish_outbox", {"min_age_s": min_age_s}, run_uuid=run_uuid)


def sweep_outbox(min_age_s: int = 0) -> int:
    from apps.engine.dispatch import publish_event

    cutoff = timezone.now() - timedelta(seconds=min_age_s)
    published = 0
    ids = list(
        OutboxEvent.objects.filter(status__in=_OPEN, available_at__lte=cutoff)
        .order_by("available_at")
        .values_list("id", flat=True)[:_BATCH]
    )
    for event_id in ids:
        with transaction.atomic():
            event = (
                OutboxEvent.objects.select_for_update(skip_locked=True)
                .filter(id=event_id, status__in=_OPEN)
                .first()
            )
            if event is None:
                continue
            try:
                with transaction.atomic():  # savepoint: a failed fan-out leaves no half state
                    publish_event(event)
                published += 1
            except Exception as exc:  # noqa: BLE001
                event.attempts += 1
                event.last_error = str(exc)[:2000]
                event.status = (
                    OutboxEvent.STATUS_DEAD_LETTER
                    if event.attempts >= 8
                    else OutboxEvent.STATUS_FAILED
                )
                event.save(update_fields=["attempts", "last_error", "status"])
                logger.warning("Outbox publish failed for %s: %s", event.event_type, exc)
    return published


@shared_task(name="usam.core.check_tls_expiry")
def check_tls_expiry() -> float | None:
    """Log an error when the public certificate has < 14 days left. No-op without PUBLIC_DOMAIN."""
    from django.conf import settings

    from .tls import DEFAULT_MIN_DAYS, days_until_expiry

    host = getattr(settings, "PUBLIC_DOMAIN", "")
    if not host:
        return None
    try:
        days = days_until_expiry(host)
    except Exception:  # noqa: BLE001 - any failure must surface in logs
        logger.exception("TLS check failed for %s", host)
        return None
    if days < DEFAULT_MIN_DAYS:
        logger.error("TLS certificate for %s expires in %.1f days", host, days)
    return days


@shared_task(name="usam.core.weekly_slow_query_report")
def weekly_slow_query_report() -> int:
    """Log the 20 slowest queries (pg_stat_statements). Returns how many rows were reported."""
    from .pgstats import slow_query_report

    rows = slow_query_report(20)
    if rows is None:
        logger.info("Slow query report skipped: pg_stat_statements not available")
        return 0
    for r in rows:
        logger.info(
            "slow_query total_ms=%s calls=%s mean_ms=%s query=%s",
            r["total_ms"],
            r["calls"],
            r["mean_ms"],
            r["query"],
        )
    return len(rows)
