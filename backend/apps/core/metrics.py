"""Prometheus scrape endpoint (spec 13 task 4). Off unless METRICS_ENABLED is true.

Internal scrape only. A request is served when ALL of these hold:
- METRICS_ENABLED is true (otherwise 404, as if the route did not exist);
- it carries no X-Forwarded-For header (the public nginx always adds one, so anything that came
  through the edge is refused; Prometheus reaches `web:8000` directly on the compose network);
- the caller address is private or loopback;
- if METRICS_TOKEN is set, the request sends `Authorization: Bearer <token>`.
"""

from __future__ import annotations

import hmac
import ipaddress
from datetime import timedelta

from django.conf import settings
from django.http import Http404, HttpResponseForbidden
from django.utils import timezone
from django_prometheus.exports import ExportToDjangoView
from prometheus_client import REGISTRY
from prometheus_client.core import GaugeMetricFamily, HistogramMetricFamily

QUEUES = ("critical", "default", "ai", "bulk")


def _internal_caller(request) -> bool:
    if request.META.get("HTTP_X_FORWARDED_FOR"):
        return False
    try:
        addr = ipaddress.ip_address(request.META.get("REMOTE_ADDR", ""))
    except ValueError:
        return False
    return addr.is_private or addr.is_loopback


def _token_ok(request) -> bool:
    expected = getattr(settings, "METRICS_TOKEN", "")
    if not expected:
        return True
    sent = request.META.get("HTTP_AUTHORIZATION", "")
    return hmac.compare_digest(sent, f"Bearer {expected}")


class UsamCollector:
    """Business metrics computed at scrape time (every 15 to 60 s, two cheap queries)."""

    def collect(self):
        depth = GaugeMetricFamily(
            "usam_celery_queue_depth", "Tasks waiting per queue", labels=["queue"]
        )
        try:
            import redis

            client = redis.Redis.from_url(settings.CELERY_BROKER_URL, socket_timeout=2)
            for queue in QUEUES:
                depth.add_metric([queue], client.llen(queue))
        except Exception:  # noqa: BLE001 - a broker outage must not break the scrape
            pass
        yield depth

        runs = GaugeMetricFamily(
            "usam_engine_runs_24h", "Engine runs in the last 24 h", labels=["engine", "status"]
        )
        cost = GaugeMetricFamily("usam_ai_cost_usd_24h", "Engine/AI cost in the last 24 h")
        try:
            from django.db.models import Count, Sum

            from apps.engine.models import EngineRun

            since = timezone.now() - timedelta(hours=24)
            rows = EngineRun.objects.filter(created_at__gte=since)
            for row in rows.values("engine", "status").annotate(n=Count("id")):
                runs.add_metric([row["engine"], row["status"]], row["n"])
            cost.add_metric([], float(rows.aggregate(t=Sum("cost_usd"))["t"] or 0))
        except Exception:  # noqa: BLE001
            pass
        yield runs
        yield cost
        yield from _shared_metrics()
        yield from _slo_metrics()


def _slo_metrics():
    """The SLO targets from settings (spec 13 req 3.4), so alert rules and dashboards read the
    number from one place instead of repeating it."""
    yield GaugeMetricFamily(
        "usam_slo_availability_target",
        "Availability target for the API (0 to 1)",
        value=float(settings.SLO_AVAILABILITY_TARGET),
    )
    yield GaugeMetricFamily(
        "usam_slo_api_read_p95_seconds",
        "p95 latency target for API reads, in seconds",
        value=float(settings.SLO_API_READ_P95_SECONDS),
    )


def _shared_metrics():
    """WebSocket connections, Celery task time per queue and DB queries per request: written to
    Redis by the asgi, worker and web processes (apps/core/telemetry.py), read here."""
    from . import telemetry

    ws = GaugeMetricFamily("usam_websocket_connections", "Open WebSocket connections")
    try:
        ws.add_metric([], telemetry.ws_count())
    except Exception:  # noqa: BLE001 - a broker outage must not break the scrape
        pass
    yield ws
    for name, help_text, label, buckets in (
        (
            "celery_task_seconds",
            "Celery task run time in seconds, per queue",
            "queue",
            telemetry.TASK_BUCKETS,
        ),
        (
            "db_queries_per_request",
            "SQL statements run per request, per view",
            "view",
            telemetry.QUERY_BUCKETS,
        ),
    ):
        family = HistogramMetricFamily(f"usam_{name}", help_text, labels=[label])
        try:
            for value, cumulative, total in telemetry.read_histogram(name, buckets):
                family.add_metric([value], cumulative, total)
        except Exception:  # noqa: BLE001
            pass
        yield family


_registered = False


def _ensure_collector() -> None:
    global _registered
    if not _registered:
        REGISTRY.register(UsamCollector())
        _registered = True


def metrics_view(request):
    if not getattr(settings, "METRICS_ENABLED", False):
        raise Http404
    if not _internal_caller(request) or not _token_ok(request):
        return HttpResponseForbidden("internal scrape only")
    _ensure_collector()
    return ExportToDjangoView(request)
