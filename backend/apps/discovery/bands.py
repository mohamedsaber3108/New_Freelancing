"""Price and duration bands for route options, from real catalog rows only (Spec 11 req 1.2).

No number here is typed in by hand. A band is the 25th to 75th percentile of prices that exist
in the published catalog for that path, together with how many rows it came from. When fewer than
`settings.PRICE_BAND_MIN_SAMPLE` rows exist, `band_for` returns None and the UI shows a message
without a range. Paths with no catalog source (talent, agency, continuation) never get a band.

shortcut: the catalog is not filtered by the brief's skills, so the band describes the whole
published catalog for that path, and `basis` says so. Filter by skill once the search index
(Spec 04) exposes a price facet.
"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal
from math import ceil

from django.conf import settings


def _percentile(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * pct
    lo = int(pos)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def _rows(path: str) -> list[tuple[Decimal, str, int | None]]:
    """(price, currency, weeks or None) for every real catalog row behind a path."""
    from apps.marketplace.models import (
        ConsultationType,
        ServicePackage,
        ServiceStatus,
        Solution,
        Team,
    )

    if path == "consultation":
        qs = ConsultationType.objects.filter(expert__is_active=True, price_amount__gt=0)
        return [(r.price_amount, r.currency, None) for r in qs]
    if path == "service":
        qs = ServicePackage.objects.filter(
            service__status=ServiceStatus.PUBLISHED, price_amount__gt=0
        )
        return [(r.price_amount, r.currency, ceil(r.delivery_days / 7) or 1) for r in qs]
    if path == "managed_outcome":
        out = []
        for s in Solution.objects.filter(status=ServiceStatus.PUBLISHED):
            weeks = s.duration_weeks or None
            for value in (s.price_band_low, s.price_band_high):
                if value and value > 0:
                    out.append((value, s.currency, weeks))
        return out
    if path == "team":
        qs = Team.objects.filter(is_active=True, sprint_amount__gt=0)
        return [(r.sprint_amount, r.currency, None) for r in qs]
    return []


BASIS = {
    "consultation": "Prices of active expert consultations on USAM",
    "service": "Package prices of published services on USAM",
    "managed_outcome": "Price bands of published solutions on USAM",
    "team": "Sprint prices of active teams on USAM",
}


def band_for(path: str) -> dict | None:
    rows = _rows(path)
    if not rows:
        return None
    currency = Counter(c for _, c, _ in rows).most_common(1)[0][0]
    prices = [float(p) for p, c, _ in rows if c == currency]
    if len(prices) < int(settings.PRICE_BAND_MIN_SAMPLE):
        return None
    weeks = [w for _, c, w in rows if c == currency and w]
    band = {
        "low": round(_percentile(prices, 0.25), 2),
        "median": round(_percentile(prices, 0.5), 2),
        "high": round(_percentile(prices, 0.75), 2),
        "currency": currency,
        "sampleSize": len(prices),
        "basis": BASIS[path],
        "weeks": None,
    }
    if len(weeks) >= int(settings.PRICE_BAND_MIN_SAMPLE):
        band["weeks"] = [int(_percentile(weeks, 0.25)), ceil(_percentile(weeks, 0.75))]
    return band
