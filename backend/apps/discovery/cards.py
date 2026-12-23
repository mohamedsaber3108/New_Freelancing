"""
Discovery item ("card") builders, one per kind. Shared by the live path in `search.py` and the
search indexer (`apps.search.builders`), so both produce the same JSON shape and key order.

Score fields (`matchScore`, `matchReasons`, `compare.risk`) are passed in; the indexer stores
cards with neutral values and the query side fills them in per request.
"""

from __future__ import annotations


def money(amount, currency="USD"):
    return {"amount": float(amount), "currency": currency} if amount is not None else None


def initials(name: str) -> str:
    parts = [p for p in name.split() if p]
    return "".join(p[0].upper() for p in parts[:2]) or "?"


def talent_card(provider, score=0.0, reasons=None, risk=""):
    price = money(provider.hourly_rate_amount or provider.starting_price_amount, provider.currency)
    return {
        "id": str(provider.uuid),
        "kind": "talent",
        "title": provider.name,
        "subtitle": provider.headline,
        "providerName": provider.name,
        "initials": initials(provider.name),
        "rating": provider.rating,
        "reviewCount": provider.review_count,
        "price": price,
        "priceSuffix": "/hr" if provider.hourly_rate_amount else "",
        "matchScore": score,
        "matchReasons": reasons if reasons is not None else [],
        "facets": talent_facets(provider),
        "compare": compare(provider, risk),
        "talent": {
            "headline": provider.headline,
            "providerType": provider.provider_type,
            "completedProjects": provider.completed_projects,
            "capacityPct": provider.capacity_pct,
            "hourlyRate": money(provider.hourly_rate_amount, provider.currency),
        },
    }


def talent_facets(provider):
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


def compare(provider, risk):
    return {
        "skills": f"{provider.provider_skills.count()} skills",
        "evidence": f"{sum(1 for s in provider.provider_skills.all() if s.is_verified)} verified",
        "experience": f"{provider.completed_projects} projects",
        "outcome": f"{provider.success_rate}% success",
        "reviews": f"{provider.rating} ({provider.review_count})",
        "price": (str(provider.hourly_rate_amount) if provider.hourly_rate_amount else "—"),
        "availability": provider.availability,
        "risk": risk,
        "timeline": "—",
    }


def service_card(s, score=0.0, reasons=None):
    packages = sorted(s.packages.all(), key=lambda p: p.price_amount)  # prefetched: no query
    pkg = packages[0] if packages else None
    return {
        "id": str(s.uuid),
        "kind": "service",
        "title": s.title,
        "subtitle": s.summary,
        "providerName": s.provider.name,
        "initials": initials(s.provider.name),
        "rating": s.rating,
        "reviewCount": s.review_count,
        "price": money(pkg.price_amount if pkg else None, s.currency),
        "priceSuffix": "",
        "matchScore": score,
        "matchReasons": reasons if reasons is not None else [],
        "facets": {},
        "compare": {},
        "service": {
            "cover": "",
            "category": s.category.name if s.category else "",
            # Fastest package, for the 24h/48h delivery badge. None when no package exists.
            "fastestDeliveryDays": min((p.delivery_days for p in packages), default=None),
            "packages": [
                {
                    "name": p.name,
                    "price": money(p.price_amount, p.currency),
                    "deliveryDays": p.delivery_days,
                }
                for p in packages
            ],
        },
    }


def solution_card(sol, score=0.0):
    return {
        "id": str(sol.uuid),
        "kind": "solution",
        "title": sol.title,
        "subtitle": sol.outcome,
        "providerName": "USAM Solution",
        "initials": "SO",
        "rating": 0,
        "reviewCount": 0,
        "price": money(sol.price_from_amount, sol.currency),
        "priceSuffix": "from",
        "matchScore": score,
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


def team_card(t, score=0.0):
    return {
        "id": str(t.uuid),
        "kind": "team",
        "title": t.name,
        "subtitle": t.focus,
        "providerName": t.name,
        "initials": initials(t.name),
        "rating": t.rating,
        "reviewCount": t.review_count,
        "price": money(t.sprint_amount or t.monthly_amount, t.currency),
        "priceSuffix": "",
        "matchScore": score,
        "matchReasons": [],
        "facets": {},
        "compare": {},
        "team": {
            "members": [{"initials": m.initials, "role": m.role} for m in t.members.all()],
            "capacityPct": t.available_pct,
            "pastWork": [],
        },
    }


def expert_card(e, score=0.0):
    cts = list(e.consultation_types.all())  # prefetched: no query
    ct = cts[0] if cts else None
    return {
        "id": str(e.uuid),
        "kind": "expert",
        "title": e.name,
        "subtitle": e.specialty,
        "providerName": e.name,
        "initials": initials(e.name),
        "rating": e.rating,
        "reviewCount": e.review_count,
        "price": money(ct.price_amount if ct else None, "USD"),
        "priceSuffix": "/session",
        "matchScore": score,
        "matchReasons": [],
        "facets": {},
        "compare": {},
        "expert": {
            "specialty": e.specialty,
            "consultationRate": money(ct.price_amount if ct else 0, "USD"),
            "responseTime": e.response_time,
        },
    }
