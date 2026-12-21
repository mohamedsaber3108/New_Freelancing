"""
Funding paths beyond the whole-order payment: one milestone at a time (spec 06 task 4) and
payment links (task 11). Both settle through `commerce.settle_intent`, which calls into here.
"""

from __future__ import annotations

import logging
import re
from datetime import date
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django_fsm import can_proceed
from rest_framework.exceptions import APIException, NotFound

from apps.core import audit
from apps.core.events import emit

from . import commerce, gateways, invoices, ledger
from .models import (
    OPEN_INTENT_STATUSES,
    Invoice,
    Order,
    OrderStatus,
    PaymentIntent,
    PaymentLink,
    PaymentLinkStatus,
    PaymentStatus,
)

logger = logging.getLogger(__name__)

_DEAD = (PaymentStatus.FAILED, PaymentStatus.REFUNDED, PaymentStatus.NEEDS_REVIEW)


class BillingPhoneRequired(APIException):
    status_code = 422
    default_detail = "Enter a mobile number to continue to payment."
    default_code = "BILLING_PHONE_REQUIRED"


class CurrencyNotSupported(APIException):
    status_code = 422
    default_detail = "This payment provider cannot take that currency yet. Nothing was charged."
    default_code = "PAYMENT_CURRENCY_NOT_SUPPORTED"


class PaymentProviderUnavailable(APIException):
    status_code = 503
    default_detail = "The payment provider is not available right now. Nothing was charged."
    default_code = "PAYMENT_PROVIDER_UNAVAILABLE"


def billing_from(user, payload: dict) -> dict:
    """Billing data for the provider checkout. Only the phone comes from the request."""
    phone = str((payload or {}).get("phone") or "").strip()
    return {
        "first_name": getattr(user, "first_name", "") or "",
        "last_name": getattr(user, "last_name", "") or "",
        "email": getattr(user, "email", "") or "",
        "phone_number": phone if re.fullmatch(r"\+?[0-9]{8,15}", phone) else "",
    }


def charge(intent: PaymentIntent, billing: dict) -> PaymentIntent:
    """Send the intent to the configured gateway. A provider failure never marks it paid."""
    from .paymob import PaymobBillingDataMissing, PaymobCurrencyNotEnabled, PaymobError

    gateway = gateways.get_gateway(gateways.configured_provider(intent.currency))
    try:
        if gateway.name == "paymob":
            return gateway.charge(intent, billing)
        return gateway.charge(intent)
    except PaymobBillingDataMissing:
        raise BillingPhoneRequired() from None
    except PaymobCurrencyNotEnabled as exc:
        raise CurrencyNotSupported(str(exc)) from None
    except PaymobError as exc:
        logger.warning("paymob charge failed: %s", exc)
        raise PaymentProviderUnavailable() from None


def result_for(order, intent: PaymentIntent) -> dict:
    if intent.status == PaymentStatus.SUCCEEDED:
        commerce.settle_intent(intent, PaymentStatus.SUCCEEDED)
        if order is not None:
            order.refresh_from_db()
            return commerce._funded_result(order, intent)
    if intent.status == PaymentStatus.FAILED:
        return {**commerce._processing_result(order, intent), "status": "failed", "nextStep": ""}
    return commerce._processing_result(order, intent)


# ── Per-milestone funding ────────────────────────────────────────────────────
def fund_first_milestone(order: Order, user, method: str, billing: dict) -> dict:
    """Create the project with unfunded milestones, then take the first payment. The order
    becomes FUNDED when that payment settles."""
    from apps.engagement.builders import create_project_from_order

    if not order.project_id:
        order.project_id = commerce._ref("PRJ")
        order.save(update_fields=["project_id", "updated_at"])
    project = create_project_from_order(
        order,
        provider_name=order.provider_name,
        engagement=order.engagement,
        user=user,
        project_reference=order.project_id,
        funded=False,
    )
    first = project.milestones.order_by("position").first()
    if first is None:
        raise NotFound("This order has no milestones to fund.")
    return fund_milestone(first, user, method=method, billing=billing, order=order)


@transaction.atomic
def fund_milestone(milestone, user, *, method: str = "card", billing=None, order=None) -> dict:
    """Pay for one milestone. The amount is the milestone's own server-side amount."""
    from apps.engagement.models import Milestone

    locked = (
        Milestone.objects.select_for_update(of=("self",))
        .select_related("project")
        .get(pk=milestone.pk)
    )
    if locked.payment != "unfunded":
        raise commerce.AlreadyFunded()
    open_intent = PaymentIntent.objects.filter(
        milestone_uuid=locked.uuid, status__in=OPEN_INTENT_STATUSES
    ).first()
    if open_intent is not None:
        return commerce._processing_result(order, open_intent)
    intent = PaymentIntent.objects.create(
        order=None,
        user=user if (user and user.is_authenticated) else None,
        reference=commerce._ref("PAY"),
        method=method,
        amount=locked.amount,
        currency=locked.currency,
        status=PaymentStatus.PROCESSING,
        milestone_uuid=locked.uuid,
    )
    return result_for(order or locked.project.order, charge(intent, billing or {}))


def settle_milestone_intent(intent: PaymentIntent) -> PaymentIntent:
    """A succeeded payment for one milestone: post escrow, fund the milestone, issue a receipt."""
    from apps.engagement.models import Milestone

    ms = (
        Milestone.objects.select_for_update(of=("self",))
        .select_related("project", "project__order")
        .filter(uuid=intent.milestone_uuid)
        .first()
    )
    if ms is None:
        commerce._flag_for_review(intent, "Payment succeeded but the milestone no longer exists.")
        return intent
    if intent.status in _DEAD:
        audit.record(
            "payment.settle_blocked",
            resource_type="payment_intent",
            resource_id=str(intent.uuid),
            after={"from": intent.status},
        )
        return intent
    if ms.payment != "unfunded" and intent.status == PaymentStatus.SUCCEEDED:
        return intent  # already settled
    if ms.payment != "unfunded" or intent.amount != ms.amount or intent.currency != ms.currency:
        commerce._flag_for_review(
            intent, f"Payment does not match milestone {ms.uuid} ({ms.payment})."
        )
        return intent
    if can_proceed(intent.succeed):
        intent.succeed()
        intent.save(update_fields=["status", "updated_at"])
    payer = intent.user or ms.project.client_user
    ledger.fund_escrow(
        intent.reference,
        payer_user=payer,
        amount=intent.amount,
        currency=intent.currency,
        memo=f"Escrow for milestone {ms.name}",
    )
    ms.fund()
    ms.save(update_fields=["state", "payment", "updated_at"])
    order = ms.project.order
    if order is not None and order.status == OrderStatus.PENDING:
        order.fund()
        order.save(update_fields=["status", "updated_at"])
    seq, number = invoices.next_number()
    Invoice.objects.create(
        number=number,
        sequence=seq,
        kind="order",
        order=order,
        recipient_user=payer,
        milestone_uuid=ms.uuid,
        client=(payer.email if payer is not None else "Client"),
        project=ms.project.name,
        amount=intent.amount,
        currency=intent.currency,
        issued_at=date.today(),
        due_at=date.today(),
        status="paid",
    )
    emit("milestone.funded", "milestone", str(ms.uuid), {"amount": str(intent.amount)})
    return intent


# ── Payment links ────────────────────────────────────────────────────────────
def settle_link_intent(intent: PaymentIntent) -> PaymentIntent:
    """A succeeded payment-link payment. A link is paid once; the money goes to the provider."""
    link = PaymentLink.objects.select_for_update().get(pk=intent.payment_link_id)
    if intent.status in _DEAD:
        return intent
    if link.status == PaymentLinkStatus.PAID:
        commerce._flag_for_review(intent, "Payment link was already paid by another payment.")
        return intent
    if intent.amount != link.amount or intent.currency != link.currency:
        commerce._flag_for_review(intent, "Payment does not match the payment link.")
        return intent
    if can_proceed(intent.succeed):
        intent.succeed()
        intent.save(update_fields=["status", "updated_at"])
    fee = (link.amount * link.fee_pct / Decimal("100")).quantize(Decimal("0.01"))
    ledger.post_link_payment(
        intent.reference,
        provider_user=link.owner,
        amount=link.amount,
        fee=fee,
        currency=link.currency,
    )
    link.status = PaymentLinkStatus.PAID
    link.paid_at = timezone.now()
    link.save(update_fields=["status", "paid_at", "updated_at"])
    link.invoices.filter(status="sent").update(status="paid", updated_at=timezone.now())
    emit("payment_link.paid", "payment_link", str(link.uuid), {"amount": str(link.amount)})
    return intent


# ── Consultation bookings (spec 11 task 5) ───────────────────────────────────
def pay_consultation(booking, user, billing: dict) -> PaymentIntent:
    """Take the upfront price of a booking through the configured gateway. The amount and
    currency come from the booking snapshot, never from the request. With the mock gateway
    the payment settles at once; a real provider settles it later through its webhook."""
    from apps.buying.models import BookingStatus

    with transaction.atomic():
        intent = (
            PaymentIntent.objects.select_for_update()
            .filter(consultation_ref=booking.reference, status=PaymentStatus.PROCESSING)
            .first()
        )
        if intent is None:
            if booking.status != BookingStatus.PENDING_PAYMENT:
                return PaymentIntent.objects.filter(consultation_ref=booking.reference).first()
            intent = PaymentIntent.objects.create(
                user=user,
                reference=commerce._ref("PAY"),
                amount=booking.price,
                currency=booking.currency,
                status=PaymentStatus.PROCESSING,
                consultation_ref=booking.reference,
            )
            intent = charge(intent, billing)
        if intent.status == PaymentStatus.SUCCEEDED:
            commerce.settle_intent(intent, PaymentStatus.SUCCEEDED)
        elif intent.status == PaymentStatus.FAILED:
            commerce.settle_intent(intent, PaymentStatus.FAILED)
        return intent


def settle_consultation_intent(intent: PaymentIntent) -> PaymentIntent:
    """A succeeded consultation payment: post it to the ledger and confirm the booking."""
    from apps.buying import services as buying
    from apps.buying.models import BookingStatus, ConsultationBooking

    booking = (
        ConsultationBooking.objects.select_for_update(of=("self",))
        .select_related("expert__provider")
        .filter(reference=intent.consultation_ref)
        .first()
    )
    if intent.status in _DEAD:
        return intent
    if booking is None or (booking.price, booking.currency) != (intent.amount, intent.currency):
        commerce._flag_for_review(intent, "Payment does not match the consultation booking.")
        return intent
    if booking.status not in (BookingStatus.PENDING_PAYMENT, BookingStatus.CONFIRMED):
        commerce._flag_for_review(intent, f"Consultation is {booking.status}; payment not applied.")
        return intent
    if can_proceed(intent.succeed):
        intent.succeed()
        intent.save(update_fields=["status", "updated_at"])
    ledger.post_consultation_payment(
        intent.reference,
        provider_user=booking.expert.provider.owner_user,
        amount=intent.amount,
        currency=intent.currency,
    )
    buying.confirm_paid(booking.pk)
    emit("consultation.paid", "consultation", booking.reference, {"amount": str(intent.amount)})
    return intent
