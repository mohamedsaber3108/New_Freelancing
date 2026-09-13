"""
AI reply + suggestion engines. Both are grounded in REAL user context (projects, opportunities,
pricing, reputation) and produced deterministically; the AI provider only refines the prose.
Suggestions surface concrete next actions, never invented data.
"""

from __future__ import annotations

import uuid as uuidlib
from datetime import datetime, timezone

from apps.core import audit
from apps.core.events import emit

from . import providers
from .models import AIConversation, AIMessage


def _now():
    return datetime.now(timezone.utc).isoformat()


def reply(user, prompt: str, *, surface="assistant") -> dict:
    """Persist the user turn + an assistant turn; return the assistant AIMessage shape."""
    convo, _ = AIConversation.objects.get_or_create(
        user=user, surface=surface, defaults={"title": prompt[:60]}
    )
    AIMessage.objects.create(conversation=convo, user=user, role="user", content=prompt)

    provider = providers.get_provider()
    deterministic = _deterministic_reply(user, prompt)
    content = providers.refine(deterministic, prompt=prompt, context=_user_context(user))

    msg = AIMessage.objects.create(
        conversation=convo, user=user, role="assistant", content=content, provider=provider.name
    )
    emit("ai.reply", "user", str(user.id), {"surface": surface, "provider": provider.name})
    audit.record("ai.reply", resource_type="ai_conversation", resource_id=str(convo.uuid))
    return _message_shape(msg)


def _deterministic_reply(user, prompt: str) -> str:
    p = prompt.lower()
    if "price" in p or "rate" in p or "pricing" in p:
        return (
            "For pricing, base your rate on scope complexity, urgency and current demand. "
            "Use the pricing tool to get a recommended range, then adjust for your win rate."
        )
    if "proposal" in p:
        return (
            "A strong proposal leads with the client's outcome, shows relevant evidence, and "
            "breaks work into milestones with clear acceptance criteria."
        )
    if "match" in p or "find" in p or "hire" in p:
        return (
            "Describe your goal, must-have skills, budget and timeline — I'll route you to the "
            "best-fit talent, service or team with explainable match reasons."
        )
    return (
        "I can help with discovery, matching, pricing, proposals and delivery. "
        "Tell me your goal and I'll suggest the next step."
    )


def messages(user, *, surface="assistant") -> list[dict]:
    qs = AIMessage.objects.filter(user=user, conversation__surface=surface)
    return [_message_shape(m) for m in qs]


def _message_shape(m: AIMessage) -> dict:
    return {"id": str(m.uuid), "role": m.role, "content": m.content, "at": m.created_at.isoformat()}


def _user_context(user) -> dict:
    ctx = {}
    from apps.talent.models import Provider

    provider = Provider.objects.filter(owner_user=user).first()
    if provider:
        ctx["skills"] = [ps.skill.name for ps in provider.provider_skills.all()][:6]
    return ctx


# ── suggestions (grounded in real context) ────────────────────────────────────
def suggestions(user) -> list[dict]:
    """Generate AISuggestion[] from the user's real state. Empty is valid."""
    out = []
    from apps.talent.models import Provider

    provider = Provider.objects.filter(owner_user=user).first()

    # Delivery: at-risk / blocked projects.
    from apps.engagement.models import Project

    projects = Project.objects.filter(provider__owner_user=user).exclude(state="accepted")
    at_risk = [p for p in projects if p.health in ("at_risk", "blocked", "critical")]
    if at_risk:
        out.append(
            _suggestion(
                "project_risk",
                f"{len(at_risk)} project(s) need attention",
                "One or more active projects are at risk — review milestones and unblock "
                "dependencies.",
                0.8,
                "Protect delivery and reputation",
            )
        )

    # Reputation-building nudge.
    if provider and (provider.review_count or 0) < 3:
        out.append(
            _suggestion(
                "recommendation",
                "Build your track record",
                "Complete and get reviews on a few engagements to lift your reputation and "
                "match rate.",
                0.6,
                "Higher match rate",
            )
        )

    # Pricing nudge for providers with no rate set.
    if provider and not (provider.hourly_rate_amount or provider.starting_price_amount):
        out.append(
            _suggestion(
                "action",
                "Set your pricing",
                "Add a rate or starting price so you appear in budget-filtered searches.",
                0.7,
                "More qualified matches",
            )
        )

    # Open opportunities.
    from apps.engagement.models import ClientRequest, RequestStatus

    open_reqs = ClientRequest.objects.filter(
        status__in=[RequestStatus.MATCHING, RequestStatus.QUOTED]
    ).count()
    if provider and open_reqs:
        out.append(
            _suggestion(
                "opportunity",
                f"{open_reqs} open opportunit(ies)",
                "There are open client requests that may fit your profile — review and respond.",
                0.65,
                "New pipeline",
            )
        )

    return out


def _suggestion(kind, title, detail, confidence, impact) -> dict:
    return {
        "id": uuidlib.uuid4().hex,
        "kind": _map_kind(kind),
        "title": title,
        "detail": detail,
        "confidence": confidence,
        "impact": impact,
    }


def _map_kind(kind) -> str:
    # Frontend AISuggestionKind = recommendation|action|automation|approval_required
    return {
        "project_risk": "approval_required",
        "recommendation": "recommendation",
        "action": "action",
        "opportunity": "recommendation",
        "automation": "automation",
    }.get(kind, "recommendation")
