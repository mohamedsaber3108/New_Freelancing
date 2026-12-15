"""
Pure-ish builders: one source entity in, the field values of its SearchDocument out.

No writes. They read the entity and its prefetched relations (see `PREFETCH`), so building 500
documents costs a handful of queries, not 500 x N. `card` is the exact discovery item the old
live search returned (built by `apps.discovery.cards`), so the response shape cannot drift.
"""

from __future__ import annotations

import hashlib
import json

from apps.discovery import cards, matching
from apps.engagement.models import ClientRequest, RequestStatus
from apps.marketplace.models import Expert, Service, ServiceStatus, Solution, Team
from apps.talent.models import ProfileVisibility, Provider

from .text import alias_map, normalize_text, search_tokens

_VISIBLE = (ProfileVisibility.PUBLIC, ProfileVisibility.MARKETPLACE)

PREFETCH = {
    "provider": (
        "provider_skills__skill__aliases",
        "provider_skills__evidence",
        "industries",
        "availability_plan",
    ),
    "service": ("packages", "provider", "category"),
    "solution": ("roles",),
    "team": ("members",),
    "expert": ("consultation_types", "provider"),
    "request": (),
}
MODELS = {
    "provider": Provider,
    "service": Service,
    "solution": Solution,
    "team": Team,
    "expert": Expert,
    "request": ClientRequest,
}


def _provider_visible(p) -> bool:
    return bool(p and p.is_active and p.visibility in _VISIBLE)


def _lower(values) -> list[str]:
    return sorted({str(v).lower() for v in (values or []) if v})


def _amount(money) -> float | None:
    return money["amount"] if money else None


def _hash(fields: dict) -> str:
    raw = json.dumps(fields, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def _finish(kind, entity, fields: dict) -> dict:
    card = fields["card"]
    price = card.get("price")
    fields.setdefault("price_min", _amount(price))
    fields.setdefault("price_max", _amount(price))
    out = {
        "kind": kind,
        "entity_uuid": entity.uuid,
        "body": "",
        "currency": "",
        "rating": None,
        "reviews_count": 0,
        "verification_level": "",
        "availability": "",
        "languages": [],
        "location": "",
        "available_from": None,
        "capacity_hours": None,
        "industries": [],
        "skills": [],
        "features": {},
        **fields,
    }
    out["content_hash"] = _hash({k: v for k, v in out.items() if k != "entity_uuid"})
    return out


def build_provider(p: Provider) -> dict:
    pskills = list(p.provider_skills.all())
    verified = sum(1 for ps in pskills if any(e.verified for e in ps.evidence.all()))
    features = matching.provider_features(p, verified=verified)
    features["response_time"] = p.response_time
    aliases = [a.alias for ps in pskills for a in ps.skill.aliases.all()]
    return _finish(
        "provider",
        p,
        {
            "is_visible": p.is_publicly_discoverable,
            "title": p.name,
            "body": " ".join(x for x in (p.headline, p.title, p.about) if x),
            "norm_text": normalize_text(
                p.name, p.name_ar, p.headline, p.headline_ar, p.title, *features["skills"], *aliases
            ),
            "skills": _lower(features["skills"]),
            "industries": features["industries"],
            "currency": p.currency,
            "rating": p.rating,
            "reviews_count": p.review_count,
            "verification_level": p.verification_level,
            "availability": features["availability"],
            "languages": _lower(p.languages),
            "location": p.location,
            "capacity_hours": p.capacity_pct,
            "features": features,
            "card": cards.talent_card(p),
        },
    )


def build_service(s: Service) -> dict:
    card = cards.service_card(s)
    prices = [float(pkg.price_amount) for pkg in s.packages.all()]
    return _finish(
        "service",
        s,
        {
            "is_visible": s.status == ServiceStatus.PUBLISHED and _provider_visible(s.provider),
            "title": s.title,
            "body": " ".join(x for x in (s.summary, s.description) if x),
            "norm_text": normalize_text(
                s.title,
                s.title_ar,
                s.summary,
                s.description,
                s.category.name if s.category else "",
                *(s.skills or []),
            ),
            "skills": _lower(s.skills),
            "price_min": min(prices) if prices else None,
            "price_max": max(prices) if prices else None,
            "currency": s.currency,
            "rating": s.rating,
            "reviews_count": s.review_count,
            "verification_level": s.provider.verification_level,
            "languages": _lower(s.provider.languages),
            "location": s.provider.location,
            "card": card,
        },
    )


def build_solution(sol: Solution) -> dict:
    return _finish(
        "solution",
        sol,
        {
            "is_visible": sol.status == ServiceStatus.PUBLISHED,
            "title": sol.title,
            "body": " ".join(x for x in (sol.problem, sol.outcome, sol.recommendation) if x),
            "norm_text": normalize_text(
                sol.title, sol.title_ar, sol.problem, sol.outcome, sol.desired_outcome
            ),
            "currency": sol.currency,
            "card": cards.solution_card(sol),
        },
    )


def build_team(t: Team) -> dict:
    return _finish(
        "team",
        t,
        {
            "is_visible": bool(t.is_active),
            "title": t.name,
            "body": " ".join(x for x in (t.focus, t.about) if x),
            "norm_text": normalize_text(t.name, t.focus, t.about, *(t.skills or [])),
            "skills": _lower(t.skills),
            "industries": list(t.industries or []),
            "currency": t.currency,
            "rating": t.rating,
            "reviews_count": t.review_count,
            "verification_level": t.verification_level,
            "availability": t.availability,
            "capacity_hours": t.hours_per_week,
            "card": cards.team_card(t),
        },
    )


def build_expert(e: Expert) -> dict:
    return _finish(
        "expert",
        e,
        {
            "is_visible": bool(e.is_active and _provider_visible(e.provider)),
            "title": e.name,
            "body": " ".join(x for x in (e.specialty, e.title, e.about) if x),
            "norm_text": normalize_text(
                e.name, e.title, e.specialty, e.about, *(e.focus_areas or [])
            ),
            "skills": _lower(e.focus_areas),
            "currency": "USD",
            "rating": e.rating,
            "reviews_count": e.review_count,
            "verification_level": e.verification_level,
            "languages": _lower(e.languages),
            "location": e.provider.location,
            "card": cards.expert_card(e),
        },
    )


# Requests that providers may answer: the same rule the live opportunities list uses.
OPEN_REQUEST = (RequestStatus.MATCHING, RequestStatus.QUOTED)


def skills_in_text(text: str) -> list[str]:
    """Lower-cased canonical skill names a free text mentions (words, pairs, triples)."""
    tokens = search_tokens(text)
    mapping = alias_map()
    found: list[str] = []
    for n in (1, 2, 3):
        for i in range(len(tokens) - n + 1):
            name = mapping.get(" ".join(tokens[i : i + n]))
            if name and name.lower() not in found:
                found.append(name.lower())
    return found


def build_request(r: ClientRequest) -> dict:
    text = f"{r.title} {r.problem}"
    skills = skills_in_text(text)
    return _finish(
        "request",
        r,
        {
            "is_visible": r.status in OPEN_REQUEST,
            "title": r.title,
            "body": r.problem,
            "norm_text": normalize_text(r.title, r.problem),
            "skills": skills,
            "card": {
                "id": str(r.uuid),
                "title": r.title,
                "summary": r.problem[:200],
                "budgetText": r.budget,
                "timeline": r.timeline,
                "postedAt": r.created_at.isoformat(),
                "clientName": r.owner_name,
                "skills": skills,
            },
        },
    )


BUILDERS = {
    "provider": build_provider,
    "service": build_service,
    "solution": build_solution,
    "team": build_team,
    "expert": build_expert,
    "request": build_request,
}
