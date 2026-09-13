"""
Discovery extraction (deterministic).

Turns raw customer text into a structured brief: intent classification, skill/industry/
technology extraction (via the skill ontology), budget/timeline heuristics, priority, and
a confidence score. AI may later enhance this, but the base signal is deterministic and
auditable (spec 07: "AI enhances the process, not the only source of truth").
"""

from __future__ import annotations

import re

from .models import Intent, Priority

_INTENT_KEYWORDS = [
    (Intent.CONTINUE, ["continue", "existing project", "take over", "finish the"]),
    (Intent.FIX, ["fix", "broken", "bug", "debug", "repair", "not working"]),
    (Intent.DIAGNOSE, ["diagnose", "audit", "review our", "assess", "what's wrong"]),
    (Intent.GET_CONSULTATION, ["consult", "advice", "expert opinion", "quick call", "session"]),
    (Intent.FIND_TEAM, ["team", "squad", "several people", "group of"]),
    (
        Intent.MANAGED_OUTCOME,
        ["managed", "handle everything", "end to end", "turnkey", "just deliver"],
    ),
    (Intent.RETAINER, ["ongoing", "monthly", "retainer", "continuous", "long term", "long-term"]),
    (Intent.BUILD, ["build", "develop", "create", "launch", "mvp", "app", "platform", "website"]),
    (Intent.FIND_SOLUTION, ["solution", "package", "e-commerce", "automation"]),
    (Intent.FIND_SERVICE, ["service", "logo", "design", "landing page", "content"]),
    (Intent.FIND_TALENT, ["hire", "freelancer", "developer", "designer", "engineer", "specialist"]),
]

_PRIORITY_KEYWORDS = [
    (Priority.SPEED, ["urgent", "asap", "fast", "quickly", "this week", "rush"]),
    (Priority.COST, ["cheap", "budget", "affordable", "low cost", "inexpensive"]),
    (Priority.RISK, ["compliant", "regulated", "secure", "safe", "critical"]),
]

_MONEY_RE = re.compile(r"\$?\s?(\d[\d,]{2,})(?:\s?(?:usd|egp|sar|aed))?", re.IGNORECASE)


def classify_intent(text: str) -> Intent:
    low = text.lower()
    for intent, kws in _INTENT_KEYWORDS:
        if any(k in low for k in kws):
            return intent
    return Intent.FIND_TALENT


def detect_priority(text: str) -> Priority:
    low = text.lower()
    for priority, kws in _PRIORITY_KEYWORDS:
        if any(k in low for k in kws):
            return priority
    return Priority.QUALITY


def extract_skills(text: str) -> list[str]:
    """Match text against the canonical skill ontology (names + aliases)."""
    from apps.skills.models import Skill, SkillAlias

    low = text.lower()
    found: list[str] = []
    for skill in Skill.objects.all():
        if skill.name.lower() in low and skill.name not in found:
            found.append(skill.name)
    for alias in SkillAlias.objects.select_related("skill").all():
        if alias.alias.lower() in low and alias.skill.name not in found:
            found.append(alias.skill.name)
    return found[:12]


def extract_industry(text: str) -> str:
    from apps.skills.models import Industry

    low = text.lower()
    for ind in Industry.objects.all():
        if ind.name.lower() in low:
            return ind.name
    return ""


def extract_budget(text: str) -> tuple[float | None, float | None]:
    matches = [float(m.replace(",", "")) for m in _MONEY_RE.findall(text)]
    if not matches:
        return None, None
    matches.sort()
    if len(matches) == 1:
        return matches[0] * 0.8, matches[0] * 1.2
    return matches[0], matches[-1]


def extract_timeline(text: str) -> str:
    low = text.lower()
    m = re.search(r"(\d+)\s*(day|week|month)s?", low)
    if m:
        return f"{m.group(1)} {m.group(2)}s"
    if "asap" in low or "urgent" in low:
        return "ASAP"
    return ""


def build_brief(text: str) -> dict:
    """Produce the frontend `ExtractedBrief` shape from raw text."""
    intent = classify_intent(text)
    skills = extract_skills(text)
    industry = extract_industry(text)
    budget_min, budget_max = extract_budget(text)
    timeline = extract_timeline(text)
    priority = detect_priority(text)

    # Confidence: rewarded for structured signals present.
    signals = sum(
        [
            bool(skills),
            bool(industry),
            bool(timeline),
            budget_min is not None,
            len(text.split()) >= 8,
        ]
    )
    confidence = min(95, 40 + signals * 11)

    clarifications: list[str] = []
    if not skills:
        clarifications.append("Which skills or technologies are involved?")
    if budget_min is None:
        clarifications.append("What is your approximate budget?")
    if not timeline:
        clarifications.append("What is your desired timeline?")

    return {
        "goal": text.strip()[:200],
        "scope": text.strip(),
        "industry": industry,
        "skills": skills,
        "timeline": timeline,
        "budgetMin": float(budget_min) if budget_min is not None else 0,
        "budgetMax": float(budget_max) if budget_max is not None else 0,
        "currency": "USD",
        "constraints": [],
        "dependencies": [],
        "expectedOutcome": "",
        "priority": priority,
        "confidence": confidence,
        "clarifications": clarifications,
        "_intent": intent,  # internal; stripped before frontend response
    }
