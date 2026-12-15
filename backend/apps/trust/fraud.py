"""
Fraud signals, risk score, review queue and payout hold (Spec 09 task 9).

Rules (RULES below) read existing data and write one open `FraudSignal` per (rule, subject,
evidence) through `dedupe_key`. A user's risk score is the sum of the weights of their OPEN
signals, at most 100. Bands: below REVIEW_AT = low, from REVIEW_AT = shown in the staff queue,
from HOLD_AT = payouts are held (`finance.payout_safety.payouts_allowed` returns False).

Nothing here restricts an account. A hold stops money leaving; staff clear it, or dismiss the
signals, with a reason. Restricting an account is a separate human step (`confirm_restriction`)
that suspends the account through the same path as the staff suspend action.

Thresholds are starting values, not tuned on production data. Every rule can flag honest people
(a shared office network, a family that works from one device), so each signal is a lead for a
person to read, never a verdict.
"""

from __future__ import annotations

import ipaddress
from collections import defaultdict
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Count
from django.utils import timezone
from rest_framework.exceptions import APIException, NotFound, PermissionDenied, ValidationError

from apps.core import audit
from apps.core.events import emit

from .models import FraudSignal, RiskBand, RiskProfile

REVIEW_AT = 30
HOLD_AT = 60
WINDOW = timedelta(days=30)
LONG_WINDOW = timedelta(days=180)


class FraudRefused(APIException):
    status_code = 409
    default_code = "FRAUD_REFUSED"


def _subnet(ip: str) -> str:
    addr = ipaddress.ip_address(ip)
    net = ipaddress.ip_network(f"{ip}/{24 if addr.version == 4 else 64}", strict=False)
    return str(net)


def _emit(user, rule, weight, severity, detail, evidence, key):
    """Create the signal unless an identical one exists. Returns True when new."""
    sig, created = FraudSignal.objects.get_or_create(
        dedupe_key=key[:160],
        defaults=dict(
            subject_type="user",
            subject_id=str(user.uuid),
            signal=rule,
            severity=severity,
            detail=detail[:500],
            weight=weight,
            evidence=evidence,
        ),
    )
    return created


# ── rules: each returns the number of new signals ─────────────────────────────────
def rule_shared_device_ip(now) -> int:
    """Three or more accounts that logged in from the same device string and address in 30 days
    (weight 25), or six or more from one /24 (weight 10; shared networks are common)."""
    from apps.accounts.models import LoginEvent

    since = now - WINDOW
    rows = LoginEvent.objects.filter(
        result="success", user__isnull=False, created_at__gte=since, ip__isnull=False
    ).values_list("user_id", "device", "ip")
    same, subnet = defaultdict(set), defaultdict(set)
    for uid, device, ip in rows:
        if device:
            same[(device, ip)].add(uid)
        subnet[_subnet(ip)].add(uid)
    made = 0
    from django.contrib.auth import get_user_model

    User = get_user_model()
    for (device, ip), uids in same.items():
        if len(uids) >= 3:
            for u in User.objects.filter(pk__in=uids):
                made += _emit(
                    u, "shared_device_ip", 25, "medium",
                    f"{len(uids)} accounts share a device and address.",
                    {"accounts": len(uids)}, f"shared_device_ip:{u.uuid}:{ip}",
                )  # fmt: skip
    for net, uids in subnet.items():
        if len(uids) >= 6:
            for u in User.objects.filter(pk__in=uids):
                made += _emit(
                    u, "shared_subnet", 10, "low",
                    f"{len(uids)} accounts log in from one /24 network.",
                    {"accounts": len(uids)}, f"shared_subnet:{u.uuid}:{net}",
                )  # fmt: skip
    return made


def rule_fund_and_cancel(now) -> int:
    """A client with three or more milestones refunded in 30 days (weight 20)."""
    from apps.engagement.models import Milestone

    rows = (
        Milestone.objects.filter(state="refunded", updated_at__gte=now - WINDOW)
        .values("project__client_user")
        .annotate(n=Count("id"))
        .filter(n__gte=3, project__client_user__isnull=False)
    )
    from django.contrib.auth import get_user_model

    made = 0
    for r in rows:
        user = get_user_model().objects.filter(pk=r["project__client_user"]).first()
        if user:
            made += _emit(
                user, "fund_and_cancel", 20, "medium",
                f"{r['n']} milestones refunded in 30 days.", {"count": r["n"]},
                f"fund_and_cancel:{user.uuid}:{now.date().isocalendar()[:2]}",
            )  # fmt: skip
    return made


def rule_chargebacks(now) -> int:
    """Each chargeback received against the user's orders in 180 days (weight 40)."""
    import uuid as uuidlib

    from apps.finance.models import Chargeback, Order

    made = 0
    for cb in Chargeback.objects.filter(created_at__gte=now - LONG_WINDOW).exclude(
        order_reference=""
    ):
        try:
            order_id = uuidlib.UUID(cb.order_reference)
        except ValueError:
            continue
        order = Order.objects.filter(uuid=order_id).select_related("user").first()
        if order and order.user:
            made += _emit(
                order.user, "chargeback", 40, "high",
                "A chargeback was received on an order.", {"chargeback": str(cb.uuid)},
                f"chargeback:{cb.uuid}",
            )  # fmt: skip
    return made


def rule_masked_contact(now) -> int:
    """Three or more contact-masking events in 30 days (weight 10; ten or more: 20). The raw
    events come from the messaging code as `contact_masked` signals with weight 0."""
    from django.contrib.auth import get_user_model

    rows = (
        FraudSignal.objects.filter(signal="contact_masked", created_at__gte=now - WINDOW)
        .values("subject_id")
        .annotate(n=Count("id"))
        .filter(n__gte=3)
    )
    made = 0
    for r in rows:
        user = get_user_model().objects.filter(uuid=r["subject_id"]).first()
        if user:
            weight = 20 if r["n"] >= 10 else 10
            made += _emit(
                user, "masked_contact_attempts", weight, "low",
                f"{r['n']} messages had contact details masked in 30 days.", {"count": r["n"]},
                f"masked_contact:{user.uuid}:{weight}",
            )  # fmt: skip
    return made


def rule_kyc_payout_name(now) -> int:
    """A verified identity whose name shares no word with the label of the active payout
    destination (weight 30). Skipped when the label is empty."""
    from apps.finance.models import PayoutDestination

    made = 0
    dests = (
        PayoutDestination.objects.filter(is_active=True).exclude(label="").select_related("user")
    )
    for dest in dests:
        user = dest.user
        if not user.verification_cases.filter(tier="identity", status="verified").exists():
            continue
        names = {w for w in f"{user.first_name} {user.last_name}".casefold().split() if len(w) > 1}
        label = {w for w in dest.label.casefold().split() if len(w) > 1}
        if names and label and not (names & label):
            made += _emit(
                user, "kyc_payout_name_mismatch", 30, "medium",
                "The payout account name does not match the verified name.",
                {"destination": str(dest.uuid)}, f"kyc_payout:{user.uuid}:{dest.uuid}",
            )  # fmt: skip
    return made


def rule_review_ring(now) -> int:
    """A user with two or more reciprocal review partners who wrote at least 70% of the reviews
    the user received, with at least 3 received (weight 25)."""
    from django.contrib.auth import get_user_model

    from .models import Review

    edges = defaultdict(int)  # (author, subject) -> count
    for author, owner in Review.objects.filter(
        created_at__gte=now - 365 * timedelta(days=1), author__isnull=False,
        provider__owner_user__isnull=False,
    ).values_list("author_id", "provider__owner_user_id"):  # fmt: skip
        if author != owner:
            edges[(author, owner)] += 1
    received = defaultdict(int)
    for (_, subject), n in edges.items():
        received[subject] += n
    made = 0
    for subject, total in received.items():
        if total < 3:
            continue
        partners = {a for (a, s) in edges if s == subject and (subject, a) in edges}
        from_partners = sum(n for (a, s), n in edges.items() if s == subject and a in partners)
        if len(partners) >= 2 and from_partners / total >= 0.7:
            user = get_user_model().objects.filter(pk=subject).first()
            if user:
                made += _emit(
                    user, "review_ring", 25, "medium",
                    f"{len(partners)} accounts review each other and wrote most reviews here.",
                    {"partners": len(partners)}, f"review_ring:{user.uuid}:{len(partners)}",
                )  # fmt: skip
    return made


RULES = (
    rule_shared_device_ip,
    rule_fund_and_cancel,
    rule_chargebacks,
    rule_masked_contact,
    rule_kyc_payout_name,
    rule_review_ring,
)


# ── score, band, hold ─────────────────────────────────────────────────────────────
def band_for(score: int) -> str:
    return (
        RiskBand.HOLD
        if score >= HOLD_AT
        else RiskBand.REVIEW if score >= REVIEW_AT else RiskBand.LOW
    )


def recompute(user) -> RiskProfile:
    """Score = sum of open signal weights (max 100). A hold is set at HOLD_AT and stays off after
    staff cleared it, unless a signal newer than the clearing pushes the band to hold again."""
    now = timezone.now()
    open_sigs = list(
        FraudSignal.objects.filter(
            subject_type="user", subject_id=str(user.uuid), review_status="open", weight__gt=0
        )
    )
    score = min(100, sum(s.weight for s in open_sigs))
    band = band_for(score)
    profile, _ = RiskProfile.objects.get_or_create(user=user)
    newest = max((s.created_at for s in open_sigs), default=None)
    hold = band == RiskBand.HOLD and (
        profile.hold_cleared_at is None or (newest and newest > profile.hold_cleared_at)
    )
    changed = (profile.score, profile.band, profile.payout_hold) != (score, band, hold)
    profile.score, profile.band, profile.payout_hold, profile.computed_at = score, band, hold, now
    profile.save()
    if changed and hold:
        emit("risk.payout_hold", "user", str(user.uuid), {"score": score})
        audit.record(
            "risk.payout_hold_set",
            resource_type="user",
            resource_id=str(user.uuid),
            after={"score": score},
        )
    return profile


def run_scan(now=None) -> dict:
    now = now or timezone.now()
    created = sum(rule(now) for rule in RULES)
    ids = set(
        FraudSignal.objects.filter(subject_type="user", weight__gt=0).values_list(
            "subject_id", flat=True
        )
    ) | set(RiskProfile.objects.values_list("user__uuid", flat=True).iterator())
    from django.contrib.auth import get_user_model

    n = 0
    for user in get_user_model().objects.filter(uuid__in=[str(i) for i in ids]):
        recompute(user)
        n += 1
    return {"signals_created": created, "profiles": n}


# ── staff review queue ────────────────────────────────────────────────────────────────
@transaction.atomic
def review_signal(staff, signal_uuid, decision: str, reason: str) -> FraudSignal:
    if decision not in ("confirm", "dismiss"):
        raise ValidationError({"decision": "Use confirm or dismiss."})
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError({"reason": "Give a reason."})
    sig = FraudSignal.objects.select_for_update().filter(uuid=signal_uuid).first()
    if sig is None:
        raise NotFound("Signal not found.")
    if sig.review_status != "open":
        raise FraudRefused("This signal was already reviewed.")
    if sig.subject_id == str(staff.uuid):
        raise PermissionDenied("You cannot review a signal about yourself.")
    sig.review_status = "confirmed" if decision == "confirm" else "dismissed"
    sig.resolved = True
    sig.reviewed_by, sig.reviewed_at, sig.review_reason = staff, timezone.now(), reason[:500]
    sig.save()
    audit.record(
        "staff.fraud.review", resource_type="fraud_signal", resource_id=str(sig.uuid),
        after={"decision": decision}, reason=reason, actor=staff,
    )  # fmt: skip
    from django.contrib.auth import get_user_model

    user = get_user_model().objects.filter(uuid=sig.subject_id).first()
    if user:
        recompute(user)
    return sig


@transaction.atomic
def clear_hold(staff, user_uuid, reason: str) -> RiskProfile:
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError({"reason": "Give a reason."})
    profile = RiskProfile.objects.select_for_update().filter(user__uuid=user_uuid).first()
    if profile is None:
        raise NotFound("Risk profile not found.")
    if profile.user_id == staff.pk:
        raise PermissionDenied("You cannot clear your own hold.")
    profile.payout_hold = False
    profile.hold_cleared_by, profile.hold_cleared_at = staff, timezone.now()
    profile.save()
    audit.record(
        "staff.fraud.clear_hold", resource_type="user", resource_id=str(profile.user.uuid),
        reason=reason, actor=staff,
    )  # fmt: skip
    return profile


@transaction.atomic
def confirm_restriction(staff, signal_uuid, reason: str):
    """A person confirms that a CONFIRMED signal justifies suspending the account."""
    from apps.accounts.models import AccountStatus

    sig = FraudSignal.objects.filter(uuid=signal_uuid, review_status="confirmed").first()
    if sig is None:
        raise FraudRefused("Confirm the signal first.")
    from django.contrib.auth import get_user_model

    user = get_user_model().objects.select_for_update().filter(uuid=sig.subject_id).first()
    if user is None or user.pk == staff.pk:
        raise PermissionDenied("This account cannot be restricted by you.")
    before = {"status": user.status, "is_active": user.is_active}
    user.status, user.is_active = AccountStatus.SUSPENDED, False
    user.save(update_fields=["status", "is_active", "updated_at"])
    audit.record(
        "staff.fraud.restrict", resource_type="user", resource_id=str(user.uuid),
        before=before, after={"status": user.status, "is_active": False},
        reason=reason, actor=staff,
    )  # fmt: skip
    return user


def payout_held(user) -> bool:
    return RiskProfile.objects.filter(user=user, payout_hold=True).exists()


def enabled() -> bool:
    return getattr(settings, "FRAUD_PAYOUT_HOLD_ENABLED", True)
