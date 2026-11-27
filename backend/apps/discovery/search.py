"""
Discovery search (deterministic hybrid: lexical + filters + graph/match signals).

Produces the frontend `DiscoveryResponse` (items + facets + fallbacks). OpenSearch can be
plugged in later behind this same interface; for M4 the corpus is the transactional DB
(providers/services/solutions/teams/experts), visibility-filtered. No-match resolution
returns actionable fallbacks rather than "0 results".
"""

from __future__ import annotations

import math

from rest_framework.exceptions import ValidationError

from apps.marketplace.models import Expert, Service, ServiceStatus, Solution, Team
from apps.talent.models import ProfileVisibility, Provider

from . import matching
from .textnorm import matches, tokens

MODES = ("talent", "services", "solutions", "teams", "experts")
SORTS = ("match", "rating", "price_asc", "price_desc")
MAX_QUERY_LEN = 100
MAX_PAGE_SIZE = 50
DEFAULT_PAGE_SIZE = 20
TALENT_CAP = 200  # shortcut: talent ranks at most this many matches; response says `capped`.


def _number(raw, name, lo, hi=None):
    if isinstance(raw, bool):
        raise ValidationError({name: "Must be a number."})
    try:
        value = float(raw)
    except (TypeError, ValueError):
        raise ValidationError({name: "Must be a number."}) from None
    if not math.isfinite(value) or value < lo or (hi is not None and value > hi):
        raise ValidationError({name: "Out of range."})
    return value


def parse_filters(raw) -> dict:
    """Validate untrusted search input; raises DRF ValidationError (HTTP 400)."""
    if not isinstance(raw, dict):
        raise ValidationError({"detail": "Expected an object."})
    out = dict(raw)
    mode = raw.get("mode") or "talent"
    if mode not in MODES:
        raise ValidationError({"mode": f"Must be one of: {', '.join(MODES)}."})
    sort = raw.get("sort") or "match"
    if sort not in SORTS:
        raise ValidationError({"sort": f"Must be one of: {', '.join(SORTS)}."})
    query = raw.get("query") or ""
    if not isinstance(query, str):
        raise ValidationError({"query": "Must be text."})
    if len(query) > MAX_QUERY_LEN:
        raise ValidationError({"query": f"At most {MAX_QUERY_LEN} characters."})
    out.pop("_capped", None)  # internal flag; never trust client input
    out.update(mode=mode, sort=sort, query=query)
    if raw.get("minRating") not in (None, ""):
        out["minRating"] = _number(raw["minRating"], "minRating", 0, 5)
    else:
        out.pop("minRating", None)
    if raw.get("maxPrice") not in (None, ""):
        out["maxPrice"] = _number(raw["maxPrice"], "maxPrice", 0)
    else:
        out.pop("maxPrice", None)
    for key in ("skills", "industries"):
        val = raw.get(key)
        if val in (None, ""):
            out.pop(key, None)
        elif (
            not isinstance(val, list)
            or len(val) > 20
            or not all(isinstance(v, str) and len(v) <= MAX_QUERY_LEN for v in val)
        ):
            raise ValidationError({key: "Must be a list of at most 20 short strings."})
    page, page_size = raw.get("page"), raw.get("pageSize")
    page = 1 if page in (None, "") else page
    page_size = DEFAULT_PAGE_SIZE if page_size in (None, "") else page_size
    out["page"] = int(_number(page, "page", 1, 100000))
    out["pageSize"] = int(_number(page_size, "pageSize", 1, MAX_PAGE_SIZE))
    return out


_VISIBLE = [ProfileVisibility.PUBLIC, ProfileVisibility.MARKETPLACE]


def _visible_providers():
    return Provider.objects.filter(is_active=True, visibility__in=_VISIBLE).prefetch_related(
        "provider_skills__skill", "industries"
    )


def _provider_visible(prefix="provider"):
    """Same rule as _visible_providers, for rows that hang off a provider."""
    return {f"{prefix}__is_active": True, f"{prefix}__visibility__in": _VISIBLE}


def _brief_from_filters(f: dict) -> dict:
    return {
        "skills": f.get("skills") or [],
        "industry": (f.get("industries") or [""])[0] if f.get("industries") else "",
        "budgetMax": f.get("maxPrice") or 0,
        "_intent": None,
    }


def _money(amount, currency="USD"):
    return {"amount": float(amount), "currency": currency} if amount is not None else None


def _initials(name: str) -> str:
    parts = [p for p in name.split() if p]
    return "".join(p[0].upper() for p in parts[:2]) or "?"


def search(filters: dict, paginate: bool = True) -> dict:
    """`filters` must come from parse_filters. paginate=False returns every match (internal)."""
    mode = filters.get("mode", "talent")
    query = tokens(filters.get("query"))
    brief = _brief_from_filters(filters)

    if mode == "talent":
        items, total_in_mode = _search_talent(query, filters, brief)
    elif mode == "services":
        items, total_in_mode = _search_services(query, filters)
    elif mode == "solutions":
        items, total_in_mode = _search_solutions(query, filters)
    elif mode == "teams":
        items, total_in_mode = _search_teams(query, filters)
    elif mode == "experts":
        items, total_in_mode = _search_experts(query, filters)
    else:
        items, total_in_mode = [], 0

    if filters.get("minRating") and mode in ("talent", "services", "teams", "experts"):
        items = [i for i in items if i["rating"] >= filters["minRating"]]
    if filters.get("maxPrice"):
        items = [i for i in items if not i["price"] or i["price"]["amount"] <= filters["maxPrice"]]

    # Sorting
    sort = filters.get("sort", "match")
    if sort == "rating":
        items.sort(key=lambda x: x["rating"], reverse=True)
    elif sort == "price_asc":
        items.sort(key=lambda x: (x["price"] or {}).get("amount", 1e12))
    elif sort == "price_desc":
        items.sort(key=lambda x: (x["price"] or {}).get("amount", 0), reverse=True)
    else:  # match (default)
        items.sort(key=lambda x: x["matchScore"], reverse=True)

    total = len(items)
    facet_counts = _facets(items)
    page, page_size = filters.get("page", 1), filters.get("pageSize", DEFAULT_PAGE_SIZE)
    if paginate:
        items = items[(page - 1) * page_size : page * page_size]
    response = {
        "items": items,
        "total": total,
        "page": page if paginate else 1,
        "pageSize": page_size if paginate else total,
        "hasMore": paginate and page * page_size < total,
        "totalInMode": total_in_mode,
        # True when more matches exist than `total` reports (talent cap); else False.
        "capped": bool(filters.get("_capped")),
        "interpretation": _interpretation(filters, brief),
        "relaxedFilters": [],
        "fallbacks": [],
        "facetCounts": facet_counts,
    }
    if not items:
        response["fallbacks"] = _fallbacks(filters)
    return response


def _search_talent(query, filters, brief):
    qs = _visible_providers()
    total_in_mode = qs.count()
    # Text filter first, then rank: a match must not be cut off by the top-N limit.
    candidates = [
        p
        for p in qs
        if matches(query, p.name, p.headline, *(s.skill.name for s in p.provider_skills.all()))
    ]
    # Ask for one extra row so a cut-off is detected instead of silently shrinking total.
    ranked = matching.rank_providers(candidates, brief, limit=TALENT_CAP + 1)
    filters["_capped"] = len(ranked) > TALENT_CAP
    return [_talent_item(p, r) for p, r in ranked[:TALENT_CAP]], total_in_mode


def _talent_item(provider, result):
    price = _money(provider.hourly_rate_amount or provider.starting_price_amount, provider.currency)
    return {
        "id": str(provider.uuid),
        "kind": "talent",
        "title": provider.name,
        "subtitle": provider.headline,
        "providerName": provider.name,
        "initials": _initials(provider.name),
        "rating": provider.rating,
        "reviewCount": provider.review_count,
        "price": price,
        "priceSuffix": "/hr" if provider.hourly_rate_amount else "",
        "matchScore": result.score,
        "matchReasons": result.reasons,
        "facets": _talent_facets(provider),
        "compare": _compare(provider, result),
        "talent": {
            "headline": provider.headline,
            "providerType": provider.provider_type,
            "completedProjects": provider.completed_projects,
            "capacityPct": provider.capacity_pct,
            "hourlyRate": _money(provider.hourly_rate_amount, provider.currency),
        },
    }


def _talent_facets(provider):
    return {
        "skills": [ps.skill.name for ps in provider.provider_skills.all()],
        "industries": [i.name for i in provider.industries.all()],
        "experienceYears": 0,
        "experienceBand": "senior",
        "verification": provider.verification_level,
        "rating": provider.rating,
        "priceUsd": float(provider.hourly_rate_amount or provider.starting_price_amount or 0),
        "availability": provider.availability,
        "location": provider.location,
        "country": provider.location.split(",")[-1].strip() if provider.location else "",
        "timezone": provider.timezone,
        "languages": provider.languages or [],
        "engagementTypes": provider.engagement_types or [],
        "deliveryDays": 0,
        "deliverySpeed": "standard",
        "projectSize": "medium",
        "workMode": "remote",
        "teamSize": 1,
        "aiPreference": "human",
    }


def _compare(provider, result):
    return {
        "skills": f"{provider.provider_skills.count()} skills",
        "evidence": f"{sum(1 for s in provider.provider_skills.all() if s.is_verified)} verified",
        "experience": f"{provider.completed_projects} projects",
        "outcome": f"{provider.success_rate}% success",
        "reviews": f"{provider.rating} ({provider.review_count})",
        "price": (str(provider.hourly_rate_amount) if provider.hourly_rate_amount else "—"),
        "availability": provider.availability,
        "risk": result.risk_level,
        "timeline": "—",
    }


def _search_services(query, filters):
    qs = (
        Service.objects.filter(status=ServiceStatus.PUBLISHED, **_provider_visible())
        .select_related("provider", "category")
        .prefetch_related("packages")
    )
    total = qs.count()
    items = []
    for s in qs:
        if not matches(query, s.title, s.title_ar, s.summary):
            continue
        packages = sorted(s.packages.all(), key=lambda p: p.price_amount)  # prefetched: no query
        pkg = packages[0] if packages else None
        items.append(
            {
                "id": str(s.uuid),
                "kind": "service",
                "title": s.title,
                "subtitle": s.summary,
                "providerName": s.provider.name,
                "initials": _initials(s.provider.name),
                "rating": s.rating,
                "reviewCount": s.review_count,
                "price": _money(pkg.price_amount if pkg else None, s.currency),
                "priceSuffix": "",
                "matchScore": _text_match(query, s.title, s.title_ar, s.summary),
                "matchReasons": (
                    [{"type": "skill", "label": "Matches your search"}] if query else []
                ),
                "facets": {},
                "compare": {},
                "service": {
                    "cover": "",
                    "category": s.category.name if s.category else "",
                    "packages": [
                        {
                            "name": p.name,
                            "price": _money(p.price_amount, p.currency),
                            "deliveryDays": p.delivery_days,
                        }
                        for p in packages
                    ],
                },
            }
        )
    return items, total


def _search_solutions(query, filters):
    qs = Solution.objects.filter(status=ServiceStatus.PUBLISHED).prefetch_related("roles")
    total = qs.count()
    items = []
    for sol in qs:
        if not matches(query, sol.title, sol.problem):
            continue
        items.append(
            {
                "id": str(sol.uuid),
                "kind": "solution",
                "title": sol.title,
                "subtitle": sol.outcome,
                "providerName": "USAM Solution",
                "initials": "SO",
                "rating": 0,
                "reviewCount": 0,
                "price": _money(sol.price_from_amount, sol.currency),
                "priceSuffix": "from",
                "matchScore": _text_match(query, sol.title, sol.problem),
                "matchReasons": [],
                "facets": {},
                "compare": {},
                "solution": {
                    "problem": sol.problem,
                    "outcome": sol.outcome,
                    "capabilities": [],
                    "teamRoles": [r.role for r in sol.roles.all()],
                    "timelineWeeks": sol.duration_weeks,
                    "risk": "medium",
                },
            }
        )
    return items, total


def _search_teams(query, filters):
    qs = Team.objects.filter(is_active=True).prefetch_related("members")
    total = qs.count()
    items = []
    for t in qs:
        if not matches(query, t.name, t.focus):
            continue
        items.append(
            {
                "id": str(t.uuid),
                "kind": "team",
                "title": t.name,
                "subtitle": t.focus,
                "providerName": t.name,
                "initials": _initials(t.name),
                "rating": t.rating,
                "reviewCount": t.review_count,
                "price": _money(t.sprint_amount or t.monthly_amount, t.currency),
                "priceSuffix": "",
                "matchScore": _text_match(query, t.name, t.focus),
                "matchReasons": [],
                "facets": {},
                "compare": {},
                "team": {
                    "members": [{"initials": m.initials, "role": m.role} for m in t.members.all()],
                    "capacityPct": t.available_pct,
                    "pastWork": [],
                },
            }
        )
    return items, total


def _search_experts(query, filters):
    qs = (
        Expert.objects.filter(is_active=True, **_provider_visible())
        .select_related("provider")
        .prefetch_related("consultation_types")
    )
    total = qs.count()
    items = []
    for e in qs:
        if not matches(query, e.name, e.specialty):
            continue
        cts = list(e.consultation_types.all())  # prefetched: no query
        ct = cts[0] if cts else None
        items.append(
            {
                "id": str(e.uuid),
                "kind": "expert",
                "title": e.name,
                "subtitle": e.specialty,
                "providerName": e.name,
                "initials": _initials(e.name),
                "rating": e.rating,
                "reviewCount": e.review_count,
                "price": _money(ct.price_amount if ct else None, "USD"),
                "priceSuffix": "/session",
                "matchScore": _text_match(query, e.name, e.specialty),
                "matchReasons": [],
                "facets": {},
                "compare": {},
                "expert": {
                    "specialty": e.specialty,
                    "consultationRate": _money(ct.price_amount if ct else 0, "USD"),
                    "responseTime": e.response_time,
                },
            }
        )
    return items, total


def _text_match(query, *fields) -> float:
    # Items reaching here already passed matches(); a query means a real text hit.
    return 85.0 if query else 70.0


def _interpretation(filters, brief):
    parts = []
    if filters.get("query"):
        parts.append(f'"{filters["query"]}"')
    if brief["skills"]:
        parts.append(f"skills: {', '.join(brief['skills'][:3])}")
    if filters.get("maxPrice"):
        parts.append(f"under ${filters['maxPrice']}")
    return ("Searching " + ", ".join(parts)) if parts else None


def _facets(items):
    def top(key_path):
        counts: dict[str, int] = {}
        for it in items:
            facets = it.get("facets") or {}
            for v in facets.get(key_path) or []:
                counts[v] = counts.get(v, 0) + 1
        return [
            {"value": k, "count": v} for k, v in sorted(counts.items(), key=lambda x: -x[1])[:10]
        ]

    countries: dict[str, int] = {}
    for it in items:
        c = (it.get("facets") or {}).get("country")
        if c:
            countries[c] = countries.get(c, 0) + 1
    return {
        "skills": top("skills"),
        "industries": top("industries"),
        "languages": top("languages"),
        "countries": [{"value": k, "count": v} for k, v in countries.items()],
    }


def _fallbacks(filters):
    """No-match resolution: actionable alternatives, never a dead end."""
    out = [
        {
            "id": "budget",
            "label": "Increase your budget",
            "body": "Raising the budget unlocks more experienced providers.",
            "kind": "budget",
        },
        {
            "id": "timeline",
            "label": "Extend the timeline",
            "body": "A longer timeline widens available capacity.",
            "kind": "timeline",
        },
        {
            "id": "team",
            "label": "Build a team instead",
            "body": "Split the work across specialists.",
            "kind": "team",
        },
        {
            "id": "managed",
            "label": "Use a managed outcome",
            "body": "Let USAM coordinate delivery to your result.",
            "kind": "managed",
        },
        {
            "id": "sourcing",
            "label": "Request managed sourcing",
            "body": "We invite and verify new providers for your need.",
            "kind": "sourcing",
        },
    ]
    return out
