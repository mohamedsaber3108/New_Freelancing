"""Public service status, measured from what the platform itself records.

Every state comes from a check made now or from a row written by real work. When there is no recent
evidence the state is "unknown", never "operational". Nothing about a user, a provider name or an
error text is returned.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.utils import timezone

logger = logging.getLogger("usam")

CACHE_KEY = "platform:public-status"
CACHE_SECONDS = 30
# The outbox is swept every 10 s, so an event that waits this long means the queue is behind.
QUEUE_LATE = timedelta(minutes=5)
RECENT = timedelta(hours=24)

OPERATIONAL, DEGRADED, DOWN, UNKNOWN = "operational", "degraded", "down", "unknown"


def _database() -> str:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return OPERATIONAL


def _queue() -> str:
    from apps.core.models import OutboxEvent
    from apps.engine.models import EngineRun

    now = timezone.now()
    waiting = (OutboxEvent.STATUS_PENDING, OutboxEvent.STATUS_FAILED)
    if OutboxEvent.objects.filter(status__in=waiting, available_at__lte=now - QUEUE_LATE).exists():
        return DEGRADED
    if EngineRun.objects.filter(status="succeeded", finished_at__gte=now - RECENT).exists():
        return OPERATIONAL
    return UNKNOWN


def _email() -> str:
    """A console or in-memory backend delivers nothing, so it can only be unknown."""
    from .models import NotificationDelivery

    if settings.EMAIL_BACKEND.rsplit(".", 2)[-2] in ("console", "locmem", "dummy", "filebased"):
        return UNKNOWN
    recent = NotificationDelivery.objects.filter(
        channel="email", status__in=("sent", "failed"), updated_at__gte=timezone.now() - RECENT
    )
    last = recent.order_by("-updated_at").values_list("status", flat=True).first()
    return {"sent": OPERATIONAL, "failed": DEGRADED}.get(last, UNKNOWN)


def _payments() -> str:
    """The test gateway takes no real money, so it never counts as an operational provider."""
    from apps.finance.models import PaymentWebhookEvent

    if settings.PAYMENT_GATEWAY == "mock":
        return UNKNOWN
    heard = PaymentWebhookEvent.objects.filter(
        provider=settings.PAYMENT_GATEWAY,
        signature_verified=True,
        created_at__gte=timezone.now() - RECENT,
    ).exists()
    return OPERATIONAL if heard else UNKNOWN


CHECKS = (
    ("database", "Database", _database, DOWN),
    ("queue", "Background jobs", _queue, UNKNOWN),
    ("email", "Email", _email, UNKNOWN),
    ("payments", "Payment provider", _payments, UNKNOWN),
)


def _overall(states: list[str]) -> str:
    if DOWN in states:
        return DOWN
    if DEGRADED in states:
        return DEGRADED
    return UNKNOWN if UNKNOWN in states else OPERATIONAL


def measure() -> dict:
    services = []
    for key, name, check, on_error in CHECKS:
        try:
            state = check()
        except Exception:  # noqa: BLE001 - a status page must answer while a part is broken
            logger.warning("Status check %s could not run", key, exc_info=True)
            state = on_error
        services.append(
            {"id": key, "name": name, "state": state, "checkedAt": timezone.now().isoformat()}
        )
    return {
        "overall": _overall([s["state"] for s in services]),
        "updatedAt": timezone.now().isoformat(),
        "services": services,
        # There is no staff-written incident record yet, so the page hides this block.
        "incidents": [],
        "maintenance": [],
    }


def current() -> dict:
    try:
        cached = cache.get(CACHE_KEY)
    except Exception:  # noqa: BLE001 - the cache being down must not hide the status
        return measure()
    if cached is None:
        cached = measure()
        cache.set(CACHE_KEY, cached, CACHE_SECONDS)
    return cached
