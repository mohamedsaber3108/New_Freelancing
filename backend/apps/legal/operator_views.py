"""
Privacy / legal OPERATOR APIs (Phase 15).

Secure DRF endpoints for compliance operators to drive workflows that previously existed only in
Django admin / service calls: privacy-request transitions, processor review/lifecycle, transfer
assessment decisions, and breach-incident transitions. All are gated by `IsPrivacyAdmin`
(`compliance.manage`), validate allowed transitions server-side, write audit records (via the
services), and are NOT reachable by ordinary users.

House style: APIView + extend_schema + envelope-friendly Response. These wrap the existing
`services` / `governance` logic — no business rules are duplicated here.
"""

from __future__ import annotations

from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers as drf
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.staff_actions import sensitive

from . import governance, services
from .models import BreachIncident, DataTransfer, PrivacyRequest, Processor, TransferAssessment
from .permissions import IsPrivacyAdmin
from .serializers import PrivacyRequestSerializer


def _actor(request) -> str:
    user = getattr(request, "user", None)
    return str(getattr(user, "uuid", "") or getattr(user, "pk", "") or "operator")


# ── Serializers (read) ───────────────────────────────────────────────────────
class ProcessorSerializer(drf.ModelSerializer):
    class Meta:
        model = Processor
        fields = [
            "uuid",
            "legal_name",
            "service_name",
            "category",
            "role",
            "status",
            "security_review_status",
            "privacy_review_status",
            "transfer_review_status",
            "public_disclosure",
        ]


class TransferSerializer(drf.ModelSerializer):
    class Meta:
        model = DataTransfer
        fields = [
            "uuid",
            "origin_country",
            "destination_country",
            "sensitive_data",
            "safeguard_type",
            "status",
        ]


class BreachSerializer(drf.ModelSerializer):
    class Meta:
        model = BreachIncident
        fields = [
            "uuid",
            "status",
            "risk",
            "affected_subjects_estimate",
            "regulator_notification_due_at",
            "subject_notification_due_at",
            "deadline_review_required",
        ]


# ── Privacy requests ─────────────────────────────────────────────────────────
@extend_schema(tags=["legal-operator"], responses={200: OpenApiResponse(description="Requests")})
class OperatorPrivacyRequestsView(APIView):
    permission_classes = [IsPrivacyAdmin]

    def get(self, request):
        qs = PrivacyRequest.objects.all().order_by("-created_at")[:200]
        data = PrivacyRequestSerializer(qs, many=True).data
        return Response({"count": len(data), "results": data})


@extend_schema(tags=["legal-operator"])
class OperatorPrivacyRequestTransitionView(APIView):
    permission_classes = [IsPrivacyAdmin]

    @sensitive(
        "compliance.manage",
        action="staff.legal.privacy_request.transition",
        resource_type="privacy_request",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, request_id: str):
        pr = PrivacyRequest.objects.filter(uuid=request_id).first()
        if not pr:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        to_status = (request.data or {}).get("status", "")
        note = (request.data or {}).get("note", "")
        try:
            services.transition_privacy_request(pr, to_status, actor=_actor(request), note=note)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(PrivacyRequestSerializer(pr).data)


# ── Processors ───────────────────────────────────────────────────────────────
@extend_schema(tags=["legal-operator"])
class OperatorProcessorsView(APIView):
    permission_classes = [IsPrivacyAdmin]

    def get(self, request):
        qs = Processor.objects.all()
        data = ProcessorSerializer(qs, many=True).data
        return Response({"count": len(data), "results": data})


@extend_schema(tags=["legal-operator"])
class OperatorProcessorActionView(APIView):
    """POST an action: submit_security | approve_security | approve_privacy | approve_transfer |
    approve_contract | activate | suspend | terminate."""

    permission_classes = [IsPrivacyAdmin]

    _ACTIONS = {
        "submit_security": governance.submit_for_security_review,
        "approve_security": governance.approve_security_review,
        "approve_privacy": governance.approve_privacy_review,
        "approve_transfer": governance.approve_transfer_review,
        "approve_contract": governance.approve_contract_review,
        "activate": governance.activate_processor,
        "suspend": governance.suspend_processor,
        "terminate": governance.terminate_processor,
    }

    @sensitive(
        "compliance.manage",
        action="staff.legal.processor.action",
        resource_type="processor",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, processor_id: str, action: str):
        p = Processor.objects.filter(uuid=processor_id).first()
        if not p:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        fn = self._ACTIONS.get(action)
        if not fn:
            return Response({"detail": "Unknown action."}, status=status.HTTP_400_BAD_REQUEST)
        kwargs = {"actor": _actor(request)}
        if action in ("suspend", "terminate"):
            kwargs["reason"] = (request.data or {}).get("reason", "")
        try:
            fn(p, **kwargs)
        except Exception as exc:  # noqa: BLE001 - surface governance guard errors as 400
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        p.refresh_from_db()
        return Response(ProcessorSerializer(p).data)


# ── Transfer governance ──────────────────────────────────────────────────────
@extend_schema(tags=["legal-operator"])
class OperatorTransferAssessmentView(APIView):
    """POST approve/reject a transfer assessment."""

    permission_classes = [IsPrivacyAdmin]

    @sensitive(
        "compliance.manage",
        action="staff.legal.transfer_assessment.decide",
        resource_type="transfer_assessment",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, assessment_id: str, decision: str):
        assessment = TransferAssessment.objects.filter(uuid=assessment_id).first()
        if not assessment:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            if decision == "approve":
                governance.approve_assessment(assessment, actor=_actor(request))
            elif decision == "reject":
                reason = (request.data or {}).get("reason", "")
                governance.reject_assessment(assessment, actor=_actor(request), reason=reason)
            else:
                return Response({"detail": "Unknown decision."}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:  # noqa: BLE001
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        assessment.refresh_from_db()
        return Response({"uuid": str(assessment.uuid), "status": assessment.status})


# ── Breach governance ────────────────────────────────────────────────────────
@extend_schema(tags=["legal-operator"])
class OperatorBreachTransitionView(APIView):
    permission_classes = [IsPrivacyAdmin]

    def get(self, request):
        qs = BreachIncident.objects.all().order_by("-created_at")[:100]
        data = BreachSerializer(qs, many=True).data
        return Response({"count": len(data), "results": data})

    @sensitive(
        "compliance.manage",
        action="staff.legal.breach.transition",
        resource_type="breach_incident",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, incident_id: str):
        incident = BreachIncident.objects.filter(uuid=incident_id).first()
        if not incident:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        to_status = (request.data or {}).get("status", "")
        note = (request.data or {}).get("note", "")
        try:
            governance.transition_breach(incident, to_status, actor=_actor(request), note=note)
        except Exception as exc:  # noqa: BLE001
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        incident.refresh_from_db()
        return Response(BreachSerializer(incident).data)
