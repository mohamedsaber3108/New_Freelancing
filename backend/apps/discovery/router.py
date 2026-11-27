"""
Solution Router (blueprint §15, spec 07 §10).

Maps a structured brief (intent + scope + budget + timeline) to recommended engagement
paths with fit scores, explanations, tradeoffs, and cost/time bands. Returns the frontend
`RoutingOption[]` shape. Deterministic and explainable.
"""

from __future__ import annotations

from .models import Intent

# Intent → primary + alternative paths (RoutePathId values).
_INTENT_PATHS = {
    Intent.GET_CONSULTATION: ["consultation", "talent"],
    Intent.DIAGNOSE: ["consultation", "service"],
    Intent.FIX: ["talent", "service"],
    Intent.BUILD: ["team", "service", "talent"],
    Intent.FIND_SOLUTION: ["managed_outcome", "team"],
    Intent.FIND_SERVICE: ["service", "talent"],
    Intent.FIND_TALENT: ["talent", "service"],
    Intent.FIND_TEAM: ["team", "agency"],
    Intent.MANAGED_OUTCOME: ["managed_outcome", "team"],
    Intent.RETAINER: ["talent", "service"],
    Intent.CONTINUE: ["continuation", "talent"],
    Intent.UNKNOWN: ["talent", "service", "consultation"],
}

_PATH_META = {
    "consultation": (
        "Book a consultation",
        "Get expert guidance before committing to delivery.",
        (150, 600),
        (1, 1),
        "You need clarity or a diagnosis first.",
    ),
    "service": (
        "Buy a productized service",
        "A fixed-scope deliverable with clear packages.",
        (300, 5000),
        (1, 4),
        "Your need maps to a well-defined deliverable.",
    ),
    "talent": (
        "Hire a specialist",
        "One expert owns the work end to end.",
        (1500, 20000),
        (2, 12),
        "The work fits one skilled professional.",
    ),
    "team": (
        "Assemble a team",
        "Multiple specialists coordinated around your goal.",
        (12000, 80000),
        (4, 20),
        "The work spans several disciplines.",
    ),
    "agency": (
        "Engage an agency",
        "An organization delivers with its own process.",
        (15000, 120000),
        (4, 24),
        "You want a vendor to own delivery.",
    ),
    "managed_outcome": (
        "Managed outcome",
        "USAM coordinates the team, QA and delivery to a result.",
        (20000, 150000),
        (6, 26),
        "You want a result, not to manage people.",
    ),
    "continuation": (
        "Continue existing work",
        "Bring your project in and continue or rescue it.",
        (2000, 40000),
        (2, 16),
        "You already have work to build on.",
    ),
}


def route(brief: dict) -> list[dict]:
    intent = brief.get("_intent") or Intent.FIND_TALENT
    paths = _INTENT_PATHS.get(intent, _INTENT_PATHS[Intent.UNKNOWN])
    budget_max = brief.get("budgetMax") or 0

    options: list[dict] = []
    for i, path in enumerate(paths):
        title, summary, cost, weeks, best_when = _PATH_META[path]
        # Fit: primary path highest, then adjusted by how much the brief actually tells us.
        # A brief with no skills and no budget must not look like a "92% fit" (audit FRL-001).
        fit = 90 - i * 12
        if not brief.get("skills"):
            fit -= 12
        if not budget_max:
            fit -= 6
        elif cost[0] > budget_max:
            fit -= 15  # path likely over budget
        fit = max(35, min(98, fit))
        # The number is a path position adjusted by missing inputs, not a match percentage.
        # Show the level, not "N% fit". The number stays only for sorting.
        known = bool(brief.get("skills")) + bool(budget_max)
        level = ("low", "medium", "high")[max(0, known - (1 if i else 0))]
        options.append(
            {
                "id": path,
                "title": title,
                "summary": summary,
                "fit": fit,
                "estimatedConfidence": level,
                "why": _why_for(path, brief),
                "tradeoffs": _tradeoffs_for(path),
                "estimatedCost": list(cost),
                "estimatedWeeks": list(weeks),
                "bestWhen": best_when,
                "recommended": i == 0,
            }
        )
    return options


def _why_for(path: str, brief: dict) -> list[str]:
    why = []
    skills = brief.get("skills") or []
    if skills:
        why.append(f"Matches required skills: {', '.join(skills[:3])}")
    if brief.get("industry"):
        why.append(f"Relevant to {brief['industry']}")
    if path in ("team", "managed_outcome"):
        why.append("Scope spans multiple disciplines")
    if path == "consultation":
        why.append("Low-commitment way to validate direction")
    if not why:
        why.append("Aligned with your stated goal")
    if not skills or not brief.get("budgetMax"):
        why.append("Low-confidence estimate: add the skills and budget to refine it")
    return why


def _tradeoffs_for(path: str) -> list[str]:
    return {
        "consultation": ["Advice only — execution is a separate step"],
        "service": ["Fixed scope — less flexible for custom needs"],
        "talent": ["Single point of dependency"],
        "team": ["Higher coordination overhead and cost"],
        "agency": ["Less direct control over individuals"],
        "managed_outcome": ["Premium for coordination and QA"],
        "continuation": ["Depends on the quality of existing work"],
    }.get(path, [])
