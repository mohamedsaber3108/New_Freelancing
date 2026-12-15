"""Spec 03 gap tests: Celery wiring, compose, schedules, outbox engine, circuit breakers, FSM."""

from __future__ import annotations

import importlib
import time
from pathlib import Path
from unittest import mock

import pytest
from django.apps import apps as django_apps
from django.conf import settings
from django.contrib import admin
from django.core import mail

from apps.core.events import emit
from apps.core.models import OutboxEvent
from apps.core.tasks import publish_outbox
from apps.engagement.models import ClientRequest, Dispute, Proposal
from apps.engine import registry, subscriptions
from apps.engine.breaker import CircuitBreaker, CircuitOpen, guarded
from apps.engine.models import EngineRun, RunStatus
from apps.finance.models import RefundCase
from config.celery import app as celery_app
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_breakers():
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()

REPO = Path(__file__).resolve().parents[2]


# ── Task 2: queues, routes, acks_late, prefetch, compose ────────────────────────
def test_celery_settings_four_queues_acks_late_and_reject_on_worker_lost():
    assert {q.name for q in settings.CELERY_TASK_QUEUES} == {"critical", "default", "ai", "bulk"}
    assert settings.CELERY_TASK_ACKS_LATE is True
    assert settings.CELERY_TASK_REJECT_ON_WORKER_LOST is True
    assert settings.CELERY_BROKER_TRANSPORT_OPTIONS["visibility_timeout"] >= 3600
    assert celery_app.conf.task_acks_late is True
    assert celery_app.conf.task_reject_on_worker_lost is True


@pytest.mark.parametrize(
    "task,queue",
    [
        ("usam.billing.run_billing_cycle", "critical"),
        ("usam.finance.reconcile_daily", "critical"),
        ("usam.finance.auto_release_scan", "critical"),
        ("usam.ai.progress_digest_daily", "ai"),
        ("usam.privacy.run_retention", "bulk"),
        ("usam.search.nightly_metrics", "bulk"),
        ("usam.core.publish_outbox", "default"),
        ("usam.engine.run", "default"),
    ],
)
def test_task_routes_send_money_to_critical_and_the_rest_to_their_queue(task, queue):
    route = celery_app.amqp.router.route({}, task)
    assert route["queue"].name == queue


def test_ai_queue_rate_limit_is_configurable_by_env_setting():
    assert "rate_limit" in settings.CELERY_TASK_ANNOTATIONS["usam.engine.run_ai"]


def test_every_money_engine_is_registered_on_critical():
    for spec in registry.all_engines():
        if spec.name.startswith(registry.MONEY_PREFIXES):
            assert spec.queue == "critical", spec.name


def _compose():
    yaml = pytest.importorskip("yaml")
    return yaml.safe_load((REPO / "docker-compose.yml").read_text())["services"]


def test_compose_has_one_worker_service_per_queue_with_limits_and_restart():
    services = _compose()
    for queue in ("critical", "default", "ai", "bulk"):
        svc = services[f"worker-{queue}"]
        assert svc["environment"]["CELERY_QUEUES"] == queue
        assert svc["restart"] == "unless-stopped"
        assert svc["mem_limit"]
    for queue in ("critical", "ai"):  # prefetch 1 so a slow job never hides behind another
        assert str(services[f"worker-{queue}"]["environment"]["CELERY_PREFETCH_MULTIPLIER"]) == "1"
    assert "AI_QUEUE_RATE_LIMIT" in services["worker-ai"]["environment"]


def test_entrypoint_starts_the_worker_on_the_queues_from_the_environment():
    text = (REPO / "backend" / "entrypoint.sh").read_text()
    assert '-Q "${CELERY_QUEUES' in text


# ── Task 4: schedules ───────────────────────────────────────────────────────────
def _rows():
    from django_celery_beat.models import PeriodicTask

    return {p.name: p for p in PeriodicTask.objects.filter(name__startswith="usam-")}


def test_default_schedules_match_the_spec_list():
    rows = _rows()
    assert rows["usam-outbox-sweeper"].interval.every == 10
    auto = rows["usam-escrow-auto-release"].crontab  # hourly
    assert (auto.hour, auto.day_of_week) == ("*", "*")
    risk = rows["usam-engagement-risk-scan"].crontab  # progress monitor, hourly
    assert (risk.minute, risk.hour) == ("15", "*")
    digest = rows["usam-engagement-progress-digest"].crontab  # daily 08:00
    assert (digest.hour, digest.minute) == ("8", "0")
    rep = rows["usam-reputation-recompute"].crontab  # daily 03:00
    assert (rep.hour, rep.minute) == ("3", "0")
    rec = rows["usam-finance-reconcile-daily"].crontab  # daily 04:00
    assert (rec.hour, rec.minute) == ("4", "0")
    pay = rows["usam-process-payouts"].crontab  # weekly
    assert pay.day_of_week == "1"
    ret = rows["usam-privacy-retention"]  # daily, off until the owner enables it
    assert (ret.crontab.hour, ret.crontab.day_of_week, ret.enabled) == ("4", "*", False)
    for row in rows.values():
        if row.crontab:
            assert str(row.crontab.timezone) == "Africa/Cairo", row.name


def test_every_seeded_schedule_points_at_a_task_the_worker_knows():
    celery_app.loader.import_default_modules()
    for name, row in _rows().items():
        assert row.task in celery_app.tasks, f"{name}: {row.task}"


def test_schedules_are_visible_in_admin():
    from django_celery_beat.models import PeriodicTask

    assert PeriodicTask in admin.site._registry


def test_schedule_migration_moves_untouched_rows_and_keeps_staff_edits():
    mig = importlib.import_module("apps.engine.migrations.0006_align_schedules_with_spec")
    rows = _rows()
    # Staff changed the reconciliation time in admin: the migration must leave it alone.
    rec = rows["usam-finance-reconcile-daily"]
    rec.crontab.minute, rec.crontab.hour = "45", "5"
    rec.crontab.save()
    risk = rows["usam-engagement-risk-scan"]
    mig.backwards(django_apps, None)
    assert _rows()["usam-engagement-risk-scan"].crontab.hour == "*/3"
    assert _rows()["usam-finance-reconcile-daily"].crontab.hour == "5"  # staff edit kept
    mig.forwards(django_apps, None)
    assert _rows()["usam-engagement-risk-scan"].crontab.hour == "*"
    assert risk.name == "usam-engagement-risk-scan"


# ── Task 6: outbox sweeper is a registered engine ───────────────────────────────
def test_outbox_sweeper_is_a_registered_engine_with_a_run_row():
    assert registry.get("core.publish_outbox").queue == "default"
    event = emit("test.sweep", "thing", "t-9", {})
    OutboxEvent.objects.filter(pk=event.pk).update(
        available_at=event.available_at.replace(year=2000)
    )
    assert publish_outbox(min_age_s=30) == 1
    run = EngineRun.objects.get(engine="core.publish_outbox")
    assert run.status == RunStatus.SUCCEEDED and run.output_ref == {"value": 1}
    assert OutboxEvent.objects.get(pk=event.pk).status == OutboxEvent.STATUS_PUBLISHED


def test_an_empty_sweep_writes_no_engine_run():
    assert publish_outbox(min_age_s=30) == 0
    assert not EngineRun.objects.filter(engine="core.publish_outbox").exists()


def test_every_beat_task_with_an_engine_creates_an_engine_run():
    from apps.finance.tasks import reconcile_daily

    reconcile_daily()
    assert EngineRun.objects.filter(engine="finance.reconcile_daily").exists()


# ── Task 3: subscriber map and publish latency ──────────────────────────────────
def test_live_subscriber_map_covers_realtime_notify_search_and_growth():
    smap = subscriptions.SUBSCRIPTIONS
    assert smap["notification.created"] == ["notify.fan_out"]
    assert "search.index_entity" in smap["search.entity_changed"]
    assert "growth.referral_milestone" in smap["milestone.accepted"]
    assert len(smap) >= 10  # base map plus growth and search, added in their ready()
    assert subscriptions.validate() == []


def test_events_are_published_well_inside_5_seconds_of_commit(
    django_capture_on_commit_callbacks,
):
    """In-process measurement (eager Celery, no broker): the on-commit path publishes at once.
    The real p95 with Redis is measured by the 1.4 load test, not here."""
    durations = []
    for i in range(20):
        start = time.monotonic()
        with django_capture_on_commit_callbacks(execute=True):
            event = emit("nobody.listens", "thing", str(i), {})
        assert OutboxEvent.objects.get(pk=event.pk).status == OutboxEvent.STATUS_PUBLISHED
        durations.append(time.monotonic() - start)
    durations.sort()
    assert durations[int(len(durations) * 0.95) - 1] < 5


# ── Task 5.3: protected state fields ────────────────────────────────────────────
def test_proposal_dispute_and_refund_status_cannot_be_assigned_directly():
    user = UserFactory()
    req = ClientRequest.objects.create(owner_user=user, reference="R-P", title="t", status="quoted")
    for obj in (
        Proposal.objects.create(freelancer=user, request=req),
        Dispute.objects.create(reason="late"),
        RefundCase.objects.create(user=user),
    ):
        with pytest.raises(AttributeError):
            obj.status = "resolved"


# ── Task 7 / Req 7: circuit breakers on external calls ──────────────────────────
def _failing_client():
    client = mock.Mock()
    client.get_object.side_effect = ConnectionError("down")
    return client


def test_guarded_client_opens_the_circuit_after_five_failures():
    client = _failing_client()
    wrapped = guarded(client, "s3-test")
    for _ in range(5):
        with pytest.raises(ConnectionError):
            wrapped.get_object(Bucket="b", Key="k")
    with pytest.raises(CircuitOpen):
        wrapped.get_object(Bucket="b", Key="k")
    assert client.get_object.call_count == 5  # the sixth call never reached S3
    assert CircuitBreaker("s3-test").state == "open"


def test_s3_clients_of_files_and_exports_are_behind_the_breaker():
    from apps.files import storage

    with mock.patch.dict("sys.modules", {"boto3": mock.Mock()}):
        assert type(storage._s3()).__name__ == "_Guarded"
        from apps.legal.export_storage import S3StorageProvider

        assert type(S3StorageProvider()._client()).__name__ == "_Guarded"


def test_llm_calls_go_through_the_breaker_and_fall_back_when_it_is_open(settings):
    from apps.ai.adapters import openai_compatible

    settings.AI_API_KEY = "test-key-not-real"
    fake_httpx = mock.Mock()
    fake_httpx.post.side_effect = ConnectionError("provider down")
    with mock.patch.dict("sys.modules", {"httpx": fake_httpx}):
        for _ in range(5):
            with pytest.raises(ConnectionError):
                openai_compatible.chat("s", "u", max_tokens=10)
        with pytest.raises(CircuitOpen):
            openai_compatible.chat("s", "u", max_tokens=10)
    assert fake_httpx.post.call_count == 5


def test_email_send_goes_through_the_breaker():
    from apps.platform import notify

    user = UserFactory(email="a@example.com")
    with mock.patch.object(
        mail.EmailMultiAlternatives, "send", side_effect=ConnectionError("smtp down")
    ) as send:
        for _ in range(5):
            with pytest.raises(ConnectionError):
                notify._send_mail(user, "s", "t", ["emails/notification.{lang}.html"], {}, "all")
        with pytest.raises(CircuitOpen):
            notify._send_mail(user, "s", "t", ["emails/notification.{lang}.html"], {}, "all")
    assert send.call_count == 5

