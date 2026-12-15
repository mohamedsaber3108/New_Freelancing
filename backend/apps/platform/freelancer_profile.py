"""
Profile strength (Spec 10 task 2): a 0-100 completeness score with the specific next actions.

Each check is a fact read from the provider's own data, never a guess. A check is either done
or not; the weights are fixed here so the score is the same for everyone.
"""

from __future__ import annotations

from django.db.models import Count, Q

# id, weight, route the action opens. Weights add up to 100.
CHECKS = (
    ("photo", 10, "/freelancer/settings"),
    ("headline", 15, "/freelancer/settings"),
    ("skills", 15, "/freelancer/skills"),
    ("skill_evidence", 15, "/freelancer/skills"),
    ("portfolio", 20, "/freelancer/portfolio"),
    ("rates", 10, "/freelancer/settings"),
    ("availability", 5, "/freelancer/availability"),
    ("verification", 10, "/freelancer/settings"),
)
assert sum(w for _, w, _ in CHECKS) == 100


def _facts(user) -> dict[str, bool]:
    from apps.talent.models import Provider, VerificationLevel

    from .models import ProfileSettings

    provider = Provider.objects.filter(owner_user=user).order_by("created_at").first()
    settings_row = ProfileSettings.objects.filter(user=user).first()
    photo = bool(getattr(user, "avatar", None)) or bool(
        settings_row and settings_row.avatar_url.strip()
    )
    if provider is None:
        return {cid: cid == "photo" and photo for cid, _, _ in CHECKS}
    agg = provider.provider_skills.aggregate(
        skills=Count("id", distinct=True),
        with_evidence=Count("id", filter=Q(evidence__isnull=False), distinct=True),
    )
    plan = getattr(provider, "availability_plan", None)
    return {
        "photo": photo,
        "headline": bool(provider.headline.strip()),
        "skills": agg["skills"] >= 3,
        "skill_evidence": agg["with_evidence"] >= 1,
        "portfolio": provider.portfolio.exists(),
        "rates": bool(provider.hourly_rate_amount or provider.starting_price_amount),
        "availability": plan is not None and plan.hours_per_week > 0,
        "verification": provider.verification_level != VerificationLevel.UNVERIFIED,
    }


def strength(user) -> dict:
    """-> {score, items[{id, done, weight, href}], nextActions[id...]} (biggest gain first)."""
    facts = _facts(user)
    items = [
        {"id": cid, "done": facts[cid], "weight": weight, "href": href}
        for cid, weight, href in CHECKS
    ]
    todo = sorted((i for i in items if not i["done"]), key=lambda i: -i["weight"])
    return {
        "score": sum(i["weight"] for i in items if i["done"]),
        "items": items,
        "nextActions": [i["id"] for i in todo],
    }
