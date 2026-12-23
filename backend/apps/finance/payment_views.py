"""
Payment and escrow endpoints (spec 06): Paymob callback, payment status, milestone steps,
refunds, payout destinations. Business rules live in the service modules; these views only check
who is asking and map errors.

Every milestone and payment lookup goes through a queryset scoped to the user, so an id that is
not theirs answers 404 and cannot be probed.
"""

from __future__ import annotations

import json
import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts import step_up
from apps.accounts.permissions import StepUpRequired
from apps.core.authz import can_accept_milestone, visible_projects
from apps.engine import runner

from . import commerce, funding, mpgs, paymob, refunds, webhooks
from .models import MilestoneRefundAgreement, PaymentIntent, PayoutDestination

logger = logging.getLogger(__name__)


def _govern_org_funding(user, ms) -> None:
    """Organization policies and budgets (Spec 11 req 4). Runs before any money moves.

    A milestone that already has an open payment was checked when that payment started, so a
    retry of the same call is not asked for approval a second time."""
    from apps.organizations import business

    from .models import OPEN_INTENT_STATUSES

    if ms.project.organization_id is None:
        return
    if PaymentIntent.objects.filter(
        milestone_uuid=ms.uuid, status__in=OPEN_INTENT_STATUSES
    ).exists():
        return
    business.enforce_funding(user, ms.project, ms.amount, ms.currency, str(ms.uuid))


def _milestone_for(user, milestone_id):
    """A milestone in a project the user can see, or 404."""
    from apps.engagement.models import Milestone

    try:
        ms = (
            Milestone.objects.filter(project__in=visible_projects(user), uuid=milestone_id)
            .select_related("project", "project__provider")
            .first()
        )
    except (ValueError, DjangoValidationError):
        ms = None
    if ms is None:
        raise NotFound("Milestone not found.")
    return ms


# ── Paymob callback ──────────────────────────────────────────────────────────
@extend_schema(
    tags=["finance"], request=None, responses={200: OpenApiResponse(description="Callback ack")}
)
class PaymobWebhookView(APIView):
    """Paymob "transaction processed" callback. The HMAC (query parameter `hmac`) is checked
    before anything in the body is used. A good callback is stored once and applied by the
    `payment.process_webhook` engine on the critical queue."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        gateway = paymob.PaymobGateway()
        if not gateway.hmac_secret:
            return Response({"received": False}, status=503)  # never trust an unsigned body
        try:
            body = json.loads(request.body or b"{}")
        except ValueError:
            return Response({"received": False}, status=400)
        obj = body.get("obj") if isinstance(body, dict) else None
        if not isinstance(obj, dict) or not gateway.verify_callback(
            obj, request.query_params.get("hmac", "")
        ):
            return Response({"received": False}, status=401)
        with transaction.atomic():
            row, created = webhooks.store_paymob_callback(obj, verified=True)
            if created:
                runner.enqueue("payment.process_webhook", {"event_uuid": str(row.uuid)})
        return Response({"received": True, "duplicate": not created})


# ── MPGS notification and return-page confirmation ──────────────────────────
@extend_schema(
    tags=["finance"], request=None, responses={200: OpenApiResponse(description="Notification ack")}
)
class MpgsWebhookView(APIView):
    """MPGS webhook notification. `X-Notification-Secret` is checked in constant time before the
    body is read. A good notification is stored once by `X-Notification-ID` and answered at
    once; the `payment.process_mpgs_event` engine (queue `critical`) then runs Retrieve Order
    and settles. The notification itself never settles anything."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        gateway = mpgs.MpgsGateway()
        if not gateway.notification_secret:
            return Response({"received": False}, status=503)  # never trust an unsigned body
        if not gateway.verify_webhook(request.headers):
            return Response({"received": False}, status=401)
        notification_id = (request.headers.get("X-Notification-ID") or "").strip()
        try:
            body = json.loads(request.body or b"{}")
        except ValueError:
            body = None
        if not notification_id or not isinstance(body, dict):
            return Response({"received": False}, status=400)
        with transaction.atomic():
            row, created = webhooks.store_mpgs_notification(notification_id, body)
            if created:
                runner.enqueue("payment.process_mpgs_event", {"event_uuid": str(row.uuid)})
        return Response({"received": True, "duplicate": not created})


@extend_schema(
    tags=["finance"], request=None, responses={200: OpenApiResponse(description="Payment status")}
)
class MpgsConfirmView(APIView):
    """The return page sends the `resultIndicator` the gateway put in the return address. It must
    equal the stored success indicator (constant time), and then a server-side Retrieve Order
    must show the full amount captured before anything settles. Only the buyer may call it."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    def post(self, request, intent_id):
        from .funding import PaymentProviderUnavailable

        try:
            intent = PaymentIntent.objects.filter(uuid=intent_id, user=request.user).first()
        except (ValueError, DjangoValidationError):
            intent = None
        if intent is None or intent.gateway != "mpgs":
            raise NotFound("Payment not found.")
        gateway = mpgs.MpgsGateway()
        indicator = (request.data or {}).get("resultIndicator")
        if not gateway.indicator_matches(intent, indicator):
            raise ValidationError({"resultIndicator": "This does not match the payment."})
        try:
            order = gateway.retrieve_order(intent)
        except mpgs.MpgsOrderNotFound:
            order = {}
        except mpgs.MpgsError as exc:
            logger.warning("mpgs confirm lookup failed for %s: %s", intent.reference, exc)
            raise PaymentProviderUnavailable() from None
        outcome = mpgs.apply_order(intent, order)
        intent.refresh_from_db()
        return Response({"intentId": str(intent.uuid), "status": intent.status, "outcome": outcome})


# ── Payment status (the return page polls this) ──────────────────────────────
@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Payment status")})
class PaymentIntentStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, intent_id):
        try:
            intent = PaymentIntent.objects.filter(uuid=intent_id, user=request.user).first()
        except (ValueError, DjangoValidationError):
            intent = None
        if intent is None:
            raise NotFound("Payment not found.")
        return Response(
            {
                "intentId": str(intent.uuid),
                "status": intent.status,
                "reference": intent.reference,
                "amount": str(intent.amount),
                "currency": intent.currency,
                "milestoneId": str(intent.milestone_uuid or ""),
            }
        )


# ── Milestone steps ──────────────────────────────────────────────────────────
@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="Fund")})
class MilestoneFundView(APIView):
    """Fund one milestone. The amount is the milestone's own; the request carries none."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    def post(self, request):
        data = request.data or {}
        ms = _milestone_for(request.user, data.get("milestoneId"))
        if not can_accept_milestone(request.user, ms.project):
            raise PermissionDenied("Only the client can fund this milestone.")
        _govern_org_funding(request.user, ms)
        billing = funding.billing_from(request.user, data)
        result = funding.fund_milestone(
            ms, request.user, method=str(data.get("method") or "card"), billing=billing
        )
        if result["status"] == "failed":
            raise commerce.PaymentFailed()
        return Response(result)


class _MilestoneStepView(APIView):
    permission_classes = [IsAuthenticated]

    def _milestone(self, request):
        return _milestone_for(request.user, (request.data or {}).get("milestoneId"))


@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="ok")})
class MilestoneSubmitView(_MilestoneStepView):
    def post(self, request):
        from apps.engagement import milestones

        ms = self._milestone(request)
        if not milestones.can_deliver(request.user, ms.project):
            raise PermissionDenied("Only the provider can submit this milestone.")
        ms = milestones.submit_milestone(ms, request.user)
        return Response(
            {"milestoneId": str(ms.uuid), "autoReleaseAt": ms.auto_release_at.isoformat()}
        )


@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="ok")})
class MilestoneRequestChangesView(_MilestoneStepView):
    def post(self, request):
        from apps.engagement import milestones

        ms = self._milestone(request)
        if not can_accept_milestone(request.user, ms.project):
            raise PermissionDenied("Only the client can ask for changes.")
        ms = milestones.request_changes(ms, request.user)
        return Response({"milestoneId": str(ms.uuid), "state": ms.state})


@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="ok")})
class MilestoneCancelView(_MilestoneStepView):
    """Cancel a funded milestone that work has not started on: full refund."""

    def post(self, request):
        ms = self._milestone(request)
        refunds.cancel_before_start(ms, request.user)
        return Response({"milestoneId": str(ms.uuid), "status": "refunded"})


@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="ok")})
class MilestoneWarrantyReleaseView(_MilestoneStepView):
    """The client releases a warranty hold early."""

    def post(self, request):
        from . import escrow

        ms = self._milestone(request)
        if not can_accept_milestone(request.user, ms.project):
            raise PermissionDenied("Only the client can release a warranty hold.")
        return Response({"released": escrow.release_warranty_now(ms)})


@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="ok")})
class MilestoneRefundProposeView(_MilestoneStepView):
    def post(self, request):
        ms = self._milestone(request)
        try:
            agreement = refunds.propose_partial_refund(
                ms, request.user, (request.data or {}).get("amount")
            )
        except ArithmeticError:
            raise ValidationError({"amount": "Enter a valid amount."}) from None
        return Response({"agreementId": str(agreement.uuid)})


@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="ok")})
class MilestoneRefundAgreeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, agreement_id):
        from apps.engagement.models import Milestone

        try:
            agreement = MilestoneRefundAgreement.objects.filter(uuid=agreement_id).first()
        except (ValueError, DjangoValidationError):
            agreement = None
        ms = (
            Milestone.objects.filter(
                uuid=agreement.milestone_uuid, project__in=visible_projects(request.user)
            ).first()
            if agreement
            else None
        )
        if ms is None:
            raise NotFound("Refund proposal not found.")
        agreement = refunds.agree_partial_refund(agreement, request.user)
        return Response({"executed": agreement.executed_at is not None})


# ── Payout destinations (step-up needed to add) ──────────────────────────────
def _destination_shape(d: PayoutDestination, cooldown_until=None) -> dict:
    return {
        "id": str(d.uuid),
        "kind": d.kind,
        "label": d.label,
        "mask": d.display_mask,
        "active": d.is_active,
        "verified": d.verified,
        # Set while a change to this destination is waiting out its hold; the client shows it.
        "cooldownUntil": cooldown_until.isoformat() if cooldown_until else None,
    }


@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Destinations")})
class PayoutDestinationsView(APIView):
    """List my destinations, or add one. Adding needs a recent step-up. A new destination is
    not active: it goes through the cooling-off change in apps.finance.payout_safety."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    def get(self, request):
        from .models import PayoutDestinationChange

        rows = list(PayoutDestination.objects.filter(user=request.user))
        waiting = dict(
            PayoutDestinationChange.objects.filter(
                user=request.user, status__in=("cooldown", "pending"), new_destination__in=rows
            ).values_list("new_destination_id", "cooldown_until")
        )
        return Response({"results": [_destination_shape(d, waiting.get(d.pk)) for d in rows]})

    def post(self, request):
        from . import payout_safety

        if not step_up.is_verified(request.user, request.META.get(step_up.HEADER)):
            raise StepUpRequired()
        data = request.data or {}
        kind = str(data.get("kind") or "bank")
        if kind not in ("bank", "wallet"):
            raise ValidationError({"kind": "Use bank or wallet."})
        mask = str(data.get("mask") or "").strip()[:64]
        token = str(data.get("reference") or "").strip()[:255]
        if not mask or not token:
            raise ValidationError({"mask": "A masked number and a reference are required."})
        dest = PayoutDestination.objects.create(
            user=request.user,
            kind=kind,
            provider_token=token,
            display_mask=mask,
            label=str(data.get("label") or "")[:120],
            is_active=False,
            verified=False,
        )
        change = payout_safety.request_destination_change(
            request.user, dest, requested_ip=request.META.get("REMOTE_ADDR")
        )
        return Response(
            {**_destination_shape(dest), "cooldownUntil": change.cooldown_until.isoformat()},
            status=201,
        )


@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="ok")})
class PayoutDestinationConfirmView(APIView):
    """Apply a destination change once its cooling-off time has passed."""

    permission_classes = [IsAuthenticated]

    def post(self, request, destination_id):
        from . import payout_safety
        from .models import PayoutDestinationChange

        try:
            change = (
                PayoutDestinationChange.objects.filter(
                    user=request.user, new_destination__uuid=destination_id
                )
                .order_by("-created_at")
                .first()
            )
        except (ValueError, DjangoValidationError):
            change = None
        if change is None:
            raise NotFound("Destination not found.")
        if not step_up.is_verified(request.user, request.META.get(step_up.HEADER)):
            raise StepUpRequired()
        try:
            payout_safety.confirm_destination_change(change)
        except ValueError as exc:
            raise ValidationError(str(exc)) from None
        return Response({"confirmed": True})
