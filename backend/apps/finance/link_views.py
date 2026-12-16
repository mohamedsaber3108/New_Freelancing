"""
Payment links for clients who have no account (spec 06 task 11), invoices and statements
(task 10).

A link's amount and currency are set by the provider when it is created. The public page shows
them and the pay call accepts none. A link is paid once.
"""

from __future__ import annotations

import secrets
from datetime import date
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.pdf import PdfUnavailable

from . import commerce, funding, invoices
from .models import (
    FeeSchedule,
    Invoice,
    PaymentIntent,
    PaymentLink,
    PaymentLinkStatus,
    PaymentStatus,
)

MAX_LINK_AMOUNT = Decimal("1000000.00")


def _shape(link: PaymentLink) -> dict:
    return {
        "id": str(link.uuid),
        "token": link.token,
        "title": link.title,
        "description": link.description,
        "amount": str(link.amount),
        "currency": link.currency,
        "status": link.status,
        "expiresAt": link.expires_at.isoformat() if link.expires_at else None,
    }


def _usable(token: str) -> PaymentLink:
    link = PaymentLink.objects.filter(token=token).first()
    if link is None:
        raise NotFound("Payment link not found.")
    if (
        link.status == PaymentLinkStatus.ACTIVE
        and link.expires_at is not None
        and link.expires_at < timezone.now()
    ):
        link.status = PaymentLinkStatus.EXPIRED
        link.save(update_fields=["status", "updated_at"])
    return link


@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Payment links")})
class PaymentLinksView(APIView):
    """A provider's own links: list and create."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = PaymentLink.objects.filter(owner=request.user)
        return Response({"results": [_shape(link) for link in rows]})

    def post(self, request):
        return Response(_shape(create_link(request.user, request.data or {})), status=201)


def create_link(owner, data: dict) -> PaymentLink:
    """Validate the provider's input and make one payment link. Shared by the link endpoint and
    the off-platform invoice endpoint (spec 10 task 9), so both apply the same limits and fee."""
    try:
        amount = Decimal(str(data.get("amount"))).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValidationError({"amount": "Enter a valid amount."}) from None
    if amount <= 0 or amount > MAX_LINK_AMOUNT:
        raise ValidationError({"amount": "The amount is out of range."})
    title = str(data.get("title") or "").strip()[:200]
    if not title:
        raise ValidationError({"title": "A title is required."})
    schedule = FeeSchedule.active()
    return PaymentLink.objects.create(
        owner=owner,
        token=secrets.token_urlsafe(24),
        title=title,
        description=str(data.get("description") or "")[:500],
        amount=amount,
        currency=schedule.currency,
        client_email=str(data.get("clientEmail") or "")[:254],
        fee_pct=schedule.payment_link_fee_pct,
    )


@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Link")})
class PaymentLinkPublicView(APIView):
    """What the client sees before paying. Public: the unguessable token is the access."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, token):
        link = _usable(token)
        return Response({**_shape(link), "provider": link.owner.get_full_name() or "Provider"})


class PaymentLinkPayView(APIView):
    """Start the payment for a link. The body carries no amount. Public, throttled."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    @extend_schema(
        tags=["finance"], request=None, responses={200: OpenApiResponse(description="Checkout")}
    )
    def post(self, request, token):
        from django.db import transaction

        data = request.data or {}
        with transaction.atomic():
            link = PaymentLink.objects.select_for_update().filter(token=token).first()
            if link is None:
                raise NotFound("Payment link not found.")
            link = _usable(token)
            if link.status != PaymentLinkStatus.ACTIVE:
                raise LinkNotPayable()
            open_intent = link.payment_intents.filter(status=PaymentStatus.PROCESSING).first()
            if open_intent is None:
                open_intent = PaymentIntent.objects.create(
                    user=None,
                    reference=commerce._ref("PAY"),
                    method=str(data.get("method") or "card"),
                    amount=link.amount,
                    currency=link.currency,
                    status=PaymentStatus.PROCESSING,
                    payment_link=link,
                )
                billing = {
                    "first_name": str(data.get("firstName") or "")[:60],
                    "last_name": str(data.get("lastName") or "")[:60],
                    "email": str(data.get("email") or link.client_email)[:254],
                    "phone_number": funding.billing_from(None, data)["phone_number"],
                }
                open_intent = funding.charge(open_intent, billing)
                if open_intent.status == PaymentStatus.SUCCEEDED:
                    commerce.settle_intent(open_intent, PaymentStatus.SUCCEEDED)
            return Response(
                {
                    "intentId": str(open_intent.uuid),
                    "status": open_intent.status,
                    "checkout": commerce._checkout_info(open_intent),
                }
            )


class LinkNotPayable(APIException):
    status_code = 409
    default_detail = "This payment link can no longer be paid."
    default_code = "LINK_NOT_PAYABLE"


@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Link status")})
class PaymentLinkStatusView(APIView):
    """The client's return page polls this by intent id. Public: the intent id is a random UUID
    known only to the payer, and the answer is just the status."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, intent_id):
        try:
            intent = PaymentIntent.objects.filter(
                uuid=intent_id, payment_link__isnull=False
            ).first()
        except (ValueError, DjangoValidationError):
            intent = None
        if intent is None:
            raise NotFound("Payment not found.")
        return Response({"status": intent.status})


# ── Invoices and statements ──────────────────────────────────────────────────
@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Printable invoice")})
class InvoiceHtmlView(APIView):
    """Printable invoice for its recipient only. Save it as PDF from the browser."""

    permission_classes = [IsAuthenticated]

    def get(self, request, invoice_id):
        try:
            inv = Invoice.objects.filter(uuid=invoice_id, recipient_user=request.user).first()
        except (ValueError, DjangoValidationError):
            inv = None
        if inv is None:
            raise NotFound("Invoice not found.")
        lang = request.query_params.get("lang", "en")
        resp = HttpResponse(invoices.render_invoice_html(inv, lang), content_type="text/html")
        resp["Content-Security-Policy"] = (
            "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'"
        )
        return resp


@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Invoice PDF")})
class InvoicePdfView(APIView):
    """The invoice as a PDF, for its recipient only. ?lang=ar|en."""

    permission_classes = [IsAuthenticated]

    def get(self, request, invoice_id):
        inv = Invoice.objects.filter(uuid=invoice_id, recipient_user=request.user).first()
        if inv is None:
            raise NotFound("Invoice not found.")
        lang = request.query_params.get("lang", "en")
        try:
            data = invoices.invoice_pdf(inv, lang)
        except PdfUnavailable:
            raise APIException("PDF output is not available on this server.") from None
        resp = HttpResponse(data, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{inv.number}.pdf"'
        return resp


@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Statement PDF")})
class StatementPdfView(APIView):
    """Monthly statement as a PDF for the caller's own invoices."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()
        try:
            year = int(request.query_params.get("year", today.year))
            month = int(request.query_params.get("month", today.month))
            if not 1 <= month <= 12:
                raise ValueError
        except ValueError:
            raise ValidationError("year and month must be numbers.") from None
        try:
            data = invoices.statement_pdf(
                request.user, year, month, request.query_params.get("lang", "en")
            )
        except PdfUnavailable:
            raise APIException("PDF output is not available on this server.") from None
        resp = HttpResponse(data, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="statement-{year}-{month:02d}.pdf"'
        return resp


@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="CSV")})
class StatementCsvView(APIView):
    """Monthly statement (CSV) of the invoices issued to the caller."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()
        try:
            year = int(request.query_params.get("year", today.year))
            month = int(request.query_params.get("month", today.month))
            if not 1 <= month <= 12:
                raise ValueError
        except ValueError:
            raise ValidationError("year and month must be numbers.") from None
        resp = HttpResponse(
            invoices.statement_csv(request.user, year, month), content_type="text/csv"
        )
        resp["Content-Disposition"] = f'attachment; filename="statement-{year}-{month:02d}.csv"'
        return resp
