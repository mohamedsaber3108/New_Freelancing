"""Daily digests through the provider batch API, and the poller that reads the answers back.

Off by default (settings.AI_DIGEST_USE_BATCH). It is used only when the digest engine is live on
an adapter that supports batches; in every other case `batch.run_daily_digests` keeps the one-job
per project path. A batch that cannot be submitted (no pricing, budget, provider error) falls
back to that path too, so a digest is never lost. The provider calls live in the gateway
(`batch_send`, `batch_fetch`): nothing here touches an adapter.
"""

from __future__ import annotations

import json
import logging
import time
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.engine.registry import register

from .. import gateway, prompt_loader, routing
from ..gateway import CallSpec
from ..models import AIJob
from ..schema import SchemaError, validate
from .digest import DIGEST

logger = logging.getLogger("usam")

ENGINE = "progress.digest"
POLL_ENGINE = "progress.digest_poll"
BATCH_MAX_AGE = timedelta(hours=26)  # the provider promises an answer within 24 h


def _json(value):
    return json.loads(json.dumps(value, default=str))


def submit_batch(items: list[tuple]) -> int | None:
    """items: (project, payload, baseline, subject_ref). Returns the number of jobs sent in one
    batch, or None when the caller must use the per-project path instead."""
    if not items or not getattr(settings, "AI_DIGEST_USE_BATCH", False):
        return None
    if not gateway.batch_supported(ENGINE):
        return None
    system = prompt_loader.load(ENGINE, routing.get_config(ENGINE).prompt_version)
    jobs = [
        AIJob.objects.create(
            engine=ENGINE,
            actor=project.client_user,
            status="batched",
            payload=_json(payload),
            baseline=_json(baseline),
            subject_ref=ref[:80],
        )
        for project, payload, baseline, ref in items
    ]
    batch_id = gateway.batch_send(
        CallSpec(engine=ENGINE, purpose=f"{ENGINE}.batch"),
        system=system,
        users={str(j.uuid): DIGEST.user_message(j.payload, j.baseline) for j in jobs},
        schema=DIGEST.schema,
        baselines={str(j.uuid): j.baseline for j in jobs},
    )
    if batch_id is None:
        AIJob.objects.filter(pk__in=[j.pk for j in jobs]).delete()
        return None
    AIJob.objects.filter(pk__in=[j.pk for j in jobs]).update(batch_id=batch_id)
    return len(jobs)


def _finish(job: AIJob, ai_status: str, result: dict, **call_kw) -> None:
    spec = CallSpec(engine=ENGINE, purpose=f"{ENGINE}.batch", actor=job.actor)
    gateway.log_batch_item(spec, "ok" if ai_status == "ok" else ai_status, **call_kw)
    job.result = _json(result)
    job.ai_status = ai_status
    job.status = "done"
    job.payload = {}  # the project's own events are not kept once the job is finished
    job.save(update_fields=["result", "ai_status", "status", "payload", "updated_at"])


def _read_one(job: AIJob, resp, latency_ms: int) -> None:
    usage = {
        "model": resp.model,
        "tokens_in": resp.tokens_in,
        "tokens_out": resp.tokens_out,
        "tokens_cached": resp.tokens_cached,
        "cost_usd": gateway.batch_usage_cost(resp),
        "latency_ms": latency_ms,
    }
    try:
        answer = validate(DIGEST.schema, resp.data)
        DIGEST.check(job.payload, job.baseline)(answer)
        view = DIGEST.merge(job.payload, job.baseline, answer)
    except (SchemaError, ValueError) as exc:
        logger.warning("digest batch invalid output job=%s: %s", job.uuid, exc)
        _finish(job, "invalid_output", job.baseline, **usage)
        return
    _finish(job, "ok", view, **usage)


def poll_batches(now=None) -> dict:
    """Read every open digest batch once. Jobs of a still-running batch are left alone; a batch
    older than BATCH_MAX_AGE, or a failed item, ends with the baseline."""
    now = now or timezone.now()
    open_jobs = AIJob.objects.filter(engine=ENGINE, status="batched").exclude(batch_id="")
    batch_ids = list(open_jobs.values_list("batch_id", flat=True).distinct())
    done = 0
    for batch_id in batch_ids:
        jobs = list(open_jobs.filter(batch_id=batch_id).select_related("actor"))
        t0 = time.monotonic()
        answers = gateway.batch_fetch(ENGINE, batch_id)
        latency_ms = int((time.monotonic() - t0) * 1000)
        for job in jobs:
            if answers is None:
                if now - job.created_at > BATCH_MAX_AGE:
                    _finish(job, "error", job.baseline)
                    done += 1
                continue
            resp = answers.get(str(job.uuid))
            if resp is None:
                _finish(job, "error", job.baseline)
            else:
                _read_one(job, resp, latency_ms)
            done += 1
    return {"batches": len(batch_ids), "done": done}


@register(
    POLL_ENGINE,
    queue="bulk",
    timeout_s=300,
    max_retries=1,
    budget="none",
    idem_key_fn=lambda p: p["run_key"],
)
def _digest_poll_engine(payload: dict) -> dict:
    return poll_batches()
