"""
Freelancer Pro entitlements and the monthly proposal quota (Spec 10 tasks 6 and 10).

* Pro is a `billing.Subscription` with plan `freelancer_pro`. The whole feature is off until
  `FREELANCER_PRO_ENABLED` is set; while it is off nobody has an entitlement and no price shows.
* Prices are owner data (`FreelancerPlanPrice`). No row is seeded, so nothing is priced.
* The free monthly proposal limit is `FREELANCER_FREE_PROPOSALS_PER_MONTH` (spec default 30, 0
  means no limit). It is enforced only while FREELANCER_PRO_ENABLED is on, so turning Pro on is
  the one switch that starts both the limit and the way out of it. There are no paid
  per-proposal credits: a Pro subscription lifts the limit, nothing else does.
"""

from __future__ import annotations

from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException

PRO_PLAN = "freelancer_pro"
ENTITLEMENTS = (
    "unlimited_proposals",
    "ai_assistant_quota",
    "profile_boost",
    "advanced_analytics",
    "custom_profile_url",
)
_LIVE_STATUSES = ("active", "ending")  # `ending` = cancelled, paid until the period ends


class ProposalQuotaReached(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = "PROPOSAL_QUOTA_REACHED"
    default_detail = "You have used your free proposals for this month."


def pro_enabled() -> bool:
    return bool(getattr(settings, "FREELANCER_PRO_ENABLED", False))


def has_entitlement(user, name: str) -> bool:
    if not pro_enabled() or name not in ENTITLEMENTS or not getattr(user, "is_authenticated", 0):
        return False
    from apps.billing.models import Subscription

    return Subscription.objects.filter(user=user, plan=PRO_PLAN, status__in=_LIVE_STATUSES).exists()


def monthly_limit() -> int:
    """Free proposals per month. 0 = no limit. The limit only applies while Pro is on, because Pro
    is the only way to lift it: a limit nobody can buy out of would be a trap, not a plan."""
    if not pro_enabled():
        return 0
    return max(0, int(getattr(settings, "FREELANCER_FREE_PROPOSALS_PER_MONTH", 30) or 0))


def _month_start():
    now = timezone.now()
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def proposals_this_month(user) -> int:
    from apps.engagement.models import Proposal

    return Proposal.objects.filter(freelancer=user, sent_at__gte=_month_start()).count()


def proposal_quota(user) -> dict:
    limit = monthly_limit()
    unlimited = limit == 0 or has_entitlement(user, "unlimited_proposals")
    used = proposals_this_month(user)
    return {
        "unlimited": unlimited,
        "limit": None if unlimited else limit,
        "used": used,
        "remaining": None if unlimited else max(0, limit - used),
    }


def check_can_send(user) -> None:
    """Raise ProposalQuotaReached when the free limit is used up. Call before a proposal is sent."""
    if monthly_limit() == 0:
        return
    quota = proposal_quota(user)
    if not quota["unlimited"] and quota["remaining"] == 0:
        raise ProposalQuotaReached()


def pro_offer() -> dict:
    """What can be shown about Pro. Empty `prices` means the owner has not set any."""
    from .models import FreelancerPlanPrice

    if not pro_enabled():
        return {"enabled": False, "prices": []}
    rows = FreelancerPlanPrice.objects.filter(plan=PRO_PLAN, active=True, amount__isnull=False)
    return {
        "enabled": True,
        "prices": [
            {"interval": r.interval, "amount": str(r.amount), "currency": r.currency}
            for r in rows.order_by("interval")
        ],
    }


def summary(user) -> dict:
    return {
        "pro": {
            **pro_offer(),
            "active": has_entitlement(user, "profile_boost"),
            "entitlements": [e for e in ENTITLEMENTS if has_entitlement(user, e)],
        },
        "proposals": proposal_quota(user),
    }
