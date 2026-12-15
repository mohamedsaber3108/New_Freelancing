"""
Solution blueprint generator + match-candidate builder for the engagement journey.

- build_blueprint(brief, path) -> SolutionBlueprint (scope, deliverables, roles, milestones,
  budget band, risks, dependencies, acceptance criteria). Deterministic; scaled by intent/path.
- matches_for(brief, path) -> MatchCandidate[] using the explainable matching engine over the
  visible provider corpus.

Both return the exact frontend shapes (see engagement types in the M4 contract).
"""

from __future__ import annotations

import uuid as uuidlib

from . import matching
from .search import _initials, _visible_providers

# ── blueprint ────────────────────────────────────────────────────────────────
_PATH_TEAM_SIZE = {
    "consultation": 1,
    "service": 1,
    "talent": 1,
    "continuation": 2,
    "team": 4,
    "agency": 5,
    "managed_outcome": 5,
}


def build_blueprint(brief: dict, path: str) -> dict:
    goal = (brief.get("goal") or brief.get("scope") or "your project").strip()
    skills = brief.get("skills") or []
    budget_min = float(brief.get("budgetMin") or 0)
    budget_max = float(brief.get("budgetMax") or 0)
    currency = brief.get("currency") or "USD"
    team_size = _PATH_TEAM_SIZE.get(path, 3)

    # Budget band: derive from brief if present, else from team size heuristic.
    if budget_max <= 0:
        budget_low = team_size * 4000
        budget_high = team_size * 12000
    else:
        budget_low = budget_min or budget_max * 0.7
        budget_high = budget_max

    weeks = {1: 3, 2: 6, 3: 8, 4: 12, 5: 16}.get(team_size, 8)
    roles = _roles(path, skills, team_size)
    milestones = _milestones(weeks, goal)

    return {
        "id": uuidlib.uuid4().hex,
        "title": f"Blueprint: {goal[:80]}",
        "summary": f"A {path.replace('_', ' ')} engagement to deliver {goal[:120]}.",
        "scope": _scope(goal, skills),
        "outOfScope": ["Ongoing maintenance beyond the engagement", "Third-party licensing costs"],
        "deliverables": _deliverables(path, skills),
        "roles": roles,
        "teamSize": team_size,
        "milestones": milestones,
        "weeks": weeks,
        "budget": {
            "low": round(budget_low, 2),
            "high": round(budget_high, 2),
            "currency": currency,
        },
        "risks": _risks(brief, path),
        "dependencies": brief.get("dependencies") or ["Timely access to stakeholders and assets"],
        "acceptanceCriteria": [
            "All milestone deliverables accepted by the client",
            "Agreed quality and performance standards met",
            f"Outcome achieved: {brief.get('expectedOutcome') or goal[:80]}",
        ],
    }


def _scope(goal, skills):
    scope = [f"Deliver {goal[:100]}"]
    if skills:
        scope.append(f"Work across {', '.join(skills[:4])}")
    scope.append("Regular check-ins and progress reviews")
    return scope


def _deliverables(path, skills):
    base = [
        "Kickoff and discovery summary",
        "Iterative deliverables per milestone",
        "Final handover with documentation",
    ]
    if path in ("solution", "managed_outcome", "team"):
        base.insert(1, "Architecture / delivery plan")
    return base


def _roles(path, skills, team_size):
    if team_size == 1:
        return [{"role": "Lead specialist", "allocation": "full-time", "seniority": "senior"}]
    seniorities = ["senior", "mid", "mid", "junior", "senior"]
    default_roles = ["Tech lead", "Engineer", "Designer", "QA", "Delivery manager"]
    roles = []
    for i in range(team_size):
        roles.append(
            {
                "role": default_roles[i % len(default_roles)],
                "allocation": "full-time" if i < 2 else "part-time",
                "seniority": seniorities[i % len(seniorities)],
            }
        )
    return roles


def _milestones(weeks, goal):
    stages = [
        ("Discovery & planning", 0.15, "Requirements, plan and scope signed off"),
        ("Build phase 1", 0.35, "Core deliverables completed and reviewed"),
        ("Build phase 2", 0.30, "Remaining deliverables completed"),
        ("QA & handover", 0.20, "Acceptance testing passed and handover complete"),
    ]
    milestones = []
    for i, (name, payout, acceptance) in enumerate(stages):
        milestones.append(
            {
                "id": uuidlib.uuid4().hex,
                "name": name,
                "weeks": max(1, round(weeks * (payout if payout > 0.2 else 0.2))),
                "deliverables": [f"{name} outputs"],
                "payoutPct": int(payout * 100),
                "acceptance": acceptance,
            }
        )
    return milestones


def _risks(brief, path):
    risks = [
        {
            "risk": "Scope changes during delivery",
            "severity": "medium",
            "mitigation": "Change-control process with milestone gating",
        },
    ]
    if not (brief.get("budgetMax") or 0):
        risks.append(
            {
                "risk": "Budget not yet defined",
                "severity": "medium",
                "mitigation": "Confirm budget band before kickoff",
            }
        )
    if path in ("team", "managed_outcome", "agency"):
        risks.append(
            {
                "risk": "Coordination overhead across roles",
                "severity": "low",
                "mitigation": "Single delivery manager owns coordination",
            }
        )
    if not (brief.get("skills") or []):
        risks.append(
            {
                "risk": "Skill requirements unclear",
                "severity": "medium",
                "mitigation": "Discovery phase to lock technical requirements",
            }
        )
    return risks


# ── match candidates ──────────────────────────────────────────────────────────
def matches_for(brief: dict, path: str, config=None) -> list[dict]:
    """Rank the visible provider corpus for the brief; return MatchCandidate[]."""
    providers = list(_visible_providers())
    ranked = matching.rank_providers(providers, brief, limit=12, config=config)

    candidates: list[dict] = []
    for provider, result in ranked:
        candidates.append(
            {
                "id": str(provider.uuid),
                "discoveryId": str(provider.uuid),
                "name": provider.name,
                "kind": _kind_for(path, provider),
                "headline": provider.headline,
                "initials": _initials(provider.name),
                "score": result.score,
                "why": [r["label"] for r in result.reasons],
                "evidence": _evidence(provider),
                "relevantProjects": _relevant_projects(provider),
                "outcomeHistory": {
                    "onTimePct": provider.success_rate,
                    "acceptanceRate": provider.success_rate,
                    "rehireRate": provider.repeat_hire_rate,
                    "delivered": provider.completed_projects,
                },
                "availability": provider.availability,
                "startWithinDays": _start_within(provider.availability),
                "budgetFit": _budget_fit_label(result),
                "indicativePrice": float(
                    provider.hourly_rate_amount or provider.starting_price_amount or 0
                ),
                "currency": provider.currency,
                "risk": {"level": result.risk_level, "note": result.risk_note},
                "rating": provider.rating,
                "reviewCount": provider.review_count,
            }
        )
    return candidates


def _kind_for(path, provider):
    if path in ("team", "agency"):
        return "team"
    if path == "consultation":
        return "expert"
    return "talent"


def _evidence(provider):
    evidence = []
    verified = sum(1 for ps in provider.provider_skills.all() if ps.is_verified)
    if verified:
        evidence.append({"label": "Verified skills", "detail": f"{verified} verified"})
    if provider.completed_projects:
        evidence.append({"label": "Delivered", "detail": f"{provider.completed_projects} projects"})
    if provider.review_count:
        evidence.append(
            {"label": "Reviews", "detail": f"{provider.rating} across {provider.review_count}"}
        )
    return evidence or [{"label": "Profile", "detail": "New to the platform"}]


def _relevant_projects(provider):
    projects = []
    for o in (provider.outcomes or [])[:3]:
        if isinstance(o, dict):
            projects.append(
                {
                    "title": o.get("title", "Project"),
                    "outcome": o.get("outcome", o.get("summary", "")),
                    "year": o.get("year", ""),
                }
            )
    return projects


def _start_within(availability):
    return {"available": 3, "limited": 14, "booked": 45, "unavailable": 90}.get(availability, 14)


def _budget_fit_label(result):
    for r in result.reasons:
        if r["type"] == "budget":
            if "under" in r["label"]:
                return "under"
            if "within" in r["label"]:
                return "within"
    if result.risk_level == "high":
        return "above"
    return "within"
