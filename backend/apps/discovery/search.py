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

from . import cards, matching
from .textnorm import matches, tokens

MODES = ("talent", "services", "solutions", "teams", "experts")
SORTS = ("match", "rating", "price_asc", "price_desc")
MAX_QUERY_LEN = 100
MAX_PAGE_SIZE = 50
DEFAULT_PAGE_SIZE = 20
_money = cards.money  # kept: blueprint.py and older callers import these names
_initials = cards.initials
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
    for key in ("verification", "availability", "languages"):  # hard filters (index path only)
        val = raw.get(key)
        if val in (None, ""):
            out.pop(key, None)
        elif (
            not isinstance(val, list)
            or len(val) > 10
            or not all(isinstance(v, str) and len(v) <= 40 for v in val)
        ):
            raise ValidationError({key: "Must be a list of at most 10 short strings."})
    # Quick Services (Spec 11 req 2.2): only services with a package delivered within N days.
    if raw.get("maxDeliveryDays") not in (None, ""):
        out["maxDeliveryDays"] = int(_number(raw["maxDeliveryDays"], "maxDeliveryDays", 1, 90))
    else:
        out.pop("maxDeliveryDays", None)
    location = raw.get("location")
    if location in (None, ""):
        out.pop("location", None)
    elif not isinstance(location, str) or len(location) > 80:
        raise ValidationError({"location": "Must be text of at most 80 characters."})
    if "semantic" in raw and not isinstance(raw["semantic"], bool):
        raise ValidationError({"semantic": "Must be true or false."})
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


def _indexed(mode, query, filters, brief, subject):
    """(items, total_in_mode, meta) from the search index, or None to use the live path."""
    from apps.search import service  # lazy: apps.search imports discovery

    if not (service.enabled() and service.has_documents(mode)):
        return None
    items, total_in_mode, capped, meta = service.indexed_items(
        mode, filters, query, brief, TALENT_CAP, service_score, subject
    )
    filters["_capped"] = capped
    return items, total_in_mode, meta


def _ordered(value):
    """Same key order on every path. PostgreSQL `jsonb` returns object keys by length, then
    bytes, while the live cards keep the order the builder wrote them in. A client does not care,
    but two answers to one question should be byte for byte the same."""
    if isinstance(value, dict):
        return {k: _ordered(value[k]) for k in sorted(value)}
    if isinstance(value, list):
        return [_ordered(v) for v in value]
    return value


def search(
    filters: dict, paginate: bool = True, subject: str | None = None, trace: dict | None = None
) -> dict:
    """`filters` must come from parse_filters. paginate=False returns every match (internal).

    `subject` is a stable caller id used only to pick a ranking version for A/B tests.
    `trace`, when given, receives `query_id` and `ranking_version` (the view sends them as
    headers, so the response body keeps its shape).
    """
    mode = filters.get("mode", "talent")
    query = tokens(filters.get("query"))
    brief = _brief_from_filters(filters)

    indexed = _indexed(mode, query, filters, brief, subject)
    meta = {}
    if indexed:
        items, total_in_mode, meta = indexed
    elif mode == "talent":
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

    items = [_ordered(i) for i in items]
    if filters.get("minRating") and mode in ("talent", "services", "teams", "experts"):
        items = [i for i in items if i["rating"] >= filters["minRating"]]
    if filters.get("maxPrice"):
        items = [i for i in items if not i["price"] or i["price"]["amount"] <= filters["maxPrice"]]
    if filters.get("maxDeliveryDays") and mode == "services":
        limit = filters["maxDeliveryDays"]
        items = [
            i
            for i in items
            if (i.get("service") or {}).get("fastestDeliveryDays")
            and i["service"]["fastestDeliveryDays"] <= limit
        ]

    # Sorting
    sort = filters.get("sort", "match")
    if sort == "rating":
        items.sort(key=lambda x: (-x["rating"], x["id"]))
    elif sort == "price_asc":
        items.sort(key=lambda x: ((x["price"] or {}).get("amount", 1e12), x["id"]))
    elif sort == "price_desc":
        items.sort(key=lambda x: (-(x["price"] or {}).get("amount", 0), x["id"]))
    else:  # match (default): ties are broken by id, so both paths agree
        items.sort(key=lambda x: (-x["matchScore"], x["id"]))
        if mode == "talent":
            from apps.search import postprocess  # lazy: apps.search imports discovery

            items = postprocess.apply(
                items
            )  # Spec 10: Pro boost + exploration, both off by default

    total = len(items)
    if meta:  # indexed path: counted in SQL over the index, cached per filter hash (Spec 04 5.3)
        from apps.search import service

        facet_counts = service.facet_counts(mode, filters, items, meta["rankingVersion"])
    else:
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
    if meta.get("semantic"):  # only when the caller asked for semantic mode: shape is unchanged
        response["mode_fallback"] = meta["mode_fallback"]
    if not items:
        response["fallbacks"] = _fallbacks(filters)
    if meta:
        from apps.search import service

        query_id = service.log_impressions(
            mode,
            filters,
            items,
            meta["rankingVersion"],
            offset=(page - 1) * page_size if paginate else 0,
        )
        if trace is not None:
            trace.update(query_id=query_id, ranking_version=meta["rankingVersion"])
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
    return cards.talent_card(provider, result.score, result.reasons, result.risk_level)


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
        items.append(cards.service_card(s, *service_score(query)))
    return items, total


def service_score(query):
    """(matchScore, matchReasons) for a service that passed the text match."""
    return _text_match(query), (
        [{"type": "skill", "label": "Matches your search"}] if query else []
    )


def _search_solutions(query, filters):
    qs = Solution.objects.filter(status=ServiceStatus.PUBLISHED).prefetch_related("roles")
    total = qs.count()
    items = []
    for sol in qs:
        if not matches(query, sol.title, sol.problem):
            continue
        items.append(cards.solution_card(sol, _text_match(query)))
    return items, total


def _search_teams(query, filters):
    qs = Team.objects.filter(is_active=True).prefetch_related("members")
    total = qs.count()
    items = []
    for t in qs:
        if not matches(query, t.name, t.focus):
            continue
        items.append(cards.team_card(t, _text_match(query)))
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
        items.append(cards.expert_card(e, _text_match(query)))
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
        # Highest count first, then A to Z: the same order the SQL facets in apps.search give.
        return [
            {"value": k, "count": v}
            for k, v in sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:10]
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
        "countries": [
            {"value": k, "count": v}
            for k, v in sorted(countries.items(), key=lambda x: (-x[1], x[0]))
        ],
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
