"""
Release maths: how a milestone's amount splits into provider net, platform fee, tax and warranty.

The client already paid the platform fee and tax inside the order total (`Order.platform_fee`,
`Order.taxes`, set by the quote from `FeeSchedule`). A milestone is a share of that total, so its
fee is the same share of the order's fee. This keeps one fee per order. Charging the provider a
second commission on top would bill the fee twice.

Fee by plan (spec 06 req 4): `FeeSchedule` plan rows "individual" (5%) and "business" (3%) are
seeded with the spec's own values, marked "from spec, owner may change". Quotes, checkout and
hourly billing read the buyer's plan through `FeeSchedule.for_user`; the order then carries the
fee, so release here only splits what the order already holds.
"""

from __future__ import annotations

from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from .models import ZERO, FeeSchedule

CENT = Decimal("0.01")


def _q(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def release_breakdown(milestone, gross: Decimal | None = None) -> dict:
    """Split `milestone.amount` (or `gross`, for a part-release). Returns gross, fee, tax,
    warranty and net as Decimals. A part-release has no rounding remainder and no warranty."""
    from apps.engagement.models import Milestone, MilestoneState

    part = gross is not None
    gross = Decimal(str(milestone.amount if gross is None else gross))
    project = milestone.project
    order = project.order if project.order_id else None
    fee = tax = ZERO
    if order is not None and order.total > ZERO:
        fee = _q(gross * order.platform_fee / order.total)
        tax = _q(gross * order.taxes / order.total)
        # The last milestone takes the rounding remainder, so the order's fee is exact.
        others = Milestone.objects.filter(project=project).exclude(pk=milestone.pk)
        if not part and not others.exclude(state=MilestoneState.RELEASED).exists():
            paid_fee = sum((m.platform_fee for m in others), ZERO)
            fee = max(ZERO, order.platform_fee - paid_fee)
    schedule = FeeSchedule.active()
    warranty = ZERO
    if schedule.warranty_percent > ZERO and not part:
        warranty = _q((gross - fee - tax) * schedule.warranty_percent / Decimal("100"))
    return {
        "gross": gross,
        "fee": fee,
        "tax": tax,
        "warranty": warranty,
        "net": gross - fee - tax - warranty,
        "warranty_days": schedule.warranty_days,
    }


def auto_release_delay() -> timedelta:
    return timedelta(days=FeeSchedule.active().auto_release_days)


def auto_release_deadline(from_time=None):
    return (from_time or timezone.now()) + auto_release_delay()
