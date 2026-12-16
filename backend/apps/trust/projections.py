"""
Trust presentation projections: TrustProfile, Reputation, ReviewSubject — exact frontend shapes.
"""

from __future__ import annotations

from django.db.models import Q

from .models import Review


def trust_profile(user) -> dict:
    """TrustProfile for the current user (score + verification tracks)."""
    from apps.accounts.models import VerificationStatus  # noqa: F401 (may vary)

    provider = _provider_for(user)
    from . import dss

    snapshot = provider.reputation_snapshots.first() if provider else None
    shown = dss.visible(snapshot)
    score = int(snapshot.score) if shown else 0
    tier = snapshot.level if shown else "New"

    tracks = [
        _track(
            "identity",
            "Identity verification",
            "Confirm your legal identity.",
            _verified(user, "identity"),
            [("Government ID", True), ("Selfie match", _verified(user, "identity"))],
        ),
        _track(
            "payment",
            "Payment verification",
            "Verify a payout method.",
            _verified(user, "payment"),
            [("Bank or card on file", _verified(user, "payment"))],
        ),
        _track(
            "skill",
            "Skill verification",
            "Validate your core skills with evidence.",
            "in_review" if provider else "not_started",
            [("Skill evidence submitted", bool(provider))],
        ),
    ]
    from . import levels

    return {
        "score": score,
        "tier": tier,
        "dss": dss.view(snapshot),
        "badges": levels.badges_view(provider) if provider else [],
        "explanation": (
            "Your Delivery Success Score is shown after 3 completed contracts. "
            "Until then you are listed as New talent."
        ),
        "factors": [
            {"label": "Verification", "value": _verification_summary(user), "weight": ""},
            {
                "label": "Delivery track record",
                "value": f"{provider.completed_projects if provider else 0} projects",
                "weight": "",
            },
            {
                "label": "Client outcomes",
                "value": f"{score}% success" if shown else "New talent",
                "weight": "",
            },
        ],
        "tracks": tracks,
    }


def _track(track_id, name, description, status, requirements):
    out = {
        "id": track_id,
        "name": name,
        "description": description,
        "status": status,
        "requirements": [{"label": label, "done": bool(done)} for label, done in requirements],
    }
    return out


def _provider_for(user):
    if not (user and getattr(user, "is_authenticated", False)):
        return None
    from apps.talent.models import Provider

    return Provider.objects.filter(owner_user=user).first()


_TIER_MAP = {"identity": "identity", "payment": "business"}


def _verified(user, kind) -> str:
    """Map the user's VerificationCase status for the relevant tier to a track status."""
    if not (user and getattr(user, "is_authenticated", False)):
        return "not_started"
    tier = _TIER_MAP.get(kind, "basic")
    case = user.verification_cases.filter(tier=tier).first()
    if not case:
        return "not_started"
    return {"verified": "verified", "pending": "in_review", "not_started": "not_started"}.get(
        case.status, case.status
    )


def _verification_summary(user) -> str:
    if not (user and getattr(user, "is_authenticated", False)):
        return "Unverified"
    verified = user.verification_cases.filter(status="verified").values_list("tier", flat=True)
    verified = list(verified)
    if not verified:
        return "Unverified"
    return ", ".join(t.title() for t in verified)


# ── Reputation (freelancer OS) ────────────────────────────────────────────────
def reputation(user) -> dict:
    from . import dss, levels
    from .reviews import public_reviews

    provider = _provider_for(user)
    if not provider:
        return _empty_reputation()

    snapshot = provider.reputation_snapshots.first()
    reviews = list(public_reviews(provider).exclude(side="provider"))
    view = dss.view(snapshot)
    # The number is shown only from the minimum sample; the inputs are always shown to the owner.
    score = view["score"] if view["visible"] else 0
    level = snapshot.level if snapshot else "New"
    breakdown = snapshot.breakdown if snapshot else []

    return {
        "score": score,
        "level": level,
        "dss": {**view, "components": snapshot.components if snapshot else {}},
        "badges": levels.badges_view(provider),
        "verification": _verification_summary(user),
        "breakdown": breakdown,
        "complexityAdjusted": score,
        "clientSatisfaction": snapshot.client_satisfaction if snapshot else 0,
        "history": [
            {"month": s.created_at.strftime("%Y-%m"), "score": s.score}
            for s in provider.reputation_snapshots.all()[:12]
            if dss.visible(s)
        ],
        "signals": _signals(provider),
        "reviews": [
            {
                "id": str(r.uuid),
                "client": r.author_name,
                "project": r.project_label,
                "rating": r.rating,
                "at": r.created_at.date().isoformat(),
                "outcome": r.outcome,
                "body": r.body,
                **({"reply": r.response_text or r.reply} if (r.response_text or r.reply) else {}),
            }
            for r in reviews
        ],
    }


def _signals(provider):
    signals = []
    if provider.repeat_hire_rate and provider.repeat_hire_rate >= 40:
        signals.append(
            {
                "label": "High repeat hire rate",
                "detail": f"{provider.repeat_hire_rate}% of clients return",
                "tone": "positive",
            }
        )
    if provider.success_rate and provider.success_rate >= 90:
        signals.append(
            {
                "label": "Strong delivery",
                "detail": f"{provider.success_rate}% success rate",
                "tone": "positive",
            }
        )
    if provider.review_count and provider.review_count < 3:
        signals.append(
            {"label": "Building track record", "detail": "Few reviews so far", "tone": "watch"}
        )
    return signals or [
        {"label": "New provider", "detail": "Establishing reputation", "tone": "watch"}
    ]


def _empty_reputation():
    return {
        "score": 0,
        "level": "Unrated",
        "dss": {"visible": False, "score": None, "label": "New talent", "sampleSize": 0},
        "badges": [],
        "verification": "Unverified",
        "breakdown": [],
        "complexityAdjusted": 0,
        "clientSatisfaction": 0,
        "history": [],
        "signals": [],
        "reviews": [],
    }


# ── Review subjects ────────────────────────────────────────────────────────────
def review_subjects(user) -> list[dict]:
    """Completed contracts the user can review and has not reviewed yet (either side)."""
    from apps.engagement.models import Project

    from . import reviews

    if not (user and getattr(user, "is_authenticated", False)):
        return []
    projects = (
        Project.objects.filter(Q(client_user=user) | Q(provider__owner_user=user))
        .select_related("provider", "outcome")
        .prefetch_related("milestones")
        .distinct()
    )
    done = {
        pid
        for pid in Review.objects.filter(author=user).values_list("project_id", flat=True)
        if pid
    }
    out = []
    for p in projects:
        if p.pk in done or not reviews.is_completed(p):
            continue
        side = reviews.side_of(user, p)
        out.append(
            {
                "id": str(p.uuid),
                "project": p.name,
                "counterparty": p.provider_name if side == "client" else p.client_name,
                "role": "Provider" if side == "client" else "Client",
                "side": side,
                "completedAt": (p.due_at.isoformat() if p.due_at else ""),
                "outcome": (p.outcome.metric if getattr(p, "outcome", None) else ""),
            }
        )
    return out
