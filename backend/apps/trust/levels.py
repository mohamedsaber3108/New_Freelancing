"""
Levels and badges (Spec 09 task 3). Thresholds are plain numbers in LEVELS so the help page can
print them. Levels are re-evaluated monthly (engine `trust.evaluate_levels`), not on every
nightly DSS run, so a level does not flap.

shortcut: "earnings" adds up `Project.paid_amount` over the last 24 months in each project's own
currency, with no conversion. Upgrade with an FX-converted ledger query when thresholds matter in
production.
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from statistics import median

from django.db.models import Sum
from django.utils import timezone

from apps.core import audit
from apps.core.events import emit

from . import dss
from .models import BadgeKind, FraudSignal, ProviderBadge, ReputationSnapshot

# (name, min completed contracts, min DSS, min earnings, needs_clean_record); best level first.
LEVELS = (
    ("Top", 25, Decimal("88"), Decimal("50000"), True),
    ("Established", 10, Decimal("75"), Decimal("5000"), True),
    ("Rising", 3, Decimal("60"), Decimal("0"), False),
)
BASE_LEVEL = "New"
VIOLATION_WINDOW = timedelta(days=180)
FAST_REPLY_HOURS = 2
FAST_REPLY_MIN_SAMPLES = 5


def has_recent_violation(provider, now=None) -> bool:
    now = now or timezone.now()
    ids = [str(provider.uuid)]
    if provider.owner_user_id:
        ids.append(str(provider.owner_user.uuid))
    return FraudSignal.objects.filter(
        subject_id__in=ids, review_status="confirmed", reviewed_at__gte=now - VIOLATION_WINDOW
    ).exists()


def earnings(provider, now=None) -> Decimal:
    from apps.engagement.models import Project

    now = now or timezone.now()
    total = Project.objects.filter(
        provider=provider, state="accepted", updated_at__gte=now - dss.WINDOW
    ).aggregate(t=Sum("paid_amount"))["t"]
    return total or Decimal("0")


def level_for(provider, snapshot, now=None) -> str:
    if not dss.visible(snapshot):
        return BASE_LEVEL
    clean = not has_recent_violation(provider, now)
    paid = earnings(provider, now)
    for name, contracts, min_dss, min_paid, needs_clean in LEVELS:
        if (
            snapshot.sample_size >= contracts
            and Decimal(str(snapshot.score)) >= min_dss
            and paid >= min_paid
            and (clean or not needs_clean)
        ):
            return name
    return BASE_LEVEL


def evaluate_level(provider, now=None) -> str:
    """Set the provider's level on the newest DSS snapshot. Returns the level."""
    snap = ReputationSnapshot.objects.filter(provider=provider, context="overall").first()
    if snap is None:
        return BASE_LEVEL
    new = level_for(provider, snap, now)
    if new != snap.level:
        before = snap.level
        snap.level = new
        snap.save(update_fields=["level", "updated_at"])
        emit("provider.level_changed", "provider", str(provider.uuid), {"from": before, "to": new})
        audit.record(
            "provider.level_changed",
            resource_type="provider",
            resource_id=str(provider.uuid),
            before={"level": before},
            after={"level": new},
        )
    return new


# ── Badges ────────────────────────────────────────────────────────────────────
def award(provider, kind, skill=None, now=None) -> bool:
    """Idempotent: an active badge of this kind (and skill) is not awarded twice."""
    if ProviderBadge.objects.filter(
        provider=provider, kind=kind, skill=skill, revoked_at__isnull=True
    ).exists():
        return False
    ProviderBadge.objects.create(
        provider=provider, kind=kind, skill=skill, awarded_at=now or timezone.now()
    )
    audit.record(
        "badge.awarded",
        resource_type="provider",
        resource_id=str(provider.uuid),
        after={"kind": str(kind), "skill": skill.key if skill else None},
    )
    return True


def revoke(provider, kind, skill=None) -> bool:
    n = ProviderBadge.objects.filter(
        provider=provider, kind=kind, skill=skill, revoked_at__isnull=True
    ).update(revoked_at=timezone.now())
    if n:
        audit.record(
            "badge.revoked",
            resource_type="provider",
            resource_id=str(provider.uuid),
            after={"kind": str(kind)},
        )
    return bool(n)


def median_first_reply_hours(provider, now=None, days=30):
    """Median hours between a message to the provider and the provider's first reply, over the
    last `days`. Returns (median or None, samples)."""
    from apps.platform.models import Conversation, Message

    now = now or timezone.now()
    user = provider.owner_user
    if user is None:
        return None, 0
    since = now - timedelta(days=days)
    waits = []
    convs = Conversation.objects.filter(members=user, last_at__gte=since).values_list(
        "pk", flat=True
    )[:500]
    for conv_id in convs:
        pending = None
        for m in (
            Message.objects.filter(conversation_id=conv_id, created_at__gte=since, deleted_at=None)
            .exclude(kind="system")
            .order_by("created_at")
            .only("sender_id", "created_at")
        ):
            if m.sender_id == user.pk:
                if pending is not None:
                    waits.append((m.created_at - pending).total_seconds() / 3600)
                    pending = None
            elif pending is None:
                pending = m.created_at
    if len(waits) < FAST_REPLY_MIN_SAMPLES:
        return None, len(waits)
    return median(waits), len(waits)


def sync_badges(provider, now=None) -> None:
    """Identity, business and fast-responder badges follow current facts."""
    user = provider.owner_user
    if user is not None:
        cases = dict(user.verification_cases.values_list("tier", "status"))
        for tier, kind in (("identity", BadgeKind.IDENTITY), ("business", BadgeKind.BUSINESS)):
            if cases.get(tier) == "verified":
                award(provider, kind, now=now)
            else:
                revoke(provider, kind)
    med, _ = median_first_reply_hours(provider, now)
    if med is not None and med < FAST_REPLY_HOURS:
        award(provider, BadgeKind.FAST_RESPONDER, now=now)
    else:
        revoke(provider, BadgeKind.FAST_RESPONDER)


def badges_view(provider) -> list[dict]:
    rows = provider.badges.filter(revoked_at__isnull=True).select_related("skill")
    return [
        {
            "kind": b.kind,
            "skill": b.skill.name if b.skill else None,
            "awardedAt": b.awarded_at.isoformat(),
        }
        for b in rows
    ]


def levels_doc() -> list[dict]:
    return [
        {
            "level": name,
            "minContracts": c,
            "minDss": str(d),
            "minEarnings": str(e),
            "noRecentViolation": clean,
        }
        for name, c, d, e, clean in LEVELS
    ] + [{"level": BASE_LEVEL, "minContracts": 0}]
