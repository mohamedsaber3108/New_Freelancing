"""
Commerce builders: contract summary, checkout summary, funding (escrow + gateway + order).

Turns an accepted DynamicQuote into a ContractSummary, then a CheckoutSummary, then funds it
(records a PaymentIntent, settles via the gateway, posts escrow to the ledger, creates the
Order + Invoice). Returns the exact frontend shapes.
"""

from __future__ import annotations

import uuid as uuidlib
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django_fsm import can_proceed
from rest_framework.exceptions import APIException, NotFound

from apps.core import audit

from . import gateways, ledger
from .models import (
    OPEN_INTENT_STATUSES,
    Contract,
    FeeSchedule,
    Invoice,
    Order,
    OrderStatus,
    PaymentIntent,
    PaymentStatus,
    Quote,
)

CENT = Decimal("0.01")


class AlreadyFunded(APIException):
    status_code = 409
    default_detail = "This checkout is already funded."
    default_code = "already_funded"


class PaymentFailed(APIException):
    status_code = 402
    default_detail = "The payment did not go through. Your order is unchanged."
    default_code = "payment_failed"


def _ref(prefix: str) -> str:
    return f"{prefix}-{uuidlib.uuid4().hex[:8].upper()}"


def _milestones_from_quote(quote_data: dict, blueprint: dict) -> list[dict]:
    """Distribute the quote total across blueprint milestones by payout %."""
    total = Decimal(str(quote_data.get("total", 0)))
    bp_milestones = (blueprint or {}).get("milestones") or []
    today = date.today()
    milestones = []
    if bp_milestones:
        week_cursor = 0
        for m in bp_milestones:
            pct = Decimal(str(m.get("payoutPct", 0))) / Decimal("100")
            amount = (total * pct).quantize(Decimal("0.01"))
            week_cursor += int(m.get("weeks", 2))
            milestones.append(
                {
                    "name": m.get("name", "Milestone"),
                    "amount": float(amount),
                    "due": (today + timedelta(weeks=week_cursor)).isoformat(),
                    "acceptance": m.get("acceptance", "Client acceptance required"),
                }
            )
    else:
        milestones.append(
            {
                "name": "Full delivery",
                "amount": float(total),
                "due": (today + timedelta(weeks=4)).isoformat(),
                "acceptance": "Client acceptance required",
            }
        )
    return milestones


def build_contract(payload: dict, user=None) -> dict:
    quote_data = payload.get("quote", {})
    blueprint = payload.get("blueprint", {})
    provider_name = payload.get("providerName", "Provider")
    engagement = payload.get("engagement", "Engagement")
    currency = quote_data.get("currency", "USD")
    total = Decimal(str(quote_data.get("total", 0)))
    milestones = _milestones_from_quote(quote_data, blueprint)
    scope = (blueprint or {}).get("scope") or ["Delivery per agreed brief"]
    deliverables = (blueprint or {}).get("deliverables") or ["Agreed deliverables"]

    quote_obj = None
    if quote_data.get("id"):
        quote_obj = Quote.objects.filter(uuid=quote_data["id"]).first()

    reference = _ref("CTR")
    contract = Contract.objects.create(
        quote=quote_obj,
        reference=reference,
        provider_name=provider_name,
        engagement=engagement,
        scope=scope,
        deliverables=deliverables,
        timeline=f"{quote_data.get('weeks', 0)} weeks",
        milestones=milestones,
        payment="Milestone-based, funds held in escrow until acceptance.",
        ip="Client owns all delivered IP upon final payment.",
        confidentiality="Mutual NDA applies for the engagement duration.",
        cancellation="Either party may cancel with 7 days notice; unspent escrow refunded.",
        acceptance="Deliverables accepted within 5 business days or on written approval.",
        change_policy="Scope changes handled via written change orders.",
        currency=currency,
        total=total,
        status="draft",
    )
    return _contract_shape(contract)


def _contract_shape(c: Contract) -> dict:
    return {
        "id": str(c.uuid),
        "reference": c.reference,
        "providerName": c.provider_name,
        "engagement": c.engagement,
        "scope": c.scope,
        "deliverables": c.deliverables,
        "timeline": c.timeline,
        "milestones": c.milestones,
        "payment": c.payment,
        "ip": c.ip,
        "confidentiality": c.confidentiality,
        "cancellation": c.cancellation,
        "acceptance": c.acceptance,
        "changePolicy": c.change_policy,
        "currency": c.currency,
        "total": float(c.total),
    }


FUNDING_METHODS = [
    {"id": "card", "label": "Credit / debit card", "detail": "Visa, Mastercard, Amex"},
    {"id": "bank", "label": "Bank transfer", "detail": "ACH / SEPA / local rails"},
    {"id": "wallet", "label": "USAM wallet", "detail": "Use available balance and credits"},
]


def build_checkout(payload: dict, user=None) -> dict:
    contract_data = payload.get("contract", {})
    quote_data = payload.get("quote", {})
    currency = quote_data.get("currency", "USD")

    # The fee follows the buyer's plan (spec 06 req 4), not the number the page sent. A quote that
    # carries no fee stays without one: the contract funding path sends none on purpose.
    subtotal = Decimal(str(quote_data.get("subtotal", 0)))
    platform_fee = Decimal(str(quote_data.get("platformFee", 0)))
    taxes = Decimal(str(quote_data.get("taxes", 0)))
    if platform_fee > 0:
        fs = FeeSchedule.for_user(user)
        platform_fee = (subtotal * fs.platform_fee_pct / 100).quantize(CENT, ROUND_HALF_UP)
        if taxes > 0:
            taxes = ((subtotal + platform_fee) * fs.tax_pct / 100).quantize(CENT, ROUND_HALF_UP)

    order = Order.objects.create(
        user=user if (user and user.is_authenticated) else None,
        contract=Contract.objects.filter(uuid=contract_data.get("id")).first(),
        quote=Quote.objects.filter(uuid=quote_data.get("id")).first(),
        provider_name=contract_data.get("providerName", "Provider"),
        engagement=contract_data.get("engagement", "Engagement"),
        scope_summary="; ".join((contract_data.get("scope") or [])[:3]),
        milestones=[
            {"name": m["name"], "amount": m["amount"], "due": m["due"]}
            for m in contract_data.get("milestones", [])
        ],
        currency=currency,
        subtotal=subtotal,
        platform_fee=platform_fee,
        taxes=taxes,
        total=subtotal + platform_fee + taxes,
        status=OrderStatus.PENDING,
        funding_mode="per_milestone" if payload.get("fundingMode") == "per_milestone" else "full",
    )
    return {
        "id": str(order.uuid),
        "providerName": order.provider_name,
        "engagement": order.engagement,
        "scopeSummary": order.scope_summary,
        "milestones": order.milestones,
        "currency": order.currency,
        "subtotal": float(order.subtotal),
        "platformFee": float(order.platform_fee),
        "taxes": float(order.taxes),
        "total": float(order.total),
        "paymentProtection": [
            "Funds held in escrow until you accept each milestone",
            "Dispute resolution with mediation support",
            "Verified providers and signed contracts",
        ],
        "refundPolicy": "Full refund of unspent escrow if you cancel before work begins.",
        "fundingMethods": FUNDING_METHODS,
    }


def _funded_result(order: Order, intent: PaymentIntent) -> dict:
    first_ms = order.milestones[0]["name"] if order.milestones else "Kickoff"
    return {
        "status": "funded",
        "projectId": order.project_id,
        "reference": intent.reference,
        "providerName": order.provider_name,
        "engagement": order.engagement,
        "fundedAmount": float(intent.amount),
        "currency": intent.currency,
        "startDate": (date.today() + timedelta(days=2)).isoformat(),
        "firstMilestone": first_ms,
        "nextStep": "Your provider has been notified and will confirm kickoff within 48 hours.",
    }


def _checkout_info(intent: PaymentIntent) -> dict | None:
    gateway = gateways.get_gateway(intent.gateway)
    info = getattr(gateway, "checkout_info", None)
    return info(intent) if info else None


def _processing_result(order: Order | None, intent: PaymentIntent) -> dict:
    return {
        "status": "processing",
        "intentId": str(intent.uuid),
        "checkout": _checkout_info(intent),
        "projectId": "",
        "reference": intent.reference,
        "providerName": order.provider_name if order else "",
        "engagement": order.engagement if order else "",
        "fundedAmount": 0.0,
        "currency": intent.currency,
        "startDate": "",
        "firstMilestone": "",
        "nextStep": "Your payment is being confirmed. The order is funded once it clears.",
    }


def _flag_for_review(intent: PaymentIntent, detail: str) -> None:
    """Park an intent for a human and open a reconciliation mismatch. Never settles."""
    from .models import ReconciliationMismatch, ReconciliationRun

    if can_proceed(intent.flag_review):
        intent.flag_review()
        intent.save(update_fields=["status", "updated_at"])
    run = ReconciliationRun.objects.create(
        provider=intent.gateway, status="completed", mismatches_found=1, note="payment event"
    )
    ReconciliationMismatch.objects.create(
        run=run,
        mismatch_type="status_mismatch",
        payment_reference=intent.reference,
        provider_reference=intent.gateway_ref,
        detail=detail[:255],
    )
    audit.record(
        "payment.needs_review",
        resource_type="payment_intent",
        resource_id=str(intent.uuid),
        after={"detail": detail[:255]},
    )


@transaction.atomic
def settle_intent(intent: PaymentIntent, status: str) -> PaymentIntent:
    """
    The only place an order becomes FUNDED. `status` is the gateway's verdict: SUCCEEDED or
    FAILED. On success: mark the intent, post escrow, mark the order FUNDED, issue a paid
    invoice, spawn the project. Safe to call twice. A FAILED, REFUNDED or NEEDS_REVIEW intent
    never becomes SUCCEEDED, and a failure never overwrites a success.
    """
    intent = PaymentIntent.objects.select_for_update().get(pk=intent.pk)
    order = Order.objects.select_for_update().get(pk=intent.order_id) if intent.order_id else None

    if status != PaymentStatus.SUCCEEDED:
        if can_proceed(intent.fail):
            intent.fail()
            intent.save(update_fields=["status", "updated_at"])
        return intent  # a failure never undoes a success

    from . import fx

    fx.record_for_intent(intent)  # keeps both amounts when the payment is not in EGP
    if intent.milestone_uuid is not None:
        from . import funding

        return funding.settle_milestone_intent(intent)
    if intent.payment_link_id is not None:
        from . import funding

        return funding.settle_link_intent(intent)
    if intent.consultation_ref:
        from . import funding

        return funding.settle_consultation_intent(intent)

    if order is not None and order.status == OrderStatus.FUNDED:
        return intent  # already settled
    if intent.status in (PaymentStatus.FAILED, PaymentStatus.REFUNDED, PaymentStatus.NEEDS_REVIEW):
        audit.record(
            "payment.settle_blocked",
            resource_type="payment_intent",
            resource_id=str(intent.uuid),
            after={"from": intent.status},
        )
        return intent
    if order is not None and order.status != OrderStatus.PENDING:
        _flag_for_review(intent, f"Payment succeeded but order is {order.status}.")
        return intent

    if can_proceed(intent.succeed):
        intent.succeed()
        intent.save(update_fields=["status", "updated_at"])
    if order is None:
        return intent

    payer = order.user or intent.user
    if payer is not None:
        ledger.fund_escrow(
            intent.reference,
            payer_user=payer,
            amount=intent.amount,
            currency=intent.currency,
            memo=f"Escrow for {order.engagement}",
        )
    project_id = _ref("PRJ")
    order.fund()
    order.project_id = project_id
    order.save(update_fields=["status", "project_id", "updated_at"])
    Invoice.objects.create(
        number=_ref("INV"),
        order=order,
        client=(payer.email if payer is not None else "Client"),
        project=order.engagement,
        amount=intent.amount,
        currency=intent.currency,
        issued_at=date.today(),
        due_at=date.today() + timedelta(days=7),
        status="paid",
    )
    # Spawn the delivery project workspace (hire -> fund -> project -> milestone).
    from apps.engagement.builders import create_project_from_order

    create_project_from_order(
        order,
        provider_name=order.provider_name,
        engagement=order.engagement,
        user=payer,
        project_reference=project_id,
    )
    return intent


@transaction.atomic
def fund_order(payload: dict, user=None) -> dict:
    from . import funding

    checkout_id = payload.get("checkoutId", "")
    method = payload.get("method", "card")
    try:
        order = Order.objects.select_for_update().filter(uuid=checkout_id).first()
    except (ValueError, ValidationError):
        order = None
    if order is None:
        raise NotFound("Checkout not found.")
    if order.user_id is not None and (user is None or order.user_id != getattr(user, "id", None)):
        # Same answer as a missing order, so ids cannot be probed.
        raise NotFound("Checkout not found.")
    if order.status == OrderStatus.FUNDED:
        raise AlreadyFunded()
    if order.user_id is None and user is not None and getattr(user, "is_authenticated", False):
        order.user = user
        order.save(update_fields=["user", "updated_at"])
    billing = funding.billing_from(user, payload)
    if order.funding_mode == "per_milestone":
        return funding.fund_first_milestone(order, user, method, billing)

    # One open intent per order: a repeated request returns it instead of charging again.
    open_intent = order.payment_intents.filter(status__in=OPEN_INTENT_STATUSES).first()
    if open_intent is not None:
        return _processing_result(order, open_intent)

    # The server price is the only price. The client amount and currency are ignored.
    intent = PaymentIntent.objects.create(
        order=order,
        user=user if (user and user.is_authenticated) else None,
        reference=_ref("PAY"),
        method=method,
        amount=order.total,
        currency=order.currency,
        status=PaymentStatus.PROCESSING,
    )
    # A failed intent stays on the order, which stays PENDING and can be retried. The view turns
    # "failed" into a 402 after this block commits, so the intent is kept.
    return funding.result_for(order, funding.charge(intent, billing))
