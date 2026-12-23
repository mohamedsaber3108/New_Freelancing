"""
Engine runner: dedupe, EngineRun lifecycle, timing, error mapping, dead-letter.

`execute()` is the synchronous core (one attempt). `enqueue()` creates the run and sends it to
the engine's queue. The Celery task in `tasks.py` calls `execute()` and re-queues itself while
the run ends `failed_retryable`.

Error mapping: `PermanentError` never retries. `RetryableError` and any other exception are
retried until `max_retries` is used up, then the run becomes `failed_permanent`, is copied to
`DeadLetterEvent`, and `engine.dead_lettered` is emitted.
"""

from __future__ import annotations

import logging
import time
import uuid as uuid_lib
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core import audit
from apps.core.events import already_processed, emit, mark_processed
from apps.core.models import DeadLetterEvent

from . import registry
from .models import EngineRun, RunStatus

logger = logging.getLogger("usam")

_METRIC_KEYS = ("cost_usd", "tokens_in", "tokens_out")
_RETRYABLE_STATES = (RunStatus.FAILED_RETRYABLE, RunStatus.FAILED_PERMANENT)


class RetryableError(Exception):
    """Transient failure (network, lock, provider 5xx). The run is retried."""


class PermanentError(Exception):
    """Bad input or a rule violation. Retrying cannot help; dead-letter at once."""


class EngineFailed(Exception):
    """Raised by the Celery task wrapper so a dead-lettered run shows as FAILURE in Celery."""


class _Duplicate(Exception):
    pass


def _key(spec, payload: dict) -> str:
    return str(spec.idem_key_fn(payload))[:200]


def new_run(name: str, payload: dict) -> EngineRun:
    spec = registry.get(name)
    return EngineRun.objects.create(engine=name, idem_key=_key(spec, payload), input_ref=payload)


def execute(name: str, payload: dict, run_uuid: str | None = None) -> EngineRun:
    """Run one attempt. The returned run carries the engine's raw result as `run.result`."""
    spec = registry.get(name)
    run = EngineRun.objects.get(uuid=run_uuid) if run_uuid else new_run(name, payload)
    run.result = None
    if run.status in (RunStatus.SUCCEEDED, RunStatus.SKIPPED_DUPLICATE):
        return run  # broker redelivery of a finished run: never overwrite its outcome
    event_id = payload.get("event_id")

    duplicate = EngineRun.objects.filter(
        engine=name, idem_key=run.idem_key, status=RunStatus.SUCCEEDED
    ).exclude(pk=run.pk).exists() or (event_id and already_processed(event_id, name))
    if duplicate:
        return _finish(run, RunStatus.SKIPPED_DUPLICATE)

    run.attempts += 1
    run.status = RunStatus.RUNNING
    run.started_at = run.started_at or timezone.now()
    run.save(update_fields=["attempts", "status", "started_at", "updated_at"])
    t0 = time.monotonic()
    try:
        with transaction.atomic():
            result = spec.fn(payload)
            # Same transaction as the engine's writes: a consumer is recorded as done only if
            # its effects committed. A concurrent twin loses the unique insert and rolls back.
            if event_id and not mark_processed(event_id, name):
                raise _Duplicate
    except _Duplicate:
        return _finish(run, RunStatus.SKIPPED_DUPLICATE, t0=t0)
    except PermanentError as exc:
        return _fail(run, spec, payload, exc, t0, permanent=True)
    except Exception as exc:  # noqa: BLE001 - every unknown error is treated as transient
        return _fail(run, spec, payload, exc, t0, permanent=False)

    result = result if isinstance(result, dict) else ({} if result is None else {"value": result})
    metrics = {k: result.pop(k) for k in _METRIC_KEYS if k in result}
    for k, v in metrics.items():
        setattr(run, k, Decimal(str(v)) if k == "cost_usd" else int(v))
    run.output_ref = _jsonable(result)
    run.result = result
    run.error = ""
    try:
        with transaction.atomic():
            return _finish(run, RunStatus.SUCCEEDED, t0=t0)
    except IntegrityError:
        # A twin run succeeded between our check and now (unique partial index).
        run.output_ref = {}
        return _finish(run, RunStatus.SKIPPED_DUPLICATE, t0=t0)


def _jsonable(value: dict) -> dict:
    import json

    return json.loads(json.dumps(value, default=str))


def _finish(run: EngineRun, status: str, *, t0: float | None = None) -> EngineRun:
    run.status = status
    run.finished_at = timezone.now()
    if t0 is not None:
        run.duration_ms = int((time.monotonic() - t0) * 1000)
    run.save()
    return run


def _fail(run, spec, payload, exc, t0, *, permanent: bool) -> EngineRun:
    run.error = f"{type(exc).__name__}: {exc}"[:2000]
    if permanent or run.attempts > spec.max_retries:
        _finish(run, RunStatus.FAILED_PERMANENT, t0=t0)
        _dead_letter(run, payload)
    else:
        _finish(run, RunStatus.FAILED_RETRYABLE, t0=t0)
    logger.warning("engine %s attempt %s failed: %s", run.engine, run.attempts, run.error)
    return run


def _dead_letter(run: EngineRun, payload: dict) -> None:
    """Quarantine + tell staff. Staff see it on the Engines screen and in the audit log."""
    try:
        event_id = uuid_lib.UUID(str(payload.get("event_id")))
    except (ValueError, TypeError):
        event_id = None
    DeadLetterEvent.objects.create(
        original_event_id=event_id,
        event_type=str(payload.get("event_type", f"engine.{run.engine}"))[:128],
        consumer=run.engine,
        attempts=run.attempts,
        payload=payload,
        error=run.error,
    )
    body = {"engine": run.engine, "idem_key": run.idem_key, "attempts": run.attempts}
    emit("engine.dead_lettered", "engine_run", str(run.uuid), body)
    audit.record(
        "engine.dead_lettered",
        resource_type="engine_run",
        resource_id=str(run.uuid),
        after={**body, "error": run.error[:300]},
    )
    logger.error("engine.dead_lettered %s run=%s", run.engine, run.uuid)


def enqueue(name: str, payload: dict, run: EngineRun | None = None) -> EngineRun:
    """Create (or reuse) the run and send it to the engine's queue after the transaction."""
    from .tasks import task_for

    spec = registry.get(name)
    run = run or new_run(name, payload)
    task = task_for(spec)
    transaction.on_commit(
        lambda: task.apply_async(
            args=[name, payload],
            kwargs={"run_uuid": str(run.uuid)},
            queue=spec.queue,
            soft_time_limit=spec.timeout_s,
            time_limit=spec.timeout_s + 15,
        )
    )
    return run


def retry_run(run: EngineRun) -> EngineRun:
    """Staff retry of a failed run: reset it and put it back on its queue (caller audits)."""
    if run.status not in _RETRYABLE_STATES:
        raise PermanentError(f"run is {run.status}, only failed runs can be retried")
    run.status = RunStatus.QUEUED
    run.attempts = 0
    run.error = ""
    run.finished_at = None
    run.save(update_fields=["status", "attempts", "error", "finished_at", "updated_at"])
    return enqueue(run.engine, run.input_ref, run)
