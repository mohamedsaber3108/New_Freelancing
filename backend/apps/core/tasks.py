"""
Core Celery tasks — the outbox publisher foundation.

`publish_outbox` drains PENDING OutboxEvents and marks them PUBLISHED. In M0 the "bus"
is the in-process consumer registry; later milestones route to Redis/Celery fan-out or
an external broker. Runs via Celery Beat (scheduled) and is safe to run concurrently
(row-locked selection) and repeatedly (idempotent).
"""

from __future__ import annotations

import logging

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from .models import OutboxEvent

logger = logging.getLogger("usam")

_BATCH = 100


@shared_task(name="usam.core.publish_outbox")
def publish_outbox() -> int:
    """Publish pending outbox events. Returns the number published."""
    published = 0
    ids = list(
        OutboxEvent.objects.filter(status=OutboxEvent.STATUS_PENDING)
        .order_by("available_at")
        .values_list("id", flat=True)[:_BATCH]
    )
    for event_id in ids:
        with transaction.atomic():
            try:
                event = (
                    OutboxEvent.objects.select_for_update(skip_locked=True)
                    .filter(id=event_id, status=OutboxEvent.STATUS_PENDING)
                    .first()
                )
            except Exception:  # pragma: no cover - backend without row locking
                event = OutboxEvent.objects.filter(
                    id=event_id, status=OutboxEvent.STATUS_PENDING
                ).first()
            if event is None:
                continue
            try:
                _dispatch(event)
                event.status = OutboxEvent.STATUS_PUBLISHED
                event.published_at = timezone.now()
                event.save(
                    update_fields=(
                        ["status", "published_at", "updated_at"]
                        if hasattr(event, "updated_at")
                        else ["status", "published_at"]
                    )
                )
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


def _dispatch(event: OutboxEvent) -> None:
    """Deliver an event to registered consumers. Expanded in later milestones."""
    logger.info(
        "event.published %s (%s:%s)", event.event_type, event.aggregate_type, event.aggregate_id
    )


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
