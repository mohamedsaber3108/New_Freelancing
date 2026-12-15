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


def _effective_availability(provider) -> str:
    from apps.talent import capacity

    return capacity.effective_availability(provider)


def provider_features(provider, verified: int | None = None) -> dict:
    """Plain-data ranking inputs for a provider (JSON-safe; stored on the search document).

    `verified` is the count of skills with verified evidence. Pass it when the caller already
    has it from prefetched rows; otherwise it is read from the database, one query per skill.
    """
    pskills = list(provider.provider_skills.all())
    if verified is None:
        verified = sum(1 for ps in pskills if ps.is_verified)
    price = provider.starting_price_amount or provider.hourly_rate_amount or 0
    return {
        "skills": [ps.skill.name for ps in pskills],
        "industries": [i.name for i in provider.industries.all()],
        "verified": verified,
        "completed_projects": provider.completed_projects,
        "availability": _effective_availability(provider),
        "price": float(price),
        "success_rate": provider.success_rate,
        "rating": provider.rating,
        "review_count": provider.review_count,
    }


def _weights(config) -> dict:
    if config is None:
        return WEIGHTS
    return config.get("weights", config) if isinstance(config, dict) else config.weights


def match_provider(provider, brief: dict) -> MatchResult:
    """Score a talent.Provider against a structured brief (thin adapter over the pure ranker)."""
    return rank_from_features(provider_features(provider), brief)


def rank_from_features(features: dict, brief: dict, config=None) -> MatchResult:
    """Pure ranker: score a feature dict (see `provider_features`) against a brief.

    `config` is None (built-in WEIGHTS), a weights dict, or an object with `.weights`
    (a search.RankingConfig row). No database access.
    """
    weights = _weights(config)
    provider_skills = features["skills"]
    required = brief.get("skills") or []

    skill_fit, missing = _skill_overlap(required, provider_skills)

    industry_fit = (
        1.0 if (brief.get("industry") and brief["industry"] in features["industries"]) else 0.5
    )

    # Evidence: verified skills + completed projects proxy.
    verified = features["verified"]
    completed = features["completed_projects"]
    evidence_fit = min(1.0, 0.3 + 0.1 * verified + min(0.4, completed / 100))

    availability_fit = {"available": 1.0, "limited": 0.7, "booked": 0.3, "unavailable": 0.1}.get(
        features["availability"], 0.5
    )

    budget_fit, budget_note = _budget_fit(features["price"], brief)

    success, rating = features["success_rate"], features["rating"]
    reliability_fit = min(1.0, (success / 100) if success else (rating / 5 if rating else 0.5))

    recency_fit = min(1.0, 0.5 + (0.5 * min(1.0, completed / 50)))

    parts = {
        "skill": skill_fit,
        "industry": industry_fit,
        "evidence": evidence_fit,
        "availability": availability_fit,
        "budget": budget_fit,
        "reliability": reliability_fit,
        "recency": recency_fit,
    }
    score = round(sum(parts[k] * weights[k] for k in WEIGHTS) * 100, 1)

    # Confidence: how much evidence backs the score (verified skills + review volume).
    review_count = features["review_count"]
    confidence = round(min(100, 40 + verified * 12 + min(30, review_count)), 1)

    risk_level, risk_note = _risk(review_count, skill_fit, availability_fit, missing)

    reasons = _reasons(parts, required, provider_skills, features, brief, budget_note)

    return MatchResult(score, confidence, risk_level, risk_note, reasons, missing)


def _budget_fit(price: float, brief) -> tuple[float, str]:
    bmax = brief.get("budgetMax") or 0
    if not bmax:
        return 0.7, "within"
    if price == 0:
        return 0.6, "within"
    if price <= bmax * 0.8:
        return 1.0, "under"
    if price <= bmax:
        return 0.85, "within"
    return 0.35, "above"


def _risk(review_count, skill_fit, availability_fit, missing) -> tuple[str, str]:
    if skill_fit < 0.4 or availability_fit < 0.4:
        return "high", ("Missing key skills" if skill_fit < 0.4 else "Limited availability")
    if review_count < 3 or missing:
        return "medium", (
            "Limited track record" if review_count < 3 else f"Missing: {', '.join(missing[:2])}"
        )
    return "low", "Strong fit with evidence"


def _reasons(parts, required, provider_skills, features, brief, budget_note) -> list[dict]:
    reasons: list[dict] = []
    matched = [s for s in required if s.lower() in {p.lower() for p in provider_skills}]
    if matched:
        reasons.append({"type": "skill", "label": f"{len(matched)} required skills match"})
    if parts["industry"] >= 1.0:
        reasons.append({"type": "industry", "label": f"Experience in {brief['industry']}"})
    if features["completed_projects"]:
        reasons.append(
            {
                "type": "similar_project",
                "label": f"{features['completed_projects']} completed projects",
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
                "label": f"{features['success_rate'] or int(features['rating']*20)}% success rate",
            }
        )
    return reasons or [{"type": "experience", "label": "Relevant experience"}]


def rank_providers(providers, brief: dict, limit: int = 20, config=None):
    """Return [(provider, MatchResult)] ranked, dropping hard-constraint failures.

    `config` selects the weights (see `rank_from_features`); None keeps the built-in ones.
    """
    scored = []
    for p in providers:
        result = rank_from_features(provider_features(p), brief, config)
        # Hard constraint: exclude only if score is near-zero (no meaningful fit).
        if result.score < 5:
            continue
        scored.append((p, result))
    scored.sort(key=lambda x: x[1].score, reverse=True)
    return scored[:limit]
