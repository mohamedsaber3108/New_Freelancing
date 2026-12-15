"""Nightly offline metrics per ranking version (Spec 04 req 7.1). Reports only: it never edits
weights (req 7.3)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from django.db.models import Count, Q
from django.utils import timezone

from .models import SearchEvent, SearchEventKind, SearchMetricDaily

TOP = 10


def compute_day(day: date) -> list[SearchMetricDaily]:
    start = timezone.make_aware(datetime.combine(day, time.min))
    events = SearchEvent.objects.filter(
        created_at__gte=start, created_at__lt=start + timedelta(days=1)
    )
    rows = (
        events.values("ranking_version")
        .annotate(
            impressions=Count("id", filter=Q(kind=SearchEventKind.IMPRESSION, position__lt=TOP)),
            clicks=Count("id", filter=Q(kind=SearchEventKind.CLICK, position__lt=TOP)),
            shortlists=Count("id", filter=Q(kind=SearchEventKind.SHORTLIST)),
            hires=Count("id", filter=Q(kind=SearchEventKind.HIRE)),
            queries=Count("query_id", filter=Q(kind=SearchEventKind.IMPRESSION), distinct=True),
        )
        .order_by("ranking_version")
    )
    out = []
    for r in rows:
        queries = r["queries"] or 0
        obj, _ = SearchMetricDaily.objects.update_or_create(
            day=day,
            ranking_version=r["ranking_version"],
            defaults={
                "impressions": r["impressions"],
                "clicks": r["clicks"],
                "shortlists": r["shortlists"],
                "hires": r["hires"],
                "ctr_at_10": round(r["clicks"] / r["impressions"], 4) if r["impressions"] else 0,
                "shortlist_rate": round(r["shortlists"] / queries, 4) if queries else 0,
                "hire_rate": round(r["hires"] / queries, 4) if queries else 0,
            },
        )
        out.append(obj)
    return out


def exploration_report(start: date, end: date) -> dict:
    """Exploration slots against the rest of talent search, from `start` to `end` (inclusive).

    Reports only. The exploration share is changed by the owner in settings, never by this."""
    from .service import MODE_EXPLORE

    lo = timezone.make_aware(datetime.combine(start, time.min))
    hi = timezone.make_aware(datetime.combine(end, time.min)) + timedelta(days=1)
    events = SearchEvent.objects.filter(
        created_at__gte=lo, created_at__lt=hi, mode__startswith="talent"
    )
    out = {}
    for label, mode_q in (("exploration", Q(mode=MODE_EXPLORE)), ("other", ~Q(mode=MODE_EXPLORE))):
        agg = events.filter(mode_q).aggregate(
            impressions=Count("id", filter=Q(kind=SearchEventKind.IMPRESSION)),
            clicks=Count("id", filter=Q(kind=SearchEventKind.CLICK)),
            shortlists=Count("id", filter=Q(kind=SearchEventKind.SHORTLIST)),
            hires=Count("id", filter=Q(kind=SearchEventKind.HIRE)),
        )
        agg["ctr"] = round(agg["clicks"] / agg["impressions"], 4) if agg["impressions"] else None
        out[label] = agg
    return out
