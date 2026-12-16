"""Spec 13 task 4: WebSocket connections, Celery task time per queue, DB queries per request,
and the SLO target read from a setting. Redis is replaced by a small in-memory stand-in."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator

from apps.core import metrics, telemetry
from apps.core.models import AuditLog

ROOT = Path(__file__).resolve().parents[2]


class FakePipe:
    def __init__(self, r):
        self.r, self.ops = r, []

    def __getattr__(self, name):
        return lambda *a: self.ops.append((name, a)) or self

    def execute(self):
        return [getattr(self.r, n)(*a) for n, a in self.ops]


class FakeRedis:
    def __init__(self):
        self.h, self.s = {}, {}

    def pipeline(self):
        return FakePipe(self)

    def hincrby(self, key, f, n):
        d = self.h.setdefault(key, {})
        d[f] = int(d.get(f, 0)) + n

    def hincrbyfloat(self, key, f, n):
        d = self.h.setdefault(key, {})
        d[f] = float(d.get(f, 0)) + n

    def hgetall(self, key):
        return {k.encode(): str(v).encode() for k, v in self.h.get(key, {}).items()}

    def sadd(self, key, v):
        self.s.setdefault(key, set()).add(v)

    def srem(self, key, v):
        self.s.setdefault(key, set()).discard(v)

    def smembers(self, key):
        return {v.encode() if isinstance(v, str) else v for v in self.s.get(key, set())}

    def scard(self, key):
        return len(self.s.get(key, set()))

    def llen(self, key):
        return 0


@pytest.fixture
def fake(settings, monkeypatch):
    settings.METRICS_ENABLED = True
    r = FakeRedis()
    monkeypatch.setattr(telemetry, "redis_client", lambda: r)
    monkeypatch.setattr(telemetry, "_started", {})
    return r


def _samples(name):
    out = {}
    for fam in metrics.UsamCollector().collect():
        for s in fam.samples:
            if s.name == name:
                out[tuple(sorted(s.labels.items()))] = s.value
    return out


def test_nothing_is_written_while_metrics_are_off(settings, monkeypatch):
    settings.METRICS_ENABLED = False
    monkeypatch.setattr(telemetry, "redis_client", lambda: pytest.fail("Redis was used"))
    telemetry.ws_connected("c1")
    telemetry.task_started("t1")
    telemetry.observe("db_queries_per_request", "v", 3, telemetry.QUERY_BUCKETS)


def test_websocket_connections_count_opens_and_closes(fake):
    telemetry.ws_connected("a")
    telemetry.ws_connected("b")
    telemetry.ws_connected("b")  # same socket twice counts once
    assert _samples("usam_websocket_connections")[()] == 2
    telemetry.ws_disconnected("a")
    assert _samples("usam_websocket_connections")[()] == 1


@pytest.mark.django_db(transaction=True)
def test_the_consumer_counts_a_socket_while_it_is_open(fake):
    from config.asgi import application

    async def go():
        comm = WebsocketCommunicator(
            application, "/ws/", headers=[(b"origin", b"http://localhost")]
        )
        ok, _ = await comm.connect()
        assert ok and len(fake.s[telemetry.WS_KEY]) == 1
        await comm.disconnect()
        assert len(fake.s[telemetry.WS_KEY]) == 0

    async_to_sync(go)()


def test_celery_task_time_is_filed_under_its_queue(fake, monkeypatch):
    clock = iter([100.0, 100.4, 100.4, 107.0])
    monkeypatch.setattr(telemetry.time, "monotonic", lambda: next(clock))
    telemetry.task_started("t1")
    telemetry.task_finished("t1", "ai")  # 0.4 s: the 0.5 bucket
    telemetry.task_started("t2")
    telemetry.task_finished("t2", "ai")  # 6.6 s: the 10 bucket
    telemetry.task_finished("never-started", "ai")  # ignored
    b = _samples("usam_celery_task_seconds_bucket")
    assert b[(("le", "0.5"), ("queue", "ai"))] == 1
    assert b[(("le", "10"), ("queue", "ai"))] == 2
    assert b[(("le", "+Inf"), ("queue", "ai"))] == 2
    assert _samples("usam_celery_task_seconds_count")[(("queue", "ai"),)] == 2
    assert _samples("usam_celery_task_seconds_sum")[(("queue", "ai"),)] == pytest.approx(7.0)


def test_celery_signals_use_the_routing_key_as_the_queue(fake, monkeypatch):
    from celery.signals import task_postrun, task_prerun

    telemetry.connect_celery_signals()
    task = SimpleNamespace(request=SimpleNamespace(delivery_info={"routing_key": "bulk"}))
    task_prerun.send(sender=None, task_id="x1", task=task)
    task_postrun.send(sender=None, task_id="x1", task=task)
    assert _samples("usam_celery_task_seconds_count")[(("queue", "bulk"),)] == 1


@pytest.mark.django_db
def test_db_queries_per_request_are_counted_per_view(fake):
    def view(request):
        list(AuditLog.objects.all()[:1])
        AuditLog.objects.count()
        AuditLog.objects.count()
        return "ok"

    request = SimpleNamespace(resolver_match=SimpleNamespace(view_name="things-list"))
    assert telemetry.QueryCountMiddleware(view)(request) == "ok"
    b = _samples("usam_db_queries_per_request_bucket")
    assert b[(("le", "2"), ("view", "things-list"))] == 0
    assert b[(("le", "5"), ("view", "things-list"))] == 1
    assert _samples("usam_db_queries_per_request_sum")[(("view", "things-list"),)] == 3


def test_a_redis_outage_does_not_break_a_write_or_the_scrape(settings, monkeypatch):
    settings.METRICS_ENABLED = True

    def boom():
        raise OSError("redis is down")

    monkeypatch.setattr(telemetry, "redis_client", boom)
    telemetry.ws_connected("a")
    telemetry.observe("celery_task_seconds", "q", 1, telemetry.TASK_BUCKETS)
    names = {f.name for f in metrics.UsamCollector().collect()}
    assert {"usam_websocket_connections", "usam_slo_availability_target"} <= names


def test_the_slo_targets_come_from_settings_with_the_spec_values(settings):
    assert _samples("usam_slo_availability_target")[()] == 0.999  # 00_ANALYSIS/06 section 5.1
    assert _samples("usam_slo_api_read_p95_seconds")[()] == 0.25
    settings.SLO_AVAILABILITY_TARGET = 0.995
    assert _samples("usam_slo_availability_target")[()] == 0.995


def test_the_burn_rate_alert_reads_the_target_and_repeats_no_number():
    text = (ROOT / "deploy/observability/alerts.yml").read_text()
    assert "usam_slo_availability_target" in text
    assert "0.005" not in text and "99.5" not in text
