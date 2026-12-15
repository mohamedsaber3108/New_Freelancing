"""Read model for the staff Engines screen."""

from __future__ import annotations

import math
from datetime import timedelta

from django.db.models import Count, Max, Q
from django.utils import timezone

from . import registry
from .models import EngineRun, RunStatus

WINDOW = timedelta(hours=24)
# shortcut: p95 is computed in Python over at most this many durations per call (newest first).
# Move to a Postgres percentile_cont aggregate if one engine runs more than this per day.
_MAX_DURATIONS = 20000


def _p95(values: list[int]) -> int | None:
    if not values:
        return None
    values = sorted(values)
    return values[max(math.ceil(0.95 * len(values)) - 1, 0)]


def engine_overview() -> list[dict]:
    """One row per registered engine. Three queries, whatever the number of engines.

    success_rate_24h = succeeded / (succeeded + failed_permanent) among runs finished in the
    last 24 h; skipped duplicates and in-flight retries are left out. None when nothing finished.
    dead_letter_count = runs currently in failed_permanent (all time, until retried).
    """
    since = timezone.now() - WINDOW
    last = dict(EngineRun.objects.values_list("engine").annotate(m=Max("created_at")))
    stats = {
        row["engine"]: row
        for row in EngineRun.objects.values("engine").annotate(
            ok=Count("id", filter=Q(status=RunStatus.SUCCEEDED, finished_at__gte=since)),
            bad=Count("id", filter=Q(status=RunStatus.FAILED_PERMANENT, finished_at__gte=since)),
            dead=Count("id", filter=Q(status=RunStatus.FAILED_PERMANENT)),
        )
    }
    durations: dict[str, list[int]] = {}
    recent = (
        EngineRun.objects.filter(status=RunStatus.SUCCEEDED, finished_at__gte=since)
        .order_by("-finished_at")
        .values_list("engine", "duration_ms")[:_MAX_DURATIONS]
    )
    for engine, ms in recent:
        durations.setdefault(engine, []).append(ms)

    rows = []
    for spec in registry.all_engines():
        s = stats.get(spec.name, {"ok": 0, "bad": 0, "dead": 0})
        finished = s["ok"] + s["bad"]
        rows.append(
            {
                "name": spec.name,
                "queue": spec.queue,
                "timeout_s": spec.timeout_s,
                "max_retries": spec.max_retries,
                "budget": spec.budget,
                "last_run_at": last.get(spec.name),
                "success_rate_24h": round(s["ok"] / finished, 4) if finished else None,
                "p95_duration_ms": _p95(durations.get(spec.name, [])),
                "dead_letter_count": s["dead"],
            }
        )
    return rows
