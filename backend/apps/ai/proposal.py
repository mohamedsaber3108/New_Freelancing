"""
Freelancer proposal assistant (Daleel freelancer agent, step 1 of proposal → delivery).

Given a client's project text and the signed-in freelancer's own provider profile, it:
  1. analyses the client's requirements (re-using the discovery extractor, AR + EN),
  2. compares them with the freelancer's skills and verified evidence,
  3. proposes an approach, milestones and a price range grounded in the freelancer's own rates,
  4. lists questions to ask the client before committing,
  5. drafts a personalised proposal letter.

Principles (same as the rest of apps.ai): the structured analysis is deterministic and is the
source of truth; the LLM provider may only improve the wording of the letter. Nothing is sent
to the client — the freelancer reviews, edits and sends it themselves.
"""

from __future__ import annotations

from decimal import Decimal

from apps.discovery import extraction

from .providers import refine

_MILESTONE_TEMPLATES = {
    "build": [
        "Discovery & plan",
        "First working version",
        "Review & revisions",
        "Launch & handover",
    ],
    "fix": ["Diagnosis & estimate", "Fix & tests", "Verification & handover"],
    "service": ["Brief confirmation & concepts", "Revisions", "Final files & handover"],
    "consultation": ["Pre-session questions", "Session", "Written recommendations"],
    "default": ["Requirements confirmation", "Main delivery", "Revisions & handover"],
}


def _milestone_key(intent: str) -> str:
    intent = (intent or "").lower()
    if "build" in intent or "solution" in intent or "team" in intent or "managed" in intent:
        return "build"
    if "fix" in intent or "diagnose" in intent or "continue" in intent:
        return "fix"
    if "service" in intent:
        return "service"
    if "consult" in intent:
        return "consultation"
    return "default"


def _freelancer_profile(user):
    """Return (provider, skill_names, verified_skill_names) for the user's own active profile."""
    from apps.talent.models import Provider

    provider = (
        Provider.objects.filter(owner_user=user, is_active=True)
        .prefetch_related("provider_skills__skill")
        .first()
    )
    if provider is None:
        return None, [], []
    skills, verified = [], []
    for ps in provider.provider_skills.all():
        skills.append(ps.skill.name)
        if ps.is_verified:
            verified.append(ps.skill.name)
    return provider, skills, verified


# Assumptions behind the price range. Returned as data so the freelancer can see and edit them.
ASSUMED_HOURS_PER_MILESTONE = {"min": 10, "max": 20}
ASSUMED_START_PRICE_FACTOR = 1.5


def _price_range(provider, brief: dict, n_milestones: int) -> dict:
    """Ground price in the freelancer's own rates, then the client's stated budget."""
    currency = (provider.currency if provider else None) or brief.get("currency") or ""
    basis = "none"
    low = high = None
    if provider and provider.starting_price_amount:
        start = Decimal(provider.starting_price_amount)
        # shortcut: the x1.5 upper bound over the starting price is an assumed factor, not data.
        # Upgrade: use the freelancer's own past project prices.
        low, high = start, start * Decimal(str(ASSUMED_START_PRICE_FACTOR))
        basis = (
            "your starting price, up to an assumed "
            f"×{ASSUMED_START_PRICE_FACTOR} for the upper end"
        )
    elif provider and provider.hourly_rate_amount:
        hourly = Decimal(provider.hourly_rate_amount)
        h = ASSUMED_HOURS_PER_MILESTONE
        low, high = hourly * h["min"] * n_milestones, hourly * h["max"] * n_milestones
        # shortcut: 10-20 hours per milestone is an assumed figure, not data. Upgrade: let the
        # freelancer set hours, or use their history of completed milestones.
        basis = (
            f"your hourly rate × an assumed {h['min']}–{h['max']} hours per milestone"
        )
    if brief.get("budgetKnown") and brief.get("budgetMax"):
        bmin, bmax = Decimal(str(brief["budgetMin"])), Decimal(str(brief["budgetMax"]))
        if low is None:
            low, high, basis = bmin, bmax, "the client's stated budget"
            # The amounts are the client's, so the label must be the client's too ("" = not stated).
            currency = brief.get("currency") or ""
        elif brief.get("currencyKnown") and provider and provider.currency == brief.get("currency"):
            within = not (high < bmin or low > bmax)
            basis += "; within the client's budget" if within else "; outside the client's budget"
        else:
            # Never compare amounts in different or unstated currencies (judge ruling).
            basis += (
                "; the client's budget is in a different or unstated currency, "
                "so it is not compared"
            )
    return {
        "currency": currency,
        "min": float(round(low, 0)) if low is not None else None,
        "max": float(round(high, 0)) if high is not None else None,
        "basis": basis,
    }


def build_proposal(user, project_text: str, client_name: str = "") -> dict:
    brief = extraction.build_brief(project_text)
    intent = str(brief.pop("_intent", "") or "")
    provider, my_skills, verified = _freelancer_profile(user)

    required = brief.get("skills") or []
    mine_lower = {s.lower(): s for s in my_skills}
    matched = [s for s in required if s.lower() in mine_lower]
    gaps = [s for s in required if s.lower() not in mine_lower]

    milestones = _MILESTONE_TEMPLATES[_milestone_key(intent)]
    price = _price_range(provider, brief, len(milestones))

    questions = list(brief.get("clarifications") or [])
    questions.append("What does a successful result look like for you (how will you accept it)?")
    if gaps:
        questions.append(
            "Is experience in " + ", ".join(gaps) + " essential, or can it be covered another way?"
        )

    if provider is None:
        readiness = "no_profile"
    elif required and not matched:
        readiness = "weak_fit"
    elif gaps:
        readiness = "partial_fit"
    else:
        readiness = "good_fit"

    evidence_line = ""
    if verified:
        evidence_line = f" I have verified project evidence in {', '.join(verified[:3])}."
    elif provider and provider.completed_projects:
        evidence_line = f" I have completed {provider.completed_projects} projects on USAM."
    name = (provider.name if provider else "") or getattr(user, "get_full_name", lambda: "")()
    greeting = f"Hello {client_name}," if client_name else "Hello,"
    skill_line = (
        f"My experience in {', '.join(matched)} matches what you need."
        if matched
        else "I have read your requirements carefully."
    )
    plan_line = (
        "I suggest we work in these steps: "
        + "; ".join(f"{i + 1}) {m}" for i, m in enumerate(milestones))
        + "."
    )
    ask_line = "Before I confirm the final price and timeline, could you tell me: " + questions[0]
    draft = "\n\n".join(
        [
            greeting,
            f"Thank you for sharing your project: {brief['goal']}",
            skill_line + evidence_line,
            plan_line,
            ask_line,
            f"Best regards,\n{name}".strip(),
        ]
    )
    letter = refine(
        draft,
        prompt=(
            "Improve the wording of this freelance proposal. Keep every fact, skill, step and "
            "question exactly as given. Do not add experience, prices or promises."
        ),
        context={"skills": matched, "goal": brief["goal"]},
    )

    return {
        "requirements": {
            "goal": brief["goal"],
            "skills": required,
            "industry": brief.get("industry", ""),
            "timeline": brief.get("timeline", ""),
            "budgetKnown": brief.get("budgetKnown", False),
            "budgetMin": brief.get("budgetMin", 0),
            "budgetMax": brief.get("budgetMax", 0),
            "currency": brief.get("currency", ""),
            "currencyKnown": brief.get("currencyKnown", False),
            "missing": brief.get("missing", []),
        },
        "fit": {
            "readiness": readiness,
            "matchedSkills": matched,
            "skillGaps": gaps,
            "verifiedSkills": verified,
        },
        "plan": {
            "milestones": milestones,
            "price": price,
            # Assumptions, not data: the freelancer must confirm or edit them before any
            # number is used. The letter text contains no price.
            "assumedHoursPerMilestone": dict(ASSUMED_HOURS_PER_MILESTONE),
            "assumedStartingPriceFactor": ASSUMED_START_PRICE_FACTOR,
            "assumptionsNote": (
                "Assumptions, not data. Confirm or edit them before using the price."
            ),
        },
        "questionsForClient": questions,
        "proposal": letter,
        "requiresHumanSend": True,
    }
