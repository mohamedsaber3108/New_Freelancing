"""Metrics that come from more than one process (spec 13 task 4): WebSocket connections, Celery
task time per queue, and DB queries per request.

The web, asgi and worker processes are separate containers and `/metrics` is served by web only.
So these three are written to Redis (the broker's database, keys under `usam:tm:`) and read back
at scrape time by `apps.core.metrics.UsamCollector`. Every write is best effort: a Redis outage
must never slow or fail a request, a socket or a task, so errors are swallowed after a short
timeout. Nothing is written unless METRICS_ENABLED is true.

shortcut: the WebSocket count is a Redis set of channel names. A consumer that dies without a
clean disconnect (a killed container) leaves its name behind until the set is cleared (restart of
the asgi service clears nothing; run `redis-cli del usam:tm:ws`). Move to heartbeats if that
drifts in practice.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterable

from django.conf import settings
from django.db import connection

logger = logging.getLogger(__name__)

PREFIX = "usam:tm:"
WS_KEY = PREFIX + "ws"
TASK_BUCKETS = (0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30, 60, 300)
QUERY_BUCKETS = (1, 2, 5, 10, 20, 30, 50, 100, 200)

_client = None


def enabled() -> bool:
    return bool(getattr(settings, "METRICS_ENABLED", False))


def redis_client():
    """One shared client with a short timeout. Tests replace this function."""
    global _client
    if _client is None:
        import redis

        _client = redis.Redis.from_url(settings.CELERY_BROKER_URL, socket_timeout=0.3)
    return _client


def _safe(fn):
    try:
        return fn()
    except Exception:  # noqa: BLE001 - metrics must never break the caller
        logger.debug("telemetry write failed", exc_info=True)
        return None


# ── histograms ──────────────────────────────────────────────────────────────────
def observe(name: str, label: str, value: float, buckets: Iterable[float]) -> None:
    """Count one observation in the first bucket whose upper bound holds it (read back as a
    cumulative Prometheus histogram)."""
    if not enabled():
        return
    field = next((f"le{b}" for b in buckets if value <= b), "leinf")

    def write():
        r = redis_client()
        key = f"{PREFIX}h:{name}:{label}"
        pipe = r.pipeline()
        pipe.hincrby(key, field, 1)
        pipe.hincrbyfloat(key, "sum", value)
        pipe.sadd(f"{PREFIX}labels:{name}", label)
        pipe.execute()

    _safe(write)


def read_histogram(name: str, buckets: Iterable[float]) -> list[tuple[str, list, float]]:
    """[(label, [(le, cumulative count)...], sum)] for the collector."""
    r = redis_client()
    out = []
    for raw in sorted(r.smembers(f"{PREFIX}labels:{name}")):
        label = raw.decode() if isinstance(raw, bytes) else raw
        row = {
            (k.decode() if isinstance(k, bytes) else k): (v.decode() if isinstance(v, bytes) else v)
            for k, v in r.hgetall(f"{PREFIX}h:{name}:{label}").items()
        }
        running, cumulative = 0, []
        for b in buckets:
            running += int(row.get(f"le{b}", 0))
            cumulative.append((str(b), running))
        running += int(row.get("leinf", 0))
        cumulative.append(("+Inf", running))
        out.append((label, cumulative, float(row.get("sum", 0))))
    return out


# ── WebSocket connections ───────────────────────────────────────────────────────
def ws_connected(channel_name: str) -> None:
    if enabled():
        _safe(lambda: redis_client().sadd(WS_KEY, channel_name))


def ws_disconnected(channel_name: str) -> None:
    if enabled():
        _safe(lambda: redis_client().srem(WS_KEY, channel_name))


def ws_count() -> int:
    return int(redis_client().scard(WS_KEY))


# ── Celery task time per queue ──────────────────────────────────────────────────
_started: dict[str, float] = {}


def task_started(task_id: str) -> None:
    if enabled():
        _started[task_id] = time.monotonic()


def task_finished(task_id: str, queue: str) -> None:
    began = _started.pop(task_id, None)
    if began is not None:
        observe("celery_task_seconds", queue or "default", time.monotonic() - began, TASK_BUCKETS)


def connect_celery_signals() -> None:
    from celery.signals import task_postrun, task_prerun

    def _pre(task_id=None, **_):
        task_started(task_id)

    def _post(task_id=None, task=None, **_):
        info = getattr(getattr(task, "request", None), "delivery_info", None) or {}
        task_finished(task_id, info.get("routing_key") or "default")

    task_prerun.connect(_pre, weak=False, dispatch_uid="usam.tm.pre")
    task_postrun.connect(_post, weak=False, dispatch_uid="usam.tm.post")


# ── DB queries per request ──────────────────────────────────────────────────────
class QueryCountMiddleware:
    """Counts the SQL statements of each request and files the count under the view's name."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        count = 0

        def counter(execute, sql, params, many, context):
            nonlocal count
            count += 1
            return execute(sql, params, many, context)

        with connection.execute_wrapper(counter):
            response = self.get_response(request)
        match = getattr(request, "resolver_match", None)
        observe(
            "db_queries_per_request",
            (match.view_name if match else "") or "unknown",
            count,
            QUERY_BUCKETS,
        )
        return response
