"""Spec 03: engine registry, runner, outbox dispatch, circuit breaker."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from celery.exceptions import Retry
from django.utils import timezone

from apps.core.events import emit
from apps.core.models import AuditLog, DeadLetterEvent, InboxEvent, OutboxEvent
from apps.core.tasks import publish_outbox
from apps.engine import registry, runner, subscriptions
from apps.engine.breaker import CircuitBreaker, CircuitOpen
from apps.engine.dispatch import dispatch_event_by_id, publish_event
from apps.engine.models import EngineRun, RunStatus
from apps.engine.runner import EngineFailed, PermanentError, RetryableError
from apps.engine.tasks import run_engine_task

pytestmark = pytest.mark.django_db


@pytest.fixture
def calls():
    """Registers test engines; `calls` records every real execution."""
    log: list = []
    state = {"fail_times": 0, "error": RetryableError("boom")}

    @registry.register(
        "test.echo",
        queue="default",
        timeout_s=10,
        max_retries=2,
        budget="none",
        idem_key_fn=lambda p: p.get("event_id") or p["key"],
    )
    def echo(payload):
        log.append(payload)
        if state["fail_times"] > 0:
            state["fail_times"] -= 1
            raise state["error"]
        return {"ok": True, "tokens_in": 7, "cost_usd": "0.0025"}

    yield log, state
    registry.unregister("test.echo")


# ── registry ────────────────────────────────────────────────────────────────────
def test_register_rejects_bad_queue_and_money_off_critical():
    with pytest.raises(ValueError, match="unknown queue"):
        registry.register(
            "x.y", queue="fast", timeout_s=1, max_retries=0, budget="n", idem_key_fn=str
        )
    with pytest.raises(ValueError, match="critical"):
        registry.register(
            "payment.capture",
            queue="default",
            timeout_s=1,
            max_retries=0,
            budget="n",
            idem_key_fn=str,
        )


def test_builtin_engines_registered_and_money_ones_are_critical():
    by_name = {s.name: s for s in registry.all_engines()}
    assert by_name["billing.run_billing_cycle"].queue == "critical"
    assert by_name["billing.process_payouts"].queue == "critical"
    assert "privacy.process_export" in by_name and "trust.recompute_reputation" in by_name
    assert subscriptions.validate() == []


# ── runner ──────────────────────────────────────────────────────────────────────
def test_success_records_run_metrics_and_output(calls):
    run = runner.execute("test.echo", {"key": "a"})
    assert run.status == RunStatus.SUCCEEDED and run.attempts == 1
    assert run.tokens_in == 7 and run.cost_usd == Decimal("0.0025")
    assert run.output_ref == {"ok": True} and run.finished_at and run.started_at


def test_same_key_after_success_is_skipped_not_executed(calls):
    log, _ = calls
    runner.execute("test.echo", {"key": "a"})
    again = runner.execute("test.echo", {"key": "a"})
    assert again.status == RunStatus.SKIPPED_DUPLICATE
    assert len(log) == 1
    assert EngineRun.objects.filter(engine="test.echo", status=RunStatus.SUCCEEDED).count() == 1


def test_redelivered_finished_run_keeps_its_outcome(calls):
    first = runner.execute("test.echo", {"key": "a"})
    redelivered = runner.execute("test.echo", {"key": "a"}, run_uuid=str(first.uuid))
    assert redelivered.status == RunStatus.SUCCEEDED


def test_retry_then_dead_letter(calls):
    log, state = calls
    state["fail_times"] = 99
    payload = {"key": "k1", "event_id": "5f1f6c6e-0b0e-4a66-9d52-0d7f2f0a1111"}
    run = runner.execute("test.echo", payload)
    assert run.status == RunStatus.FAILED_RETRYABLE and run.attempts == 1
    run = runner.execute("test.echo", payload, run_uuid=str(run.uuid))
    assert run.status == RunStatus.FAILED_RETRYABLE and run.attempts == 2
    assert not DeadLetterEvent.objects.exists()
    run = runner.execute("test.echo", payload, run_uuid=str(run.uuid))  # max_retries=2 -> 3rd try
    assert run.status == RunStatus.FAILED_PERMANENT and run.attempts == 3
    assert len(log) == 3
    dead = DeadLetterEvent.objects.get()
    assert dead.consumer == "test.echo" and dead.attempts == 3 and "boom" in dead.error
    assert OutboxEvent.objects.filter(event_type="engine.dead_lettered").count() == 1
    assert AuditLog.objects.filter(action="engine.dead_lettered").exists()
    # a failed run never marks the subscriber as done: the event can be redelivered
    assert not InboxEvent.objects.exists()


def _worker_loop(name, payload, max_deliveries=10):
    """What a Celery worker does: call the task again (with run_uuid) after each Retry.

    Eager mode does not re-run a task from inside retry(), so the loop is done here.
    """
    kwargs = {}
    for _ in range(max_deliveries):
        try:
            return run_engine_task.apply(args=[name, payload], kwargs=kwargs).get()
        except Retry:
            kwargs = {"run_uuid": str(EngineRun.objects.get(engine=name).uuid)}
    raise AssertionError("never settled")


def test_celery_task_retries_until_dead_letter(calls):
    log, state = calls
    state["fail_times"] = 99
    with pytest.raises(EngineFailed):
        _worker_loop("test.echo", {"key": "k2"})
    run = EngineRun.objects.get(engine="test.echo", idem_key="k2")
    assert run.status == RunStatus.FAILED_PERMANENT and run.attempts == 3 and len(log) == 3


def test_task_retry_then_success(calls):
    log, state = calls
    state["fail_times"] = 1
    assert _worker_loop("test.echo", {"key": "k3"}) == {"ok": True}
    run = EngineRun.objects.get(engine="test.echo", idem_key="k3")
    assert run.status == RunStatus.SUCCEEDED and run.attempts == 2 and len(log) == 2


def test_permanent_error_dead_letters_at_once(calls):
    log, state = calls
    state["fail_times"] = 5
    state["error"] = PermanentError("bad input")
    run = runner.execute("test.echo", {"key": "k4"})
    assert run.status == RunStatus.FAILED_PERMANENT and run.attempts == 1
    assert DeadLetterEvent.objects.count() == 1


def test_retry_run_resets_and_requeues_a_dead_letter(calls, django_capture_on_commit_callbacks):
    log, state = calls
    state["fail_times"] = 1
    state["error"] = PermanentError("bad input")
    run = runner.execute("test.echo", {"key": "k5"})
    assert run.status == RunStatus.FAILED_PERMANENT
    with django_capture_on_commit_callbacks(execute=True):
        runner.retry_run(run)  # queued now, run by the eager worker after commit
    run.refresh_from_db()
    assert run.status == RunStatus.SUCCEEDED and run.attempts == 1
    with pytest.raises(PermanentError):
        runner.retry_run(run)  # only failed runs can be retried


# ── outbox + inbox ──────────────────────────────────────────────────────────────
def _event(event_type="test.happened"):
    return emit(event_type, "thing", "t-1", {"n": 1})


def test_duplicate_event_delivered_twice_runs_once(
    calls, monkeypatch, django_capture_on_commit_callbacks
):
    log, _ = calls
    monkeypatch.setitem(subscriptions.SUBSCRIPTIONS, "test.happened", ["test.echo"])
    event = _event()
    with django_capture_on_commit_callbacks(execute=True):
        publish_event(event)
        publish_event(event)  # broker redelivery / sweeper racing on_commit
    assert len(log) == 1
    assert log[0]["event_id"] == str(event.uuid) and log[0]["aggregate_id"] == "t-1"
    assert InboxEvent.objects.filter(event_id=event.uuid, consumer_name="test.echo").count() == 1
    statuses = sorted(EngineRun.objects.values_list("status", flat=True))
    assert statuses == [RunStatus.SKIPPED_DUPLICATE, RunStatus.SUCCEEDED]


def test_inbox_dedupe_is_per_subscriber(calls, monkeypatch, django_capture_on_commit_callbacks):
    log, _ = calls

    @registry.register(
        "test.second",
        queue="bulk",
        timeout_s=10,
        max_retries=0,
        budget="none",
        idem_key_fn=lambda p: "second:" + p["event_id"],
    )
    def second(payload):
        log.append("second")

    try:
        monkeypatch.setitem(
            subscriptions.SUBSCRIPTIONS, "test.happened", ["test.echo", "test.second"]
        )
        with django_capture_on_commit_callbacks(execute=True):
            publish_event(_event())
    finally:
        registry.unregister("test.second")
    assert len(log) == 2
    assert InboxEvent.objects.count() == 2


def test_emit_publishes_on_commit(calls, monkeypatch, django_capture_on_commit_callbacks):
    log, _ = calls
    monkeypatch.setitem(subscriptions.SUBSCRIPTIONS, "test.happened", ["test.echo"])
    with django_capture_on_commit_callbacks(execute=True):
        event = _event()
        assert OutboxEvent.objects.get(pk=event.pk).status == OutboxEvent.STATUS_PENDING
    assert OutboxEvent.objects.get(pk=event.pk).status == OutboxEvent.STATUS_PUBLISHED
    assert len(log) == 1
    assert dispatch_event_by_id(event.pk) == "already_published"


def test_event_without_subscribers_is_just_published():
    event = _event("nobody.listens")
    publish_outbox()
    assert OutboxEvent.objects.get(pk=event.pk).status == OutboxEvent.STATUS_PUBLISHED


def test_sweeper_publishes_only_events_older_than_min_age():
    old, young = _event(), _event()
    OutboxEvent.objects.filter(pk=old.pk).update(available_at=timezone.now() - timedelta(minutes=2))
    assert publish_outbox(min_age_s=30) == 1
    assert OutboxEvent.objects.get(pk=old.pk).status == OutboxEvent.STATUS_PUBLISHED
    assert OutboxEvent.objects.get(pk=young.pk).status == OutboxEvent.STATUS_PENDING


def test_sweeper_retries_failed_events_then_dead_letters_after_8(monkeypatch):
    event = _event()

    def boom(_event):
        raise RuntimeError("bus down")

    monkeypatch.setattr("apps.engine.dispatch.publish_event", boom)
    for attempt in range(1, 8):
        assert publish_outbox() == 0
        event.refresh_from_db()
        assert event.status == OutboxEvent.STATUS_FAILED and event.attempts == attempt
    publish_outbox()
    event.refresh_from_db()
    assert event.status == OutboxEvent.STATUS_DEAD_LETTER and "bus down" in event.last_error


# ── circuit breaker ─────────────────────────────────────────────────────────────
@pytest.fixture
def clock(monkeypatch):
    now = {"t": 1000.0}
    monkeypatch.setattr(CircuitBreaker, "_now", lambda self: now["t"])
    return now


def _fail():
    raise ConnectionError("down")


def test_breaker_opens_after_five_failures_and_closes_after_a_good_trial(clock):
    br = CircuitBreaker("svc-a")
    for _ in range(4):
        with pytest.raises(ConnectionError):
            br.call(_fail)
    assert br.state == "closed"
    with pytest.raises(ConnectionError):
        br.call(_fail)  # 5th consecutive failure
    assert br.state == "open"
    with pytest.raises(CircuitOpen):
        br.call(lambda: "never runs")
    clock["t"] += 59
    assert br.state == "open"
    clock["t"] += 2  # 61 s later: half-open, one trial allowed
    assert br.state == "half_open" and br.allow()
    assert br.call(lambda: "fine") == "fine"
    assert br.state == "closed"
    with pytest.raises(ConnectionError):  # counter was reset: one failure does not reopen
        br.call(_fail)
    assert br.state == "closed"


def test_breaker_failed_trial_reopens_at_once(clock):
    br = CircuitBreaker("svc-b")
    for _ in range(5):
        with pytest.raises(ConnectionError):
            br.call(_fail)
    clock["t"] += 61
    with pytest.raises(ConnectionError):
        br.call(_fail)
    assert br.state == "open"


def test_a_success_in_between_resets_the_failure_count(clock):
    br = CircuitBreaker("svc-c")
    for _ in range(4):
        with pytest.raises(ConnectionError):
            br.call(_fail)
    br.call(lambda: 1)
    for _ in range(4):
        with pytest.raises(ConnectionError):
            br.call(_fail)
    assert br.state == "closed"


# ── ported tasks keep their names and results ───────────────────────────────────
def test_ported_task_runs_as_engine_run():
    from apps.legal.tasks import process_due_deletions

    assert process_due_deletions.name == "usam.privacy.process_due_deletions"
    assert process_due_deletions() == 0
    run = EngineRun.objects.get(engine="privacy.process_due_deletions")
    assert run.status == RunStatus.SUCCEEDED and run.output_ref == {"value": 0}


def test_default_schedules_seeded_enabled_except_retention():
    import json

    from django_celery_beat.models import PeriodicTask

    rows = {p.name: p for p in PeriodicTask.objects.filter(name__startswith="usam-")}
    assert rows["usam-outbox-sweeper"].interval.every == 10
    assert json.loads(rows["usam-outbox-sweeper"].kwargs) == {"min_age_s": 30}
    assert rows["usam-billing-cycle"].crontab.hour == "2"
    assert str(rows["usam-billing-cycle"].crontab.timezone) == "Africa/Cairo"
    assert rows["usam-process-payouts"].enabled and rows["usam-reputation-recompute"].enabled
    assert rows["usam-privacy-retention"].enabled is False
