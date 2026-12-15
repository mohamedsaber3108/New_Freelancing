"""
Referral codes, fraud checks and rewards (Spec 15, requirement 3).

Rules
* A referral is attached once per referred user, only by that user, within
  REFERRAL_ATTACH_WINDOW_DAYS of sign-up. Self-referral is refused.
* IP bursts and device reuse mark the referral `held`. Held referrals never pay out by themselves.
* The reward stays pending until the referred user's first accepted milestone. Then both sides get
  REFERRAL_REWARD_AMOUNT as a ledger posting (kind `referral_reward`, unique reference) plus a
  `Credit` row. With amount 0 nothing is posted. The referrer is capped.
* If the accepted milestone is between the referrer and the referred user, the referral is held:
  that is the cheapest way to farm a reward.
"""

from __future__ import annotations

import secrets
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core import audit

from .analytics import hash_value
from .models import Referral, ReferralCode, ReferralReward, ReferralStatus, RewardRole

_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I


class ReferralError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def enabled() -> bool:
    return bool(settings.REFERRALS_ENABLED)


def reward_amount() -> Decimal:
    try:
        value = Decimal(str(settings.REFERRAL_REWARD_AMOUNT))
    except InvalidOperation:
        return Decimal("0")
    return value if value > 0 else Decimal("0")


def get_or_create_code(user) -> ReferralCode:
    existing = ReferralCode.objects.filter(user=user).first()
    if existing:
        return existing
    for _ in range(10):
        code = "".join(secrets.choice(_ALPHABET) for _ in range(8))
        try:
            with transaction.atomic():
                return ReferralCode.objects.create(user=user, code=code)
        except IntegrityError:
            existing = ReferralCode.objects.filter(user=user).first()
            if existing:  # lost a race with ourselves
                return existing
    raise ReferralError("code_unavailable", "Could not create a referral code.")


def _fraud_flags(referrer, referred, ip_hash: str, device_hash: str) -> list[str]:
    flags = []
    since = timezone.now() - timedelta(days=1)
    if ip_hash:
        same_ip = Referral.objects.filter(ip_hash=ip_hash, created_at__gte=since).count()
        if same_ip >= settings.REFERRAL_MAX_PER_IP_PER_DAY:
            flags.append("ip_burst")
    if device_hash and Referral.objects.filter(device_hash=device_hash).exists():
        flags.append("device_reuse")
    return flags


def attach(*, referred, code: str, ip: str = "", device_id: str = "") -> Referral:
    """Attach `referred` to the owner of `code`. Raises ReferralError on any refusal."""
    if not enabled():
        raise ReferralError("disabled", "Referrals are not available.")
    owner_code = ReferralCode.objects.select_related("user").filter(
        code=(code or "").strip().upper(), is_active=True
    )
    owner_code = owner_code.first()
    if owner_code is None:
        raise ReferralError("unknown_code", "This referral code is not valid.")
    if owner_code.user_id == referred.id:
        audit.record(
            "growth.referral.self_refused",
            resource_type="user",
            resource_id=str(referred.uuid),
            actor=referred,
        )
        raise ReferralError("self_referral", "You cannot use your own referral code.")
    window = timedelta(days=settings.REFERRAL_ATTACH_WINDOW_DAYS)
    if referred.date_joined < timezone.now() - window:
        raise ReferralError("window_closed", "A referral code must be added soon after sign-up.")
    if Referral.objects.filter(referred=referred).exists():
        raise ReferralError("already_referred", "A referral code was already added.")

    ip_hash = hash_value("ip:" + ip) if ip else ""
    device_hash = hash_value("device:" + device_id) if device_id else ""
    flags = _fraud_flags(owner_code.user, referred, ip_hash, device_hash)
    try:
        with transaction.atomic():
            referral = Referral.objects.create(
                code=owner_code,
                referrer=owner_code.user,
                referred=referred,
                status=ReferralStatus.HELD if flags else ReferralStatus.PENDING,
                ip_hash=ip_hash,
                device_hash=device_hash,
                flags=flags,
            )
    except IntegrityError:
        raise ReferralError("already_referred", "A referral code was already added.") from None
    audit.record(
        "growth.referral.attached",
        resource_type="referral",
        resource_id=str(referral.uuid),
        after={"status": referral.status, "flags": flags},
        actor=referred,
    )
    return referral


def _counterparties(milestone) -> tuple:
    project = milestone.project
    provider_user = getattr(getattr(project, "provider", None), "owner_user", None)
    return project.client_user, provider_user


@transaction.atomic
def qualify_for_milestone(milestone) -> list[Referral]:
    """Called after `milestone` was accepted. Grants rewards for referred parties on it."""
    if not enabled():
        return []
    client, provider_user = _counterparties(milestone)
    parties = [u for u in (client, provider_user) if u is not None]
    done = []
    for referral in Referral.objects.select_for_update().filter(
        referred__in=parties, status__in=[ReferralStatus.PENDING, ReferralStatus.HELD]
    ):
        if referral.status == ReferralStatus.HELD:
            continue  # staff decide; a held referral never pays out by itself
        other_ids = {u.id for u in parties if u.id != referral.referred_id}
        if referral.referrer_id in other_ids:
            referral.status = ReferralStatus.HELD
            referral.flags = [*referral.flags, "referrer_is_counterparty"]
            referral.save(update_fields=["status", "flags", "updated_at"])
            audit.record(
                "growth.referral.held",
                resource_type="referral",
                resource_id=str(referral.uuid),
                after={"flags": referral.flags},
            )
            continue
        grant_rewards(referral, milestone_uuid=str(milestone.uuid))
        done.append(referral)
    return done


@transaction.atomic
def grant_rewards(referral: Referral, *, milestone_uuid: str = "") -> list[ReferralReward]:
    """Mark the referral rewarded and post the rewards. Safe to call twice."""
    referral = Referral.objects.select_for_update().get(pk=referral.pk)
    if referral.status == ReferralStatus.REWARDED:
        return list(referral.rewards.all())
    referral.status = ReferralStatus.REWARDED
    referral.qualified_at = timezone.now()
    referral.milestone_uuid = milestone_uuid
    referral.save(update_fields=["status", "qualified_at", "milestone_uuid", "updated_at"])

    amount = reward_amount()
    rewards: list[ReferralReward] = []
    if amount > 0:
        rewards.append(_post_reward(referral, referral.referred, RewardRole.REFERRED, amount))
        paid = ReferralReward.objects.filter(
            beneficiary=referral.referrer, role=RewardRole.REFERRER
        ).count()
        if paid < settings.REFERRAL_MAX_REWARDS_PER_REFERRER:
            rewards.append(_post_reward(referral, referral.referrer, RewardRole.REFERRER, amount))
        else:
            audit.record(
                "growth.referral.referrer_capped",
                resource_type="referral",
                resource_id=str(referral.uuid),
            )
    audit.record(
        "growth.referral.rewarded",
        resource_type="referral",
        resource_id=str(referral.uuid),
        after={"amount": str(amount), "rewards": len(rewards), "milestone": milestone_uuid},
    )
    return rewards


def _post_reward(referral, user, role, amount: Decimal) -> ReferralReward:
    from apps.finance import ledger
    from apps.finance.models import AccountType, Credit

    currency = settings.REFERRAL_REWARD_CURRENCY
    reference = f"referral:{referral.uuid}:{role}"
    expense = ledger.get_account("referral_rewards", AccountType.EXPENSE, currency=currency)
    liability = ledger.get_account(
        "user_credits", AccountType.LIABILITY, user=user, currency=currency
    )
    ledger.post(
        reference,
        [(expense, amount, Decimal("0.00")), (liability, Decimal("0.00"), amount)],
        kind="referral_reward",
        memo="Referral reward",
    )
    Credit.objects.get_or_create(
        user=user,
        reference=reference,
        defaults={
            "description": "Referral reward",
            "amount": amount,
            "currency": currency,
            "status": "available",
        },
    )
    reward, _ = ReferralReward.objects.get_or_create(
        referral=referral,
        role=role,
        defaults={
            "beneficiary": user,
            "amount": amount,
            "currency": currency,
            "ledger_reference": reference,
        },
    )
    return reward


def summary(user) -> dict:
    code = get_or_create_code(user)
    made = Referral.objects.filter(referrer=user)
    return {
        "enabled": enabled(),
        "code": code.code,
        "referred": made.count(),
        "pending": made.filter(status=ReferralStatus.PENDING).count(),
        "rewarded": made.filter(status=ReferralStatus.REWARDED).count(),
    }


@transaction.atomic
def review_held(referral: Referral, decision: str) -> Referral:
    """Staff decision on a held referral: `release` lets it pay out at the first accepted
    milestone, `reject` closes it. Anything not held is refused."""
    referral = Referral.objects.select_for_update().get(pk=referral.pk)
    if referral.status != ReferralStatus.HELD:
        raise ReferralError("not_held", "Only a held referral can be reviewed.")
    if decision == "release":
        referral.status = ReferralStatus.PENDING
        referral.flags = [*referral.flags, "released_by_staff"]
    elif decision == "reject":
        referral.status = ReferralStatus.REJECTED
    else:
        raise ReferralError("bad_decision", "Decision must be release or reject.")
    referral.save(update_fields=["status", "flags", "updated_at"])
    return referral
