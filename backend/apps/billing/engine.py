"""
Billing engine: payout processing, recurring billing (subscriptions/retainers), dunning,
refunds/credits/coupons/compensation. Uses the finance ledger + gateway abstraction.

Payout flow (completes the M7 escrow lifecycle):
    On milestone acceptance, money moved client_funds(liability) -> provider_earnings(liability).
    Payout draws the earnings down: debit provider_earnings (reduce owed), credit escrow (asset
    leaves platform custody to the provider's bank). This finally reduces the escrow asset.
"""

from __future__ import annotations

import uuid as uuidlib
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction

from apps.core import audit
from apps.core.events import emit
from apps.finance import gateways, ledger
from apps.finance.models import AccountType, Payout

from .models import (
    BillingInvoiceRun,
    BillingStatus,
    Compensation,
    Coupon,
    PayoutBatch,
    Retainer,
    Subscription,
)

ZERO = Decimal("0.00")


def _ref(prefix: str) -> str:
    return f"{prefix}-{uuidlib.uuid4().hex[:8].upper()}"


def _next(current: date, interval: str) -> date:
    days = {"weekly": 7, "monthly": 30, "quarterly": 91, "annual": 365}.get(interval, 30)
    return (current or date.today()) + timedelta(days=days)


# ── Payout engine ──────────────────────────────────────────────────────────────
@transaction.atomic
def process_payout(provider, *, currency="USD") -> Payout | None:
    """
    Pay out a provider's eligible earnings. Draws down escrow asset + records a Payout.
    Returns None when there is nothing to pay out.
    """
    provider_user = provider.owner_user
    if not provider_user:
        return None
    earnings_acct = ledger.get_account(
        "provider_earnings", AccountType.LIABILITY, user=provider_user, currency=currency
    )
    balance = earnings_acct.balance()
    if balance <= 0:
        return None

    escrow = ledger.get_account("escrow", AccountType.ASSET, currency=currency)
    reference = _ref("PO")
    # Debit provider_earnings (settle the liability), credit escrow (asset leaves custody).
    ledger.post(
        reference,
        [(earnings_acct, balance, ZERO), (escrow, ZERO, balance)],
        kind="payout",
        memo=f"Payout to {provider.name}",
    )

    payout = Payout.objects.create(
        provider_name=provider.name,
        reference=reference,
        amount=balance,
        currency=currency,
        method="bank",
        status="paid",
    )
    emit(
        "payout.processed",
        "provider",
        str(provider.uuid),
        {"amount": str(balance), "reference": reference},
    )
    audit.record("payout.processed", resource_type="provider", resource_id=str(provider.uuid))
    return payout


def provider_eligible_balance(provider, *, currency="USD") -> Decimal:
    provider_user = provider.owner_user
    if not provider_user:
        return ZERO
    return ledger.account_balance("provider_earnings", user=provider_user)


# ── Recurring billing ──────────────────────────────────────────────────────────
@transaction.atomic
def charge_subscription(sub: Subscription) -> BillingInvoiceRun:
    amount = sub.amount
    if sub.coupon_code:
        coupon = Coupon.objects.filter(code=sub.coupon_code, active=True).first()
        if coupon:
            amount = max(ZERO, amount - coupon.discount(amount))

    intent = _charge(sub.user, amount, sub.currency, memo=f"Subscription {sub.plan}")
    if intent.status == "succeeded":
        sub.status = BillingStatus.ACTIVE
        sub.dunning_attempts = 0
        sub.next_bill_at = _next(sub.next_bill_at or date.today(), sub.interval)
        sub.save(update_fields=["status", "dunning_attempts", "next_bill_at", "updated_at"])
        run = _run("subscription", sub.uuid, amount, sub.currency, "charged")
        emit("subscription.charged", "subscription", str(sub.uuid), {"amount": str(amount)})
    else:
        run = _dun_subscription(sub, amount)
    return run


@transaction.atomic
def charge_retainer(ret: Retainer) -> BillingInvoiceRun:
    amount = ret.monthly_amount
    if ret.overage_hours and ret.overage_rate:
        amount += Decimal(ret.overage_hours) * ret.overage_rate

    intent = _charge(ret.client_user, amount, ret.currency, memo=f"Retainer {ret.client_name}")
    if intent.status == "succeeded":
        ret.status = BillingStatus.ACTIVE
        ret.hours_used = 0  # reset cycle usage
        ret.next_bill_at = _next(ret.next_bill_at or date.today(), "monthly")
        ret.renews_at = ret.next_bill_at
        ret.save(update_fields=["status", "hours_used", "next_bill_at", "renews_at", "updated_at"])
        run = _run("retainer", ret.uuid, amount, ret.currency, "charged")
        emit("retainer.charged", "retainer", str(ret.uuid), {"amount": str(amount)})
        # Provider earns the retainer amount (credited to their earnings liability).
        if ret.provider and ret.provider.owner_user:
            earnings = ledger.get_account(
                "provider_earnings",
                AccountType.LIABILITY,
                user=ret.provider.owner_user,
                currency=ret.currency,
            )
            escrow = ledger.get_account("escrow", AccountType.ASSET, currency=ret.currency)
            ledger.post(
                _ref("RTN"),
                [(escrow, amount, ZERO), (earnings, ZERO, amount)],
                kind="retainer",
                memo="Retainer earnings",
            )
    else:
        run = _dun_retainer(ret, amount)
    return run


def _charge(user, amount, currency, *, memo=""):
    """Create + settle a PaymentIntent through the (mock) gateway."""
    from apps.finance.models import PaymentIntent, PaymentStatus

    intent = PaymentIntent.objects.create(
        user=user if (user and getattr(user, "is_authenticated", True)) else None,
        reference=_ref("SUB"),
        method="card",
        amount=amount,
        currency=currency,
        status=PaymentStatus.PROCESSING,
    )
    return gateways.get_gateway(gateways.configured_provider(currency)).charge(intent)


def _run(subject_type, subject_id, amount, currency, status, detail=""):
    return BillingInvoiceRun.objects.create(
        subject_type=subject_type,
        subject_id=str(subject_id),
        reference=_ref("BR"),
        amount=amount,
        currency=currency,
        status=status,
        detail=detail,
    )


def _dun_subscription(sub, amount):
    sub.dunning_attempts += 1
    sub.status = BillingStatus.PAST_DUE if sub.dunning_attempts < 3 else BillingStatus.CANCELLED
    sub.save(update_fields=["dunning_attempts", "status", "updated_at"])
    emit(
        "subscription.dunning",
        "subscription",
        str(sub.uuid),
        {"attempt": sub.dunning_attempts, "status": sub.status},
    )
    return _run(
        "subscription", sub.uuid, amount, sub.currency, "dunning", f"attempt {sub.dunning_attempts}"
    )


def _dun_retainer(ret, amount):
    ret.status = BillingStatus.PAST_DUE
    ret.save(update_fields=["status", "updated_at"])
    return _run("retainer", ret.uuid, amount, ret.currency, "dunning")


def run_billing_cycle(today: date | None = None) -> dict:
    """Bill all due subscriptions + retainers. Called by the Celery beat task (and tests)."""
    today = today or date.today()
    subs = Subscription.objects.filter(
        status__in=[BillingStatus.ACTIVE, BillingStatus.PAST_DUE], next_bill_at__lte=today
    )
    rets = Retainer.objects.filter(
        status__in=[BillingStatus.ACTIVE, BillingStatus.PAST_DUE], next_bill_at__lte=today
    )
    charged = 0
    for sub in subs:
        charge_subscription(sub)
        charged += 1
    for ret in rets:
        charge_retainer(ret)
        charged += 1
    return {"charged": charged, "subscriptions": subs.count(), "retainers": rets.count()}


def process_all_payouts(*, currency="USD") -> PayoutBatch:
    """Process payouts for every provider with an eligible balance.

    With PAYOUT_REQUIRE_APPROVAL on, only draft a batch for a checker to approve (spec 06 task 7).
    """
    from django.conf import settings

    from apps.talent.models import Provider

    if getattr(settings, "PAYOUT_REQUIRE_APPROVAL", False):
        from .batches import build_batch

        return build_batch(currency=getattr(settings, "BASE_CURRENCY", "EGP"))[0]

    total = ZERO
    count = 0
    for provider in Provider.objects.all():
        payout = process_payout(provider, currency=currency)
        if payout:
            total += payout.amount
            count += 1
    return PayoutBatch.objects.create(
        reference=_ref("BATCH"),
        currency=currency,
        total_amount=total,
        item_count=count,
        status="processed",
    )


# ── Refund / credit / coupon / compensation ─────────────────────────────────────
@transaction.atomic
def issue_compensation(
    user, *, amount: Decimal, currency="USD", kind="credit", reason=""
) -> Compensation:
    comp = Compensation.objects.create(
        user=user if (user and getattr(user, "is_authenticated", True)) else None,
        reference=_ref("CMP"),
        kind=kind,
        amount=amount,
        currency=currency,
        reason=reason,
    )
    # Credit the user's wallet credits (via a Credit record in finance).
    from apps.finance.models import Credit

    Credit.objects.create(
        user=comp.user,
        reference=comp.reference,
        description=reason or "Service compensation",
        amount=amount,
        currency=currency,
        status="available",
    )
    emit(
        "compensation.issued",
        "user",
        str(getattr(user, "id", "")),
        {"amount": str(amount), "kind": kind},
    )
    return comp


def apply_coupon(code: str, amount: Decimal) -> tuple[Decimal, Coupon | None]:
    coupon = Coupon.objects.filter(code=code, active=True).first()
    if not coupon:
        return (ZERO, None)
    if coupon.max_redemptions and coupon.redemptions >= coupon.max_redemptions:
        return (ZERO, None)
    return (coupon.discount(amount), coupon)
