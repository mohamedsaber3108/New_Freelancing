"""
Runtime for the Dalel engines: submit a refinement job, run it on queue `ai`, read it back.

The caller (a view or a hook) computes the deterministic baseline itself and shows it at once.
`submit()` then creates an AIJob and, only when the engine is live, puts it on the engine runtime
(`apps.engine.runner`, queue `ai`) so the model call never runs in a web worker. The engine run
records cost, tokens and duration; the gateway writes the AICall row and settles the budget.

Nothing here raises to the caller: if the AI side fails, the user keeps the baseline.
"""

from __future__ import annotations

import logging
from decimal import Decimal

from django.db import transaction

from apps.engine import registry, runner

from .. import gateway, prompt_loader, routing
from ..models import AIJob
from . import (  # noqa: F401 - importing the modules defines the engines
    brief,
    contract,
    digest,
    dispute,
    explain,
    moderation,
    proposal,
    recap,
    vetting,
)
from .base import ENGINES, EngineDef

logger = logging.getLogger("usam")

JOB_TIMEOUT_S = 300  # a job still queued after this long is shown as failed
_registered = False


def _jsonable(value):
    import json

    return json.loads(json.dumps(value, default=str))


def public(view):
    """Strip internal keys (leading underscore) before a view leaves the server."""
    if isinstance(view, dict):
        return {k: public(v) for k, v in view.items() if not k.startswith("_")}
    if isinstance(view, list):
        return [public(v) for v in view]
    return view


def descriptor(status: str, job: AIJob | None = None) -> dict:
    return {"status": status, "runId": str(job.uuid) if job else None}


def _actor_ok(actor) -> bool:
    return actor is not None and getattr(actor, "is_authenticated", False)


def submit(engine: str, payload: dict, *, actor, baseline, subject_ref: str = "") -> dict:
    """Queue an AI refinement of `baseline`. Returns {"status", "runId"}; never raises.

    status: off (engine not live, nothing queued) | anonymous | queued | unavailable
    """
    try:
        if not routing.is_live(routing.get_config(engine)):
            return descriptor("off")
        if not _actor_ok(actor) and ENGINES[engine].audience != "internal":
            return descriptor("anonymous")
        actor = actor if _actor_ok(actor) else None
        with transaction.atomic():
            job = AIJob.objects.create(
                engine=engine,
                actor=actor,
                payload=_jsonable(payload),
                baseline=_jsonable(baseline),
                subject_ref=subject_ref[:80],
            )
            runner.enqueue(engine, {"job": str(job.uuid), "run_key": str(job.uuid)})
        return descriptor("queued", job)
    except Exception:  # noqa: BLE001 - the non-AI path must never break
        logger.exception("ai submit failed engine=%s", engine)
        return descriptor("unavailable")


def refine(defn: EngineDef, payload: dict, baseline, actor) -> tuple:
    """Run every unit through the gateway. Returns (view, ai_status, cost, tokens_in, tokens_out).

    The view is the baseline for any unit the model did not improve. Used by the engine run and
    by the eval runner, so both exercise the same path.
    """
    cfg = routing.get_config(defn.name)
    system = prompt_loader.load(defn.name, cfg.prompt_version)
    views, statuses = [], []
    cost, tin, tout = Decimal(0), 0, 0
    for unit_payload, unit_baseline in defn.units(payload, baseline):
        spec = gateway.CallSpec(engine=defn.name, purpose=f"{defn.name}.run", actor=actor)
        result = gateway.structured(
            spec,
            system=system,
            user=defn.user_message(unit_payload, unit_baseline),
            schema=defn.schema,
            baseline=unit_baseline,
            cache_input=[unit_payload, _jsonable(unit_baseline)],
            confident=defn.confident(unit_payload, unit_baseline),
            check=defn.check(unit_payload, unit_baseline),
        )
        view = unit_baseline
        if result.from_ai:
            try:
                view = defn.merge(unit_payload, unit_baseline, result.data)
            except Exception:  # noqa: BLE001 - a merge bug must not lose the baseline
                logger.exception("ai merge failed engine=%s", defn.name)
                result.ai_status = "error"
        views.append(view)
        statuses.append(result.ai_status)
        if result.call is not None:
            cost += result.call.cost_usd
            tin += result.call.tokens_in
            tout += result.call.tokens_out
    refined = next((s for s in statuses if s in ("ok", "cache")), None)
    ai_status = refined or (statuses[0] if statuses else "off")
    return defn.assemble(baseline, views), ai_status, cost, tin, tout


def run_job(job: AIJob) -> dict:
    """Run one stored job and keep the refined view on it."""
    view, ai_status, cost, tin, tout = refine(
        ENGINES[job.engine], job.payload, job.baseline, job.actor
    )
    job.result = _jsonable(view)
    job.ai_status = ai_status
    job.status = "done"
    job.payload = {}  # the user's own input is not kept once the job is finished
    job.save(update_fields=["result", "ai_status", "status", "payload", "updated_at"])
    if job.engine == "meeting.recap":
        recap.apply_job(job)
    return {"cost_usd": cost, "tokens_in": tin, "tokens_out": tout, "ai_status": ai_status}


def run_job_by_uuid(job_uuid: str) -> dict:
    job = AIJob.objects.select_related("actor").filter(uuid=job_uuid).first()
    if job is None or job.status == "done":
        return {}
    return run_job(job)


def read_run(job: AIJob) -> dict:
    """The API shape of a run (the caller has already checked ownership)."""
    from django.utils import timezone

    status, ai_status = job.status, job.ai_status
    if status == "queued" and (timezone.now() - job.created_at).total_seconds() > JOB_TIMEOUT_S:
        status, ai_status = "failed", "error"
    refined = status == "done" and ai_status in ("ok", "cache")
    return {
        "id": str(job.uuid),
        "engine": job.engine,
        "status": status,
        "aiStatus": ai_status,
        "refined": public(job.result) if refined else None,
        "baseline": public(job.baseline),
        "disclosure": refined,  # the UI must show "Drafted with AI" when True
        "updatedAt": job.updated_at.isoformat(),
    }


def _make_fn(name: str):
    def fn(payload: dict) -> dict:
        return run_job_by_uuid(payload["job"])

    fn.__qualname__ = f"ai_engine.{name}"
    return fn


def register_all() -> None:
    """Register every Dalel engine on queue `ai` (called once from AIConfig.ready)."""
    global _registered
    if _registered:
        return
    for name, d in ENGINES.items():
        registry.register(
            name,
            queue="ai",
            timeout_s=120 if d.interactive else 600,
            max_retries=1,
            budget="ai",
            idem_key_fn=lambda p: p["run_key"],
        )(_make_fn(name))
    _registered = True
