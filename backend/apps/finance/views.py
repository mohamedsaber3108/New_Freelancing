"""
Finance & commerce APIs matching the frontend engagementService (quote/contract/checkout/fund),
platformService (finance + finance rows) and freelancerService (invoices/earnings/pricing).
Money is Decimal internally; responses use {amount,currency} or formatted strings per contract.
"""

from __future__ import annotations

from datetime import date

from django.db import transaction
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core import audit
from apps.core.events import emit
from apps.engine import runner

from . import commerce, pricing, projections, webhooks
from .models import FeeSchedule


def _user(request):
    return request.user if getattr(request, "user", None) else None


# ── engagementService: quote / contract / checkout / fund ────────────────────
@extend_schema(
    tags=["finance"],
    request=inline_serializer(
        name="QuoteRequest",
        fields={
            "base": drf.FloatField(),
            "currency": drf.CharField(),
            "complexity": drf.FloatField(required=False),
            "rush": drf.BooleanField(required=False),
            "teamSize": drf.IntegerField(required=False),
            "weeks": drf.IntegerField(required=False),
            "taxable": drf.BooleanField(required=False),
        },
    ),
    responses={200: OpenApiResponse(description="DynamicQuote")},
)
class QuoteView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        return Response(
            pricing.build_quote(request.data or {}, fee_schedule=FeeSchedule.for_user(request.user))
        )


@extend_schema(
    tags=["finance"],
    request=inline_serializer(
        name="ContractRequest",
        fields={
            "quote": drf.DictField(),
            "providerName": drf.CharField(),
            "engagement": drf.CharField(),
            "blueprint": drf.DictField(),
        },
    ),
    responses={200: OpenApiResponse(description="ContractSummary")},
)
class ContractView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        result = commerce.build_contract(request.data or {}, user=_user(request))
        emit("contract.drafted", "contract", result["id"], {"total": result["total"]})
        return Response(result)


@extend_schema(
    tags=["finance"],
    request=inline_serializer(
        name="CheckoutRequest", fields={"contract": drf.DictField(), "quote": drf.DictField()}
    ),
    responses={200: OpenApiResponse(description="CheckoutSummary")},
)
class CheckoutView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    def post(self, request):
        result = commerce.build_checkout(request.data or {}, user=_user(request))
        emit("order.created", "order", result["id"], {"total": result["total"]})
        return Response(result)


@extend_schema(
    tags=["finance"],
    request=inline_serializer(
        name="FundRequest",
        fields={
            "checkoutId": drf.CharField(),
            "method": drf.CharField(),
            "providerName": drf.CharField(),
            "engagement": drf.CharField(),
            "amount": drf.FloatField(),
            "currency": drf.CharField(),
        },
    ),
    responses={200: OpenApiResponse(description="FundingResult")},
)
class FundView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    def post(self, request):
        result = commerce.fund_order(request.data or {}, user=_user(request))
        if result["status"] == "failed":
            raise commerce.PaymentFailed()
        if result["status"] == "funded":
            emit("order.funded", "order", result["reference"], {"amount": result["fundedAmount"]})
            audit.record("order.funded", resource_type="order", resource_id=result["projectId"])
        return Response(result)


# ── platformService: finance overview + rows ─────────────────────────────────
@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="FinanceOverview")})
class FinanceOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(projections.finance_overview(request.user))


_ROW_KINDS = {"invoices", "payments", "payouts", "refunds", "credits", "history"}


@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="FinanceRow list")})
class FinanceRowsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, kind):
        if kind not in _ROW_KINDS:
            raise NotFound("Unknown finance row kind.")
        rows = projections.finance_rows(kind, request.user)
        return Response({"count": len(rows), "next": None, "previous": None, "results": rows})


# ── freelancerService: invoices / earnings / pricing ─────────────────────────
@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Invoice list")})
class FreelancerInvoicesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = projections.freelancer_invoices(request.user)
        return Response({"count": len(rows), "next": None, "previous": None, "results": rows})

    @extend_schema(
        request=inline_serializer(
            name="OffPlatformInvoiceRequest",
            fields={
                "clientName": drf.CharField(),
                "clientEmail": drf.EmailField(required=False),
                "title": drf.CharField(),
                "description": drf.CharField(required=False),
                "amount": drf.DecimalField(max_digits=14, decimal_places=2),
                "dueDate": drf.DateField(required=False),
            },
        ),
        responses={201: OpenApiResponse(description="Invoice and its payment link")},
    )
    def post(self, request):
        """Invoice a client who is not on the platform. Makes a payment link for the amount (the
        same link the client pays on a public page, no account needed) and the invoice for it."""
        from . import invoices, link_views

        data = request.data or {}
        name = str(data.get("clientName") or "").strip()[:120]
        if not name:
            raise ValidationError({"clientName": "The client's name is required."})
        due = None
        if data.get("dueDate"):
            try:
                due = date.fromisoformat(str(data["dueDate"]))
            except ValueError:
                raise ValidationError({"dueDate": "Use a date like 2027-01-31."}) from None
        with transaction.atomic():
            link = link_views.create_link(request.user, data)
            inv = invoices.issue_offplatform_invoice(
                request.user, link, client_name=name, due_at=due
            )
        return Response(
            {"invoice": projections.invoice_full(inv), "link": link_views._shape(link)},
            status=201,
        )


@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Earnings")})
class FreelancerEarningsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(projections.earnings(request.user))


@extend_schema(
    tags=["finance"],
    request=inline_serializer(
        name="PricingRequest",
        fields={
            "base": drf.FloatField(required=False),
            "complexity": drf.FloatField(required=False),
            "urgency": drf.FloatField(required=False),
            "demand": drf.FloatField(required=False),
            "title": drf.CharField(required=False),
        },
    ),
    responses={200: OpenApiResponse(description="PricingIntelligence")},
)
class FreelancerPricingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        return Response(pricing.pricing_intelligence(request.data or {}))


# ── Stripe webhook (async settlement) ────────────────────────────────────────
from django.conf import settings  # noqa: E402


@extend_schema(
    tags=["finance"], request=None, responses={200: OpenApiResponse(description="Webhook ack")}
)
class StripeWebhookView(APIView):
    """
    Receives Stripe events and settles the matching PaymentIntent. Signature-verified when
    STRIPE_WEBHOOK_SECRET is set. Public endpoint (Stripe calls it), but no trust is placed in
    the body beyond the verified signature + our own PaymentIntent lookup.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        secret = getattr(settings, "STRIPE_WEBHOOK_SECRET", "") or ""
        payload = request.body
        event = None
        if secret:
            try:
                import stripe

                sig = request.META.get("HTTP_STRIPE_SIGNATURE", "")
                event = stripe.Webhook.construct_event(payload, sig, secret)
            except Exception:  # noqa: BLE001 - invalid signature / parse error
                return Response({"received": False}, status=400)
        elif getattr(settings, "STRIPE_WEBHOOK_ALLOW_UNSIGNED", False):
            event = request.data or {}
        else:
            # No signing secret: refuse, never trust an unsigned body.
            return Response({"received": False}, status=503)

        import json

        try:
            raw = json.loads(payload or b"{}")
        except ValueError:
            raw = None
        with transaction.atomic():
            row, created = webhooks.store_event(
                "stripe", event, verified=bool(secret), raw=raw if isinstance(raw, dict) else None
            )
            if created:
                runner.enqueue("payment.process_event", {"event_uuid": str(row.uuid)})
        return Response({"received": True, "duplicate": not created})
