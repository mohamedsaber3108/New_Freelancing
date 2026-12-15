"""
Commerce builders: contract summary, checkout summary, funding (escrow + gateway + order).

Turns an accepted DynamicQuote into a ContractSummary, then a CheckoutSummary, then funds it
(records a PaymentIntent, settles via the gateway, posts escrow to the ledger, creates the
Order + Invoice). Returns the exact frontend shapes.
"""

from __future__ import annotations

import uuid as uuidlib
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from rest_framework.exceptions import APIException, NotFound

from . import gateways, ledger
from .models import Contract, Invoice, Order, OrderStatus, PaymentIntent, PaymentStatus, Quote


class AlreadyFunded(APIException):
    status_code = 409
    default_detail = "This checkout is already funded."
    default_code = "already_funded"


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
        subtotal=Decimal(str(quote_data.get("subtotal", 0))),
        platform_fee=Decimal(str(quote_data.get("platformFee", 0))),
        taxes=Decimal(str(quote_data.get("taxes", 0))),
        total=Decimal(str(quote_data.get("total", 0))),
        status=OrderStatus.PENDING,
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


@transaction.atomic
def fund_order(payload: dict, user=None) -> dict:
    checkout_id = payload.get("checkoutId", "")
    method = payload.get("method", "card")
    provider_name = payload.get("providerName", "Provider")
    engagement = payload.get("engagement", "Engagement")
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
    # The server price is the only price. The client amount and currency are ignored.
    amount = order.total
    currency = order.currency
    reference = _ref("PAY")

    intent = PaymentIntent.objects.create(
        order=order,
        user=user if (user and user.is_authenticated) else None,
        reference=reference,
        method=method,
        amount=amount,
        currency=currency,
        status=PaymentStatus.PROCESSING,
    )
    gateways.get_gateway().charge(intent)

    # Post escrow to the ledger when we have an authenticated payer.
    if user and user.is_authenticated:
        ledger.fund_escrow(
            reference,
            payer_user=user,
            amount=amount,
            currency=currency,
            memo=f"Escrow for {engagement}",
        )

    project_id = _ref("PRJ")
    if order:
        order.status = OrderStatus.FUNDED
        order.project_id = project_id
        order.save(update_fields=["status", "project_id", "updated_at"])
        Invoice.objects.create(
            number=_ref("INV"),
            order=order,
            client=(user.email if user and user.is_authenticated else "Client"),
            project=engagement,
            amount=amount,
            currency=currency,
            issued_at=date.today(),
            due_at=date.today() + timedelta(days=7),
            status="paid",
        )
        # Spawn the delivery project workspace (hire -> fund -> project -> milestone).
        from apps.engagement.builders import create_project_from_order

        create_project_from_order(
            order,
            provider_name=provider_name,
            engagement=engagement,
            user=user,
            project_reference=project_id,
        )

    first_ms = order.milestones[0]["name"] if (order and order.milestones) else "Kickoff"
    start = date.today() + timedelta(days=2)
    return {
        "projectId": project_id,
        "reference": reference,
        "providerName": provider_name,
        "engagement": engagement,
        "fundedAmount": float(amount),
        "currency": currency,
        "startDate": start.isoformat(),
        "firstMilestone": first_ms,
        "nextStep": "Your provider has been notified and will confirm kickoff within 48 hours.",
    }
