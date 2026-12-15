"""
Finance governance API: refund workflow + chargeback admin. State changes go THROUGH the
governance services (never a raw `PATCH status=...`). Refund management + chargeback actions
require the finance permission (reuses the legal app's permission gate pattern).
"""

from __future__ import annotations

from decimal import Decimal

from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import StepUpPermission
from apps.core.staff_actions import MakerCheckerError, sensitive
from apps.legal.permissions import IsFinancePolicyAdmin

from . import governance, maker_checker
from .models import Chargeback, RefundCase


def _refund_dict(c: RefundCase) -> dict:
    return {
        "uuid": str(c.uuid),
        "orderReference": c.order_reference,
        "engagementType": c.engagement_type,
        "amountRequested": str(c.amount_requested),
        "amountApproved": str(c.amount_approved),
        "currency": c.currency,
        "status": c.status,
        "createdAt": c.created_at.isoformat(),
    }


def _chargeback_dict(c: Chargeback) -> dict:
    return {
        "uuid": str(c.uuid),
        "paymentReference": c.payment_reference,
        "amount": str(c.amount),
        "currency": c.currency,
        "status": c.status,
        "reasonCode": c.reason_code,
        "createdAt": c.created_at.isoformat(),
    }


# ── Refunds ──────────────────────────────────────────────────────────────────
@extend_schema(tags=["finance"])
class RefundsView(APIView):
    """List own refund cases; create a new refund request."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = RefundCase.objects.filter(user=request.user)
        data = [_refund_dict(c) for c in rows]
        return Response({"count": len(data), "next": None, "previous": None, "results": data})

    @extend_schema(
        request=inline_serializer(
            name="CreateRefund",
            fields={
                "orderReference": drf.CharField(required=False),
                "engagementType": drf.CharField(required=False),
                "amountRequested": drf.DecimalField(max_digits=14, decimal_places=2),
                "currency": drf.CharField(required=False),
                "reason": drf.CharField(required=False),
            },
        ),
        responses={201: OpenApiResponse(description="Refund case created")},
    )
    def post(self, request):
        case = RefundCase.objects.create(
            user=request.user,
            order_reference=request.data.get("orderReference", ""),
            engagement_type=request.data.get("engagementType", "service"),
            amount_requested=Decimal(str(request.data.get("amountRequested", "0"))),
            currency=request.data.get("currency", "")
            or RefundCase._meta.get_field("currency").get_default(),
            reason=request.data.get("reason", ""),
            status="requested",
        )
        return Response(_refund_dict(case), status=status.HTTP_201_CREATED)


@extend_schema(tags=["finance"])
class RefundDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, refund_id: str):
        case = RefundCase.objects.filter(uuid=refund_id).first()
        if not case:
            return Response({"detail": "Not found."}, status=404)
        # Owner or finance admin may view.
        from apps.legal.permissions import IsFinancePolicyAdmin as _Fin

        if case.user_id != request.user.id and not _Fin().has_permission(request, self):
            return Response({"detail": "Forbidden."}, status=403)
        return Response(_refund_dict(case))


@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="ok")})
class RefundApproveView(APIView):
    """Approve a refund by evaluating it against its stored policy version (finance admin)."""

    permission_classes = [IsAuthenticated, IsFinancePolicyAdmin]

    @sensitive(
        "finance.manage",
        action="staff.finance.refund.evaluate",
        resource_type="refund_case",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, refund_id: str):
        case = RefundCase.objects.filter(uuid=refund_id).first()
        if not case:
            return Response({"detail": "Not found."}, status=404)
        before = {"status": case.status, "amountApproved": str(case.amount_approved)}
        engagement_state = request.data.get("engagementState", "in_progress")
        decision = governance.evaluate_refund(case, engagement_state)
        case.refresh_from_db()
        request.staff_action.change(
            resource_type="refund_case",
            resource_id=case.uuid,
            before=before,
            after={"status": case.status, "amountApproved": str(case.amount_approved)},
        )
        return Response({**_refund_dict(case), "decisionOutcome": decision.outcome})


@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="ok")})
class RefundRejectView(APIView):
    permission_classes = [IsAuthenticated, IsFinancePolicyAdmin]

    @sensitive(
        "finance.manage",
        action="staff.finance.refund.reject",
        resource_type="refund_case",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, refund_id: str):
        case = RefundCase.objects.filter(uuid=refund_id).first()
        if not case:
            return Response({"detail": "Not found."}, status=404)
        before = {"status": case.status}
        case.status = "rejected"
        case.save(update_fields=["status", "updated_at"])
        request.staff_action.change(
            resource_type="refund_case",
            resource_id=case.uuid,
            before=before,
            after={"status": case.status},
        )
        return Response(_refund_dict(case))


@extend_schema(tags=["finance"], request=None, responses={202: OpenApiResponse(description="ok")})
class RefundExecuteView(APIView):
    """Ask to execute an approved refund. Money moves only when a DIFFERENT staff user approves
    the request (POST /staff/finance/approvals/<uuid>/decision). Spec 12, maker/checker."""

    permission_classes = [IsAuthenticated, IsFinancePolicyAdmin, StepUpPermission]
    step_up_action = "refund.create"  # money leaves the platform: needs recent re-auth

    @sensitive("finance.manage", action="staff.finance.refund.request_execution")
    def post(self, request, refund_id: str):
        case = RefundCase.objects.filter(uuid=refund_id).first()
        if not case:
            return Response({"detail": "Not found."}, status=404)
        try:
            row = maker_checker.request_refund_execution(
                case, maker=request.user, reason=request.staff_action.reason
            )
        except MakerCheckerError as exc:
            return Response({"detail": str(exc)}, status=409)
        request.staff_action.change(
            resource_type="refund_case",
            resource_id=case.uuid,
            before={"status": case.status},
            after={"request": str(row.uuid), "approval": "pending"},
        )
        return Response(
            {**_refund_dict(case), "approvalRequest": str(row.uuid), "approval": "pending"},
            status=status.HTTP_202_ACCEPTED,
        )


# ── Chargebacks (finance admin) ───────────────────────────────────────────────
@extend_schema(tags=["finance"])
class ChargebacksView(APIView):
    permission_classes = [IsAuthenticated, IsFinancePolicyAdmin]

    def get(self, request):
        rows = Chargeback.objects.all()
        data = [_chargeback_dict(c) for c in rows]
        return Response({"count": len(data), "next": None, "previous": None, "results": data})


@extend_schema(tags=["finance"], request=None, responses={200: OpenApiResponse(description="ok")})
class ChargebackTransitionView(APIView):
    """Transition a chargeback through its validated state machine (finance admin)."""

    permission_classes = [IsAuthenticated, IsFinancePolicyAdmin]

    @sensitive(
        "finance.manage",
        action="staff.finance.chargeback.transition",
        resource_type="chargeback",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, chargeback_id: str, to_status: str):
        cb = Chargeback.objects.filter(uuid=chargeback_id).first()
        if not cb:
            return Response({"detail": "Not found."}, status=404)
        try:
            governance.transition_chargeback(
                cb,
                to_status,
                actor=str(request.user.uuid),
                note=request.data.get("note", ""),
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=409)
        cb.refresh_from_db()
        request.staff_action.change(
            resource_type="chargeback", resource_id=cb.uuid, after={"status": cb.status}
        )
        return Response(_chargeback_dict(cb))
