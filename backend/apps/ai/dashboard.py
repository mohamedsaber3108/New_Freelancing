"""Read model for the staff AI dashboard: cost, cache, failures, budgets, engine routing, evals."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from . import budget, routing
from .models import AIBudgetUsage, AICall, AIEngineConfig

SCORES = Path(__file__).with_name("evals") / "scores.json"
_FAILED = ("error", "invalid_output")


def _rate(part: int, whole: int):
    return round(part / whole, 4) if whole else None


def _rollup(qs) -> dict:
    return qs.aggregate(
        calls=Count("id"),
        cost=Sum("cost_usd"),
        tin=Sum("tokens_in"),
        tout=Sum("tokens_out"),
        cached=Sum("tokens_cached"),
        hits=Count("id", filter=Q(cache_hit=True)),
        failed=Count("id", filter=Q(outcome__in=_FAILED)),
        refused=Count("id", filter=Q(outcome="budget_exceeded")),
    )


def _row(agg: dict) -> dict:
    calls = agg["calls"] or 0
    return {
        "calls": calls,
        "cost_usd": str(agg["cost"] or 0),
        "tokens_in": agg["tin"] or 0,
        "tokens_out": agg["tout"] or 0,
        "tokens_cached": agg["cached"] or 0,
        "cache_hit_rate": _rate(agg["hits"], calls),
        "failure_rate": _rate(agg["failed"], calls),
        "budget_refusals": agg["refused"],
    }


def eval_scores() -> list[dict]:
    try:
        return json.loads(SCORES.read_text(encoding="utf-8"))["engines"]
    except (OSError, ValueError, KeyError):
        return []


def overview(days: int = 14) -> dict:
    now = timezone.now()
    since = now - timedelta(days=days)
    calls = AICall.objects.filter(created_at__gte=since)

    by_day = [
        {"date": d["day"].isoformat(), **_row(d)}
        for d in calls.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(
            calls=Count("id"),
            cost=Sum("cost_usd"),
            tin=Sum("tokens_in"),
            tout=Sum("tokens_out"),
            cached=Sum("tokens_cached"),
            hits=Count("id", filter=Q(cache_hit=True)),
            failed=Count("id", filter=Q(outcome__in=_FAILED)),
            refused=Count("id", filter=Q(outcome="budget_exceeded")),
        )
        .order_by("day")
    ]

    def grouped(field):
        return [
            {field: g[field], **_row(g)}
            for g in calls.values(field)
            .annotate(
                calls=Count("id"),
                cost=Sum("cost_usd"),
                tin=Sum("tokens_in"),
                tout=Sum("tokens_out"),
                cached=Sum("tokens_cached"),
                hits=Count("id", filter=Q(cache_hit=True)),
                failed=Count("id", filter=Q(outcome__in=_FAILED)),
                refused=Count("id", filter=Q(outcome="budget_exceeded")),
            )
            .order_by(field)
        ]

    lim = budget.limits()
    day, month = now.strftime("%Y-%m-%d"), now.strftime("%Y-%m")
    usage = {(u.scope, u.period): u for u in AIBudgetUsage.objects.filter(period__in=[day, month])}

    def used(scope, period, limit):
        u = usage.get((scope, period))
        return {
            "scope": scope,
            "period": period,
            "limit_usd": str(limit),
            "spent_usd": str(u.spent_usd if u else 0),
            "reserved_usd": str(u.reserved_usd if u else 0),
        }

    configs = {c.engine: c for c in AIEngineConfig.objects.all()}
    engines = []
    for name in routing.ENGINE_NAMES:
        c = configs.get(name) or routing.get_config(name)
        engines.append(
            {
                "engine": name,
                "adapter": c.adapter,
                "model": c.model,
                "enabled": routing.is_live(c),
                "eval_threshold": c.eval_threshold,
            }
        )

    return {
        "days": days,
        "totals": _row(_rollup(calls)),
        "by_day": by_day,
        "by_engine": grouped("engine"),
        "by_model": grouped("model"),
        "budgets": [used("global", month, lim["global_monthly"])]
        + [
            used(f"engine:{n}", day, lim["engine_daily"])
            for n in routing.ENGINE_NAMES
            if (f"engine:{n}", day) in usage
        ],
        "engines": engines,
        "evals": eval_scores(),
    }
