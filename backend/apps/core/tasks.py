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


@shared_task(name="usam.core.publish_outbox")
def publish_outbox(min_age_s: int = 0) -> int:
    """Publish unpublished outbox events older than `min_age_s`. Returns the number published."""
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
