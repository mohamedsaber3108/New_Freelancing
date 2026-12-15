"""Fan an outbox event out to its subscriber engines."""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.core.models import OutboxEvent

from . import runner, subscriptions


def event_payload(event: OutboxEvent) -> dict:
    return {
        "event_id": str(event.uuid),
        "event_type": event.event_type,
        "aggregate_type": event.aggregate_type,
        "aggregate_id": event.aggregate_id,
        "payload": event.payload,
        "correlation_id": event.correlation_id,
    }


def publish_event(event: OutboxEvent) -> int:
    """Queue every subscriber engine for `event`, then mark it PUBLISHED. Returns the count.

    Safe to call twice for one event (broker redelivery, sweeper racing on_commit): the second
    call re-queues the runs, and each run is skipped as a duplicate because the subscriber's
    InboxEvent row already exists.
    """
    payload = event_payload(event)
    names = subscriptions.subscribers(event.event_type)
    for name in names:
        runner.enqueue(name, payload)
    event.status = OutboxEvent.STATUS_PUBLISHED
    event.published_at = timezone.now()
    event.save(update_fields=["status", "published_at"])
    return len(names)


def dispatch_event_by_id(event_pk) -> str:
    """Body of the `dispatch_event` task (on_commit path)."""
    with transaction.atomic():
        event = OutboxEvent.objects.select_for_update().filter(pk=event_pk).first()
        if event is None:
            return "missing"
        if event.status == OutboxEvent.STATUS_PUBLISHED:
            return "already_published"
        publish_event(event)
    return "published"
