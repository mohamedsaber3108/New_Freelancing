"""
Trust presentation projections: TrustProfile, Reputation, ReviewSubject — exact frontend shapes.
"""

from __future__ import annotations


def trust_profile(user) -> dict:
    """TrustProfile for the current user (score + verification tracks)."""
    from apps.accounts.models import VerificationStatus  # noqa: F401 (may vary)

    provider = _provider_for(user)
    score = int(provider.success_rate) if provider and provider.success_rate else 60
    tier = (
        "Elite"
        if score >= 90
        else "Established" if score >= 75 else "Proven" if score >= 60 else "Emerging"
    )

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
    return {
        "score": score,
        "tier": tier,
        "explanation": (
            "Your trust score reflects verification depth, delivery track record, "
            "and client outcomes."
        ),
        "factors": [
            {"label": "Verification", "value": _verification_summary(user), "weight": "30%"},
            {
                "label": "Delivery track record",
                "value": f"{provider.completed_projects if provider else 0} projects",
                "weight": "40%",
            },
            {"label": "Client outcomes", "value": f"{score}% success", "weight": "30%"},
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
    provider = _provider_for(user)
    if not provider:
        return _empty_reputation()

    snapshot = provider.reputation_snapshots.first()
    reviews = list(provider.reviews.all())
    score = snapshot.score if snapshot else (provider.success_rate or 0)
    level = snapshot.level if snapshot else "Emerging"
    breakdown = (
        snapshot.breakdown
        if snapshot
        else [{"label": "Quality", "value": (provider.rating or 0) * 20}]
    )

    return {
        "score": score,
        "level": level,
        "verification": _verification_summary(user),
        "breakdown": breakdown,
        "complexityAdjusted": snapshot.complexity_adjusted if snapshot else score,
        "clientSatisfaction": (
            snapshot.client_satisfaction if snapshot else (provider.rating or 0) * 20
        ),
        "history": [
            {"month": s.created_at.strftime("%Y-%m"), "score": s.score}
            for s in provider.reputation_snapshots.all()[:12]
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
                **({"reply": r.reply} if r.reply else {}),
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
    """Completed engagements the user can review."""
    from apps.engagement.models import Project

    if not (user and getattr(user, "is_authenticated", False)):
        return []
    projects = Project.objects.filter(client_user=user, state="accepted")
    return [
        {
            "id": str(p.uuid),
            "project": p.name,
            "counterparty": p.provider_name,
            "role": "Provider",
            "completedAt": (p.due_at.isoformat() if p.due_at else ""),
            "outcome": (p.outcome.metric if getattr(p, "outcome", None) else ""),
        }
        for p in projects
    ]
