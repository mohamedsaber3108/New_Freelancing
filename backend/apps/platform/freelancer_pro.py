"""
Freelancer Pro purchase and the custom profile URL (Spec 10 task 10, Req 5.1).

Pro is a `billing.Subscription` with plan `freelancer_pro`, charged by the existing billing engine
(`apps.billing.engine.charge_subscription`), so a failed charge, dunning and renewal work the same
as for any other subscription. Everything stays OFF until the owner sets FREELANCER_PRO_ENABLED
and saves a price in `FreelancerPlanPrice`: no price is invented here.

* subscribe: needs the feature on and an active price for the interval. The first charge runs now.
  If it fails nothing is kept and the user gets a clear error.
* cancel: the subscription becomes `ending`: paid until the next bill date, never billed again.
* profile URL: the `custom_profile_url` entitlement lets the provider pick a short public slug.

shortcut: an old profile address stops working after a rename (no redirect table). The page says
so before the user confirms.
"""

from __future__ import annotations

import re
from datetime import date

from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import APIException, NotFound, ValidationError

from apps.core import audit

from . import freelancer_entitlements as ent

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SLUG_MIN, SLUG_MAX = 3, 40
RESERVED = frozenset(
    "admin api app help support login register settings talent services solutions teams experts "
    "business enterprise client freelancer finance legal pricing about contact status blog "
    "usam www static assets".split()
)


class ProNotAvailable(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "PRO_NOT_AVAILABLE"
    default_detail = "Freelancer Pro is not available yet."


class PaymentFailed(APIException):
    status_code = status.HTTP_402_PAYMENT_REQUIRED
    default_code = "PAYMENT_FAILED"
    default_detail = "The payment did not go through. You were not charged for Pro."


def _live(user):
    from apps.billing.models import Subscription

    return Subscription.objects.filter(
        user=user, plan=ent.PRO_PLAN, status__in=ent._LIVE_STATUSES
    ).first()


@transaction.atomic
def subscribe(user, interval: str) -> dict:
    from apps.billing import engine
    from apps.billing.models import BillingStatus, Subscription

    from .models import FreelancerPlanPrice

    if not ent.pro_enabled():
        raise ProNotAvailable()
    price = FreelancerPlanPrice.objects.filter(
        plan=ent.PRO_PLAN, interval=interval, active=True, amount__isnull=False
    ).first()
    if price is None:
        raise ProNotAvailable("This plan has no price yet.")
    if _live(user):
        raise ValidationError({"interval": "You already have Freelancer Pro."})
    sub = Subscription.objects.create(
        user=user,
        plan=ent.PRO_PLAN,
        interval="annual" if interval == "annual" else "monthly",
        amount=price.amount,
        currency=price.currency,
        status=BillingStatus.ACTIVE,
        next_bill_at=date.today(),
    )
    engine.charge_subscription(sub)
    sub.refresh_from_db()
    if sub.status != BillingStatus.ACTIVE or sub.next_bill_at <= date.today():
        transaction.set_rollback(True)  # the first charge failed: keep nothing
        raise PaymentFailed()
    audit.record(
        "freelancer_pro.subscribed", resource_type="subscription", resource_id=str(sub.uuid),
        after={"interval": interval}, actor=user,
    )  # fmt: skip
    return ent.summary(user)


@transaction.atomic
def cancel(user) -> dict:
    from apps.billing.models import BillingStatus

    sub = _live(user)
    if sub is None:
        raise NotFound("You have no Freelancer Pro subscription.")
    sub.status = BillingStatus.ENDING
    sub.save(update_fields=["status", "updated_at"])
    audit.record(
        "freelancer_pro.cancelled", resource_type="subscription", resource_id=str(sub.uuid),
        actor=user,
    )  # fmt: skip
    return ent.summary(user)


def check_slug(slug: str, *, own_provider=None) -> str:
    from apps.talent.models import Provider

    slug = (slug or "").strip().lower()
    if not SLUG_MIN <= len(slug) <= SLUG_MAX or not SLUG_RE.match(slug):
        raise ValidationError(
            {"slug": f"Use {SLUG_MIN} to {SLUG_MAX} letters, digits and single hyphens."}
        )
    if slug in RESERVED:
        raise ValidationError({"slug": "This address is reserved."})
    taken = Provider.objects.filter(slug__iexact=slug)
    if own_provider is not None:
        taken = taken.exclude(pk=own_provider.pk)
    if taken.exists():
        raise ValidationError({"slug": "This address is taken."})
    return slug


@transaction.atomic
def set_profile_url(user, slug: str) -> dict:
    from apps.talent.models import Provider

    if not ent.has_entitlement(user, "custom_profile_url"):
        raise ProNotAvailable("A custom profile address comes with Freelancer Pro.")
    provider = (
        Provider.objects.select_for_update().filter(owner_user=user).order_by("created_at").first()
    )
    if provider is None:
        raise NotFound("You have no provider profile yet.")
    clean = check_slug(slug, own_provider=provider)
    before = provider.slug
    provider.slug = clean
    provider.save(update_fields=["slug", "updated_at"])
    audit.record(
        "freelancer_pro.profile_url", resource_type="provider", resource_id=str(provider.uuid),
        before={"slug": before}, after={"slug": clean}, actor=user,
    )  # fmt: skip
    return {"slug": clean, "previous": before}
