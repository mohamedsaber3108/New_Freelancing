"""Daily progress digests (batch). Runs only when `progress.digest` is live."""

from __future__ import annotations

from datetime import timedelta

from django.utils import timezone

from apps.engine.registry import register

from .. import routing
from ..models import AIJob
from . import digest_batch, runtime
from .digest import DIGEST, collect_events, period_for

ENGINE = "progress.digest_daily"


@register(
    ENGINE,
    queue="bulk",
    timeout_s=900,
    max_retries=1,
    budget="ai",
    idem_key_fn=lambda p: p["run_key"],
)
def _digest_daily_engine(payload: dict) -> dict:
    return run_daily_digests()


MAX_PROJECTS = 500  # one run; the next day's run picks up the rest (newest activity first)


def run_daily_digests(now=None) -> dict:
    from apps.engagement.models import Project

    if not routing.is_live(routing.get_config("progress.digest")):
        return {"skipped": "off", "queued": 0}
    now = now or timezone.now()
    queued = 0
    pending = []
    projects = Project.objects.exclude(state="accepted").filter(client_user__isnull=False)
    for project in projects.order_by("-updated_at")[:MAX_PROJECTS]:
        ref = f"{project.uuid}:{now.date().isoformat()}"
        if AIJob.objects.filter(engine="progress.digest", subject_ref=ref).exists():
            continue  # already done today
        events = collect_events(project, now - timedelta(days=1), now)
        if not events:
            continue
        payload = {
            "project": {"id": str(project.uuid), "name": project.name},
            "period": period_for(now),
            "events": events,
        }
        pending.append((project, payload, DIGEST.baseline(payload, None), ref))
    # Provider batch API when it is switched on and usable (AI_DIGEST_USE_BATCH); the poller
    # engine reads the answers. Anything else, or a failed submit, takes the per-project path.
    sent = digest_batch.submit_batch(pending)
    if sent is not None:
        return {"queued": sent, "batched": True}
    for project, payload, baseline, ref in pending:
        status = runtime.submit(
            "progress.digest",
            payload,
            actor=project.client_user,
            baseline=baseline,
            subject_ref=ref,
        )
        queued += status["status"] == "queued"
    return {"queued": queued}
