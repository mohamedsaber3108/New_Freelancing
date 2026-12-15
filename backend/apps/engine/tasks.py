"""Celery tasks of the engine runtime."""

from __future__ import annotations

import uuid

from celery import shared_task

from . import dispatch, runner
from .models import EngineRun, RunStatus


def _backoff(attempts: int) -> int:
    return min(5 * 2 ** max(attempts - 1, 0), 300)


def _run(task, name: str, payload: dict, run_uuid: str | None):
    run = runner.execute(name, payload, run_uuid=run_uuid)
    if run.status == RunStatus.FAILED_RETRYABLE:
        # Same run row on every retry, so attempts add up and the unique key is stable.
        raise task.retry(
            kwargs={"run_uuid": str(run.uuid)},
            countdown=_backoff(run.attempts),
            max_retries=None,  # the runner bounds attempts with the engine's own max_retries
        )
    if run.status == RunStatus.FAILED_PERMANENT:
        raise runner.EngineFailed(f"{run.engine}: {run.error}")
    result = getattr(run, "result", None)
    if isinstance(result, dict) and list(result) == ["value"]:
        return result["value"]  # engines that return a bare value are wrapped by the runner
    return result


def run_scheduled(task, name: str, payload: dict | None = None, run_uuid: str | None = None):
    """Entry for the old `usam.*` tasks (beat, callers): fresh key per call, then the normal path.

    On a retry the task is called again with `run_uuid`; the payload is then read back from the
    run so the idempotency key stays the same.
    """
    if run_uuid:
        payload = EngineRun.objects.get(uuid=run_uuid).input_ref
    else:
        payload = {"run_key": uuid.uuid4().hex, **(payload or {})}
    return _run(task, name, payload, run_uuid)


@shared_task(bind=True, name="usam.engine.run")
def run_engine_task(self, name: str, payload: dict, run_uuid: str | None = None):
    return _run(self, name, payload, run_uuid)


@shared_task(bind=True, name="usam.engine.run_ai")
def run_ai_engine_task(self, name: str, payload: dict, run_uuid: str | None = None):
    """Same as run_engine_task; a separate name so the AI_QUEUE_RATE_LIMIT annotation applies."""
    return _run(self, name, payload, run_uuid)


def task_for(spec):
    return run_ai_engine_task if spec.queue == "ai" else run_engine_task


@shared_task(bind=True, name="usam.engine.recompute_reputation")
def recompute_reputation(self, run_uuid: str | None = None):
    """Daily reputation recompute (beat 03:00 Africa/Cairo)."""
    return run_scheduled(self, "trust.recompute_reputation", run_uuid=run_uuid)


@shared_task(name="usam.engine.dispatch_event")
def dispatch_event(event_pk) -> str:
    return dispatch.dispatch_event_by_id(event_pk)
