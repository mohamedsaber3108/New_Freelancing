"""
Evidence-weighted skill confidence + recency (blueprint §47, spec 07 §23-25).

confidence = f(claim, evidence, verification, recency, complexity, outcome).
This is deterministic and auditable (the AI layer may later refine it, but the base
signal is engine-computed, not model-guessed).
"""

from __future__ import annotations

from datetime import date

# Evidence type → base strength contribution.
_EVIDENCE_WEIGHT = {
    "outcome": 1.0,
    "client": 0.9,
    "certification": 0.7,
    "assessment": 0.7,
    "project": 0.6,
    "portfolio": 0.4,
    "external": 0.3,
}

_LEVEL_BASE = {"learning": 0.15, "working": 0.35, "strong": 0.55, "expert": 0.7}


def recency_factor(last_used: date | None, today: date | None = None) -> float:
    """Skills decay: 1.0 if used within a year, tapering to ~0.4 after several years."""
    if last_used is None:
        return 0.6
    today = today or date.today()
    months = max(0, (today.year - last_used.year) * 12 + (today.month - last_used.month))
    if months <= 12:
        return 1.0
    if months <= 24:
        return 0.85
    if months <= 48:
        return 0.65
    return 0.45


def compute_confidence(provider_skill) -> float:
    """Return a 0..1 confidence for a ProviderSkill from its claim + evidence + recency."""
    base = _LEVEL_BASE.get(provider_skill.level, 0.35)
    evidence = list(provider_skill.evidence.all())
    if evidence:
        # Strongest evidence dominates; additional evidence adds diminishing returns.
        contributions = sorted(
            (
                _EVIDENCE_WEIGHT.get(e.evidence_type, 0.3)
                * (0.6 + 0.4 * float(e.strength))
                * (1.0 if e.verified else 0.7)
            )
            for e in evidence
        )
        top = contributions[-1]
        extra = sum(c * 0.2 for c in contributions[:-1])
        evidence_score = min(1.0, top + extra)
    else:
        evidence_score = 0.0
    raw = 0.35 * base + 0.65 * evidence_score
    return round(min(1.0, raw * recency_factor(provider_skill.last_used)), 4)


def recompute_provider_skill(provider_skill) -> float:
    provider_skill.confidence = compute_confidence(provider_skill)
    provider_skill.save(update_fields=["confidence", "updated_at"])
    return provider_skill.confidence
