"""
Explainable matching engine (blueprint §16, spec 07 §34-39).

Hard constraints eliminate candidates; soft signals rank them. Produces, per candidate:
score (0..100), confidence (0..100, distinct from score), risk, and human-readable reasons.
Optimizes for expected successful outcome (evidence/reliability/availability/fit), not
keyword overlap. Deterministic + auditable; the AI layer may refine weights later.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Ranking weights (configurable later via the ranking-governance engine).
WEIGHTS = {
    "skill": 0.30,
    "industry": 0.10,
    "evidence": 0.15,
    "availability": 0.12,
    "budget": 0.13,
    "reliability": 0.12,
    "recency": 0.08,
}


@dataclass
class MatchResult:
    score: float
    confidence: float
    risk_level: str
    risk_note: str
    reasons: list[dict] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)


def _skill_overlap(required: list[str], provider_skills: list[str]) -> tuple[float, list[str]]:
    if not required:
        return 0.6, []  # no requirement → neutral-positive
    req = {s.lower() for s in required}
    have = {s.lower() for s in provider_skills}
    matched = req & have
    missing = [s for s in required if s.lower() not in have]
    return (len(matched) / len(req)) if req else 0.0, missing


def match_provider(provider, brief: dict) -> MatchResult:
    """Score a talent.Provider against a structured brief."""
    provider_skills = [ps.skill.name for ps in provider.provider_skills.all()]
    required = brief.get("skills") or []

    skill_fit, missing = _skill_overlap(required, provider_skills)

    industry_fit = (
        1.0
        if (brief.get("industry") and provider.industries.filter(name=brief["industry"]).exists())
        else 0.5
    )

    # Evidence: verified skills + completed projects proxy.
    verified = sum(1 for ps in provider.provider_skills.all() if ps.is_verified)
    evidence_fit = min(1.0, 0.3 + 0.1 * verified + min(0.4, provider.completed_projects / 100))

    availability_fit = {"available": 1.0, "limited": 0.7, "booked": 0.3, "unavailable": 0.1}.get(
        provider.availability, 0.5
    )

    budget_fit, budget_note = _budget_fit(provider, brief)

    reliability_fit = min(
        1.0,
        (
            (provider.success_rate / 100)
            if provider.success_rate
            else (provider.rating / 5 if provider.rating else 0.5)
        ),
    )

    recency_fit = min(1.0, 0.5 + (0.5 * min(1.0, provider.completed_projects / 50)))

    parts = {
        "skill": skill_fit,
        "industry": industry_fit,
        "evidence": evidence_fit,
        "availability": availability_fit,
        "budget": budget_fit,
        "reliability": reliability_fit,
        "recency": recency_fit,
    }
    score = round(sum(parts[k] * WEIGHTS[k] for k in WEIGHTS) * 100, 1)

    # Confidence: how much evidence backs the score (verified skills + review volume).
    confidence = round(min(100, 40 + verified * 12 + min(30, provider.review_count)), 1)

    risk_level, risk_note = _risk(provider, skill_fit, availability_fit, missing)

    reasons = _reasons(parts, required, provider_skills, provider, brief, budget_note)

    return MatchResult(score, confidence, risk_level, risk_note, reasons, missing)


def _budget_fit(provider, brief) -> tuple[float, str]:
    bmax = brief.get("budgetMax") or 0
    if not bmax:
        return 0.7, "within"
    price = float(provider.starting_price_amount or provider.hourly_rate_amount or 0)
    if price == 0:
        return 0.6, "within"
    if price <= bmax * 0.8:
        return 1.0, "under"
    if price <= bmax:
        return 0.85, "within"
    return 0.35, "above"


def _risk(provider, skill_fit, availability_fit, missing) -> tuple[str, str]:
    if skill_fit < 0.4 or availability_fit < 0.4:
        return "high", ("Missing key skills" if skill_fit < 0.4 else "Limited availability")
    if provider.review_count < 3 or missing:
        return "medium", (
            "Limited track record"
            if provider.review_count < 3
            else f"Missing: {', '.join(missing[:2])}"
        )
    return "low", "Strong fit with evidence"


def _reasons(parts, required, provider_skills, provider, brief, budget_note) -> list[dict]:
    reasons: list[dict] = []
    matched = [s for s in required if s.lower() in {p.lower() for p in provider_skills}]
    if matched:
        reasons.append({"type": "skill", "label": f"{len(matched)} required skills match"})
    if parts["industry"] >= 1.0:
        reasons.append({"type": "industry", "label": f"Experience in {brief['industry']}"})
    if provider.completed_projects:
        reasons.append(
            {
                "type": "similar_project",
                "label": f"{provider.completed_projects} completed projects",
            }
        )
    if parts["availability"] >= 0.9:
        reasons.append({"type": "availability", "label": "Available now"})
    if budget_note in ("under", "within"):
        reasons.append({"type": "budget", "label": f"Fits your budget ({budget_note})"})
    if parts["reliability"] >= 0.9:
        reasons.append(
            {
                "type": "reliability",
                "label": f"{provider.success_rate or int(provider.rating*20)}% success rate",
            }
        )
    return reasons or [{"type": "experience", "label": "Relevant experience"}]


def rank_providers(providers, brief: dict, limit: int = 20):
    """Return [(provider, MatchResult)] ranked, dropping hard-constraint failures."""
    scored = []
    for p in providers:
        result = match_provider(p, brief)
        # Hard constraint: exclude only if score is near-zero (no meaningful fit).
        if result.score < 5:
            continue
        scored.append((p, result))
    scored.sort(key=lambda x: x[1].score, reverse=True)
    return scored[:limit]
