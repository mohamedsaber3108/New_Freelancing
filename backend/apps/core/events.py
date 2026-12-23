"""
Domain events — transactional outbox helper + idempotent consumer helper.

`emit()` writes an OutboxEvent in the CURRENT DB transaction (call inside
`transaction.atomic()` alongside the state change). A separate publisher task drains
the outbox to the bus. Consumers use `already_processed()` / `mark_processed()` to stay
idempotent (at-least-once delivery). See 07_EVENTS_AND_WORKFLOWS_PLAN.
"""

from __future__ import annotations

import logging

from django.db import IntegrityError, transaction

from .context import get_correlation_id, get_tenant_context
from .models import InboxEvent, OutboxEvent

logger = logging.getLogger("usam")


def emit(
    event_type: str,
    aggregate_type: str,
    aggregate_id: str,
    payload: dict | None = None,
    *,
    event_version: int = 1,
    causation_id: str = "",
    metadata: dict | None = None,
) -> OutboxEvent:
    """Persist a domain event to the outbox within the current transaction."""
    tenant = get_tenant_context()
    event = OutboxEvent.objects.create(
        event_type=event_type,
        event_version=event_version,
        aggregate_type=aggregate_type,
        aggregate_id=str(aggregate_id),
        actor_type=tenant.actor_type,
        actor_id=tenant.actor_id or "",
        organization_id=tenant.organization_id or "",
        workspace_id=tenant.workspace_id or "",
        correlation_id=get_correlation_id(),
        causation_id=causation_id,
        payload=payload or {},
        metadata=metadata or {},
    )
    transaction.on_commit(lambda: _enqueue_dispatch(event.pk))
    return event


def _enqueue_dispatch(event_pk) -> None:
    """Publish right after commit. A failure here is fine: the beat sweeper picks the event up."""
    try:
        from apps.engine.tasks import dispatch_event

        dispatch_event.apply_async([event_pk], queue="default")
    except Exception:  # noqa: BLE001
        logger.warning("outbox enqueue failed for event %s; sweeper will publish it", event_pk)


def already_processed(event_id, consumer_name: str) -> bool:
    return InboxEvent.objects.filter(event_id=event_id, consumer_name=consumer_name).exists()


def mark_processed(event_id, consumer_name: str, status: str = "processed") -> bool:
    """Record that a consumer handled an event. Returns False if it was a duplicate.

    Uses a savepoint so a duplicate INSERT does not poison the surrounding transaction.
    """
    try:
        with transaction.atomic():
            InboxEvent.objects.create(event_id=event_id, consumer_name=consumer_name, status=status)
        return True
    except IntegrityError:
        return False
