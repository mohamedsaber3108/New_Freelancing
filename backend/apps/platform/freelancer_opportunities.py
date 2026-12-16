"""
Opportunities feed over the search index (Spec 10 task 4): open client requests ranked for one
provider, the reverse of the Spec 04 talent matching.

Used only when `FREELANCER_FEED_USE_INDEX` is on and the index holds request documents. With the
flag off (or no documents yet) `freelancer_projections.opportunities` answers exactly as before.

A request must share at least one skill with the provider to be shown (when the provider has
skills). The score is out of 100 and every point has a reason the provider can read:
skills 60, availability 15, budget 15, language 10. A fact that cannot be known (a request that
names no skill, a budget with no number) adds nothing and shows no reason.
"""

from __future__ import annotations

import re

from django.conf import settings

from apps.search import retrieval
from apps.search.models import DocKind, SearchDocument

LIMIT = 50
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_ARABIC = re.compile(r"[\u0600-\u06FF]")


def enabled() -> bool:
    return bool(getattr(settings, "FREELANCER_FEED_USE_INDEX", False)) and (
        SearchDocument.objects.filter(kind=DocKind.REQUEST).exists()
    )


def _budget_max(text: str) -> float | None:
    nums = [float(n.replace(",", "")) for n in _NUMBER.findall(text or "")]
    return max(nums) if nums else None


def _provider_facts(user):
    from apps.talent import capacity
    from apps.talent.models import Provider

    from .models import MatchPreferences

    provider = (
        Provider.objects.filter(owner_user=user)
        .select_related("availability_plan")
        .prefetch_related("provider_skills__skill")
        .order_by("created_at")
        .first()
    )
    prefs = MatchPreferences.objects.filter(user=user).first()
    if provider is None:
        return None, set(), "available", 20, 0, set()
    skills = {ps.skill.name.lower() for ps in provider.provider_skills.all()}
    languages = {str(x).lower() for x in provider.languages or []}
    return (
        provider,
        skills,
        capacity.effective_availability(provider),
        prefs.hours_per_week if prefs else 20,
        prefs.min_budget if prefs else 0,
        languages,
    )


def score(doc_card: dict, facts) -> tuple[int, list[dict], bool]:
    """-> (score, reasons, relevant). `relevant` is False when the skill rule excludes it."""
    _provider, skills, availability, _hours, min_budget, languages = facts
    wanted = {s.lower() for s in doc_card.get("skills", [])}
    reasons: list[dict] = []
    total = 0
    shared = skills & wanted
    if skills and wanted and not shared:
        return 0, [], False
    if shared:
        total += round(60 * len(shared) / len(wanted))
        reasons.append({"type": "skills", "label": "Matches your skills"})
    if availability in ("available", "limited"):
        total += 15
        reasons.append({"type": "availability", "label": "You have room for new work"})
    top = _budget_max(doc_card.get("budgetText", ""))
    if top is not None and (not min_budget or top >= min_budget):
        total += 15
        reasons.append({"type": "budget", "label": "Budget meets your minimum"})
    text = f"{doc_card.get('title', '')} {doc_card.get('summary', '')}"
    if _ARABIC.search(text) and ({"arabic", "ar", "العربية"} & languages):
        total += 10
        reasons.append({"type": "language", "label": "Written in a language you speak"})
    return min(total, 100), reasons, True


def feed(user) -> list[dict]:
    from apps.engagement.models import ClientRequest

    facts = _provider_facts(user)
    provider, _skills, availability, hours, _min, _lang = facts
    own = set(ClientRequest.objects.filter(owner_user=user).values_list("uuid", flat=True))
    result = retrieval.retrieve(retrieval.Query(kind=DocKind.REQUEST, limit=200))
    rows = []
    for doc in result.docs:
        if doc.entity_uuid in own:
            continue
        card = doc.card
        total, reasons, relevant = score(card, facts)
        if not relevant:
            continue
        rows.append((total, doc.created_at, card, reasons))
    rows.sort(key=lambda r: (-r[0], -r[1].timestamp()))
    fits = availability in ("available", "limited")
    return [
        {
            "id": card["id"],
            "title": card["title"],
            "summary": card["summary"],
            "engagementType": "project",
            "matchScore": total,
            "whyMatched": [r["label"] for r in reasons],
            "budget": {
                "min": 0,
                "max": 0,
                "currency": "",
                "model": "fixed",
                "text": card["budgetText"],
            },
            "timeline": card["timeline"],
            "startsAt": "",
            "client": {
                "name": card["clientName"],
                "type": "client",
                "country": "",
                "verified": False,
                "hires": 0,
                "rating": 0,
            },
            "clientRisk": "low",
            "clientRiskReasons": [],
            "similarPastWork": [],
            "availabilityFit": {
                "fits": fits,
                "note": "" if fits else "Your availability is set to unavailable.",
                "hoursPerWeek": hours,
            },
            "status": "new",
            "postedAt": card["postedAt"],
            "skills": card["skills"],
        }
        for total, _at, card, reasons in rows[:LIMIT]
    ]
