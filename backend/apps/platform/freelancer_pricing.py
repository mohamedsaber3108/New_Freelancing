"""
Pricing intelligence (Spec 10 task 8): what proposals were accepted for, per skill cluster and
scope size, as p25 / median / p75 with the number of proposals behind each figure.

* Source: proposals the client accepted (status accepted, a price and a currency).
* Cluster: the cluster key of the first skill the request text names (alphabetical by key). A
  request that names no known skill is left out. Nothing is guessed.
* Scope size: small under 60 words in the request, medium under 200, large above. This is a
  rule of thumb for lack of a scope field on a request; it is shown as such.
* Currencies are never mixed: one row per currency.
* A figure is shown only when at least `PRICE_STATS_MIN_SAMPLE` (default 10) proposals back it.
  Below that the endpoint returns the sample size and no prices.

Written nightly by engine `pricing.stats`; reading never recomputes.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db.models.functions import Lower

from apps.engine.registry import register

SCOPES = ("small", "medium", "large")
_CENT = Decimal("0.01")


def scope_size(text: str) -> str:
    words = len((text or "").split())
    return "small" if words < 60 else "medium" if words < 200 else "large"


def cluster_for(title: str, problem: str) -> str | None:
    from apps.search.builders import skills_in_text
    from apps.skills.models import Skill

    names = skills_in_text(f"{title} {problem}")
    if not names:
        return None
    skills = Skill.objects.annotate(lname=Lower("name")).filter(lname__in=names)
    keys = sorted(
        (s.cluster.key if s.cluster_id else s.key) for s in skills.select_related("cluster")
    )
    return keys[0] if keys else None


def percentile(sorted_values: list[Decimal], pct: float) -> Decimal:
    """Linear interpolation between closest ranks. `sorted_values` must not be empty."""
    if len(sorted_values) == 1:
        return sorted_values[0].quantize(_CENT)
    pos = (len(sorted_values) - 1) * pct
    lo = int(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    value = sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * Decimal(str(pos - lo))
    return value.quantize(_CENT, rounding=ROUND_HALF_UP)


def compute() -> dict:
    from apps.engagement.models import Proposal, ProposalStatus

    from .models import PriceStat

    groups: dict[tuple, list[Decimal]] = defaultdict(list)
    rows = (
        Proposal.objects.filter(status=ProposalStatus.ACCEPTED, price__gt=0, sent_at__isnull=False)
        .exclude(currency="")
        .select_related("request")
    )
    for p in rows.iterator(chunk_size=500):
        cluster = cluster_for(p.request.title, p.request.problem)
        if cluster is None:
            continue
        key = (cluster, scope_size(p.request.problem), p.currency)
        groups[key].append(p.price)
    keep = []
    for (cluster, scope, currency), prices in groups.items():
        prices.sort()
        PriceStat.objects.update_or_create(
            skill_cluster=cluster,
            scope_size=scope,
            currency=currency,
            defaults={
                "p25": percentile(prices, 0.25),
                "p50": percentile(prices, 0.50),
                "p75": percentile(prices, 0.75),
                "n": len(prices),
            },
        )
        keep.append((cluster, scope, currency))
    kept = set(keep)
    stale = [
        s.pk
        for s in PriceStat.objects.all()
        if (s.skill_cluster, s.scope_size, s.currency) not in kept
    ]
    PriceStat.objects.filter(pk__in=stale).delete()
    return {"groups": len(keep), "removed": len(stale)}


@register(
    "pricing.stats",
    queue="bulk",
    timeout_s=900,
    max_retries=1,
    budget="none",
    idem_key_fn=lambda p: p["run_key"],
)
def stats_engine(payload: dict) -> dict:
    return compute()


def min_sample() -> int:
    return max(1, int(getattr(settings, "PRICE_STATS_MIN_SAMPLE", 10)))


def lookup(cluster: str | None, scope: str | None, currency: str | None = None) -> dict:
    """The stat for one cluster and scope. Prices only show at or above the minimum sample."""
    from .models import PriceStat

    base = {"minSample": min_sample(), "skillCluster": cluster, "scopeSize": scope}
    if not cluster or scope not in SCOPES:
        return {**base, "available": False, "sample": 0, "reason": "unclassified"}
    qs = PriceStat.objects.filter(skill_cluster=cluster, scope_size=scope)
    if currency:
        qs = qs.filter(currency=currency.upper())
    stat = qs.order_by("-n").first()  # the currency with the most proposals
    if stat is None:
        return {**base, "available": False, "sample": 0, "reason": "no_data"}
    if stat.n < min_sample():
        return {
            **base,
            "available": False,
            "sample": stat.n,
            "currency": stat.currency,
            "reason": "small_sample",
        }
    return {
        **base,
        "available": True,
        "sample": stat.n,
        "currency": stat.currency,
        "p25": str(stat.p25),
        "p50": str(stat.p50),
        "p75": str(stat.p75),
        "computedAt": stat.computed_at.isoformat(),
    }
