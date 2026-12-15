"""
Staff endpoints for Spec 09: Dispute Desk writes, fraud review queue, vetting decisions.

Same rules as the other staff writes (see views.py): staff permission, MFA claim, a fresh step-up
for money or access changes, a reason, an audit row. The business rules live in apps.trust; a view
only parses the request and calls them.
"""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from apps.core.staff_actions import sensitive
from apps.trust import disputes, fraud, vetting
from apps.trust.models import FraudSignal, InterviewSession, RiskProfile, VettingCase

from .views import StaffReadViewSet, StaffWriteView


class _Refund(serializers.Serializer):
    refundAmount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=0)
    rationale = serializers.CharField(max_length=4000)


class _Approve(serializers.Serializer):
    approve = serializers.BooleanField()
    reason = serializers.CharField(max_length=500, allow_blank=True, required=False, default="")


class _Reason(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class _Review(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["confirm", "dismiss"])
    reason = serializers.CharField(max_length=500)


class _Decision(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["pass", "fail", "approve", "reject"])
    note = serializers.CharField(max_length=500, allow_blank=True, required=False, default="")


# ── disputes ──────────────────────────────────────────────────────────────────
class StaffDisputeMediationView(StaffWriteView):
    """POST /staff/disputes/<uuid>/mediation. Takes the dispute into mediation. No money moves,
    so no step-up."""

    permission_classes = StaffWriteView.permission_classes[:1]
    required_permission = "dispute.manage"

    @extend_schema(tags=["staff"], request=None, responses={200: OpenApiTypes.OBJECT})
    @sensitive(
        "dispute.manage", action="staff.disputes.mediation", reason_required=False, step_up=False
    )
    def post(self, request, uuid):
        d = disputes.start_mediation(request.user, uuid)
        return Response({"uuid": str(d.uuid), "status": d.status})


class StaffDisputeDecisionView(StaffWriteView):
    """POST /staff/disputes/<uuid>/decision {refundAmount, rationale}. The maker step."""

    required_permission = "dispute.decide"
    step_up_action = "dispute.decide"

    @extend_schema(tags=["staff"], request=_Refund, responses={200: OpenApiTypes.OBJECT})
    @sensitive(
        "dispute.decide", action="staff.disputes.decide", reason_required=False, step_up=True
    )
    def post(self, request, uuid):
        data = _Refund(data=request.data)
        data.is_valid(raise_exception=True)
        decision = disputes.propose_decision(
            request.user,
            uuid,
            data.validated_data["refundAmount"],
            data.validated_data["rationale"],
        )
        decision.refresh_from_db()
        decision.dispute.refresh_from_db()
        return Response(
            {
                "decision": str(decision.uuid),
                "status": decision.status,
                "dispute": decision.dispute.status,
            }
        )


class StaffDisputeApproveView(StaffWriteView):
    """POST /staff/disputes/<uuid>/approval {approve, reason}. The checker step: a different
    staff member than the one who proposed the decision."""

    required_permission = "dispute.decide"
    step_up_action = "dispute.decide"

    @extend_schema(tags=["staff"], request=_Approve, responses={200: OpenApiTypes.OBJECT})
    @sensitive(
        "dispute.decide", action="staff.disputes.approve", reason_required=False, step_up=True
    )
    def post(self, request, uuid):
        data = _Approve(data=request.data)
        data.is_valid(raise_exception=True)
        decision = disputes.approve_decision(
            request.user, uuid, data.validated_data["approve"], data.validated_data["reason"]
        )
        decision.refresh_from_db()
        return Response({"decision": str(decision.uuid), "status": decision.status})


# ── fraud ─────────────────────────────────────────────────────────────────────
class _SignalSerializer(serializers.ModelSerializer):
    class Meta:
        model = FraudSignal
        fields = [
            "uuid", "subject_type", "subject_id", "signal", "severity", "weight", "detail",
            "evidence", "review_status", "review_reason", "created_at",
        ]  # fmt: skip
        read_only_fields = fields


class _ProfileSerializer(serializers.ModelSerializer):
    user = serializers.SlugRelatedField(slug_field="uuid", read_only=True)

    class Meta:
        model = RiskProfile
        fields = ["uuid", "user", "score", "band", "payout_hold", "hold_cleared_at", "computed_at"]
        read_only_fields = fields


class StaffFraudSignalViewSet(StaffReadViewSet):
    required_permission = "fraud.review"
    audit_name = "fraud_signals"
    resource_type = "fraud_signal"
    list_serializer_class = _SignalSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = FraudSignal.objects.filter(weight__gt=0).order_by("-created_at", "pk")
        if p.get("status") in ("open", "confirmed", "dismissed"):
            qs = qs.filter(review_status=p["status"])
        return qs


class StaffRiskProfileViewSet(StaffReadViewSet):
    required_permission = "fraud.review"
    audit_name = "risk_profiles"
    resource_type = "risk_profile"
    list_serializer_class = _ProfileSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = RiskProfile.objects.select_related("user").order_by("-score", "pk")
        if p.get("band") in ("low", "review", "hold"):
            qs = qs.filter(band=p["band"])
        if p.get("hold") == "true":
            qs = qs.filter(payout_hold=True)
        return qs


class StaffFraudReviewView(StaffWriteView):
    """POST /staff/fraud/signals/<uuid>/review {decision: confirm|dismiss, reason}."""

    permission_classes = StaffWriteView.permission_classes[:1]
    required_permission = "fraud.review"

    @extend_schema(tags=["staff"], request=_Review, responses={200: OpenApiTypes.OBJECT})
    @sensitive("fraud.review", action="staff.fraud.review", reason_required=False, step_up=False)
    def post(self, request, uuid):
        data = _Review(data=request.data)
        data.is_valid(raise_exception=True)
        sig = fraud.review_signal(
            request.user, uuid, data.validated_data["decision"], data.validated_data["reason"]
        )
        return Response({"uuid": str(sig.uuid), "reviewStatus": sig.review_status})


class StaffFraudClearHoldView(StaffWriteView):
    """POST /staff/fraud/users/<user uuid>/clear-hold {reason}."""

    required_permission = "fraud.hold"
    step_up_action = "fraud.hold"

    @extend_schema(tags=["staff"], request=_Reason, responses={200: OpenApiTypes.OBJECT})
    @sensitive("fraud.hold", action="staff.fraud.clear_hold", reason_required=False, step_up=True)
    def post(self, request, uuid):
        data = _Reason(data=request.data)
        data.is_valid(raise_exception=True)
        profile = fraud.clear_hold(request.user, uuid, data.validated_data["reason"])
        return Response({"user": str(profile.user.uuid), "payoutHold": profile.payout_hold})


class StaffFraudRestrictView(StaffWriteView):
    """POST /staff/fraud/signals/<uuid>/restrict {reason}. A person suspends the account, only
    after confirming the signal."""

    required_permission = "fraud.hold"
    step_up_action = "user.suspend"

    @extend_schema(tags=["staff"], request=_Reason, responses={200: OpenApiTypes.OBJECT})
    @sensitive("fraud.hold", action="staff.fraud.restrict", reason_required=False, step_up=True)
    def post(self, request, uuid):
        data = _Reason(data=request.data)
        data.is_valid(raise_exception=True)
        user = fraud.confirm_restriction(request.user, uuid, data.validated_data["reason"])
        return Response({"user": str(user.uuid), "status": user.status})


# ── vetting ───────────────────────────────────────────────────────────────────
class _VettingSerializer(serializers.ModelSerializer):
    provider = serializers.SlugRelatedField(slug_field="uuid", read_only=True)
    interview = serializers.SerializerMethodField()

    class Meta:
        model = VettingCase
        fields = ["uuid", "provider", "role", "stage", "decision_note", "interview", "created_at"]
        read_only_fields = fields

    def get_interview(self, case):
        s = getattr(case, "interview", None) if hasattr(case, "interview") else None
        if s is None:
            return None
        return {
            "uuid": str(s.uuid),
            "submitted": s.submitted_at is not None,
            "answers": s.answers,
            "baseline": s.baseline_score,
            "ai": _ai_opinion(s),
            "staffDecision": s.staff_decision,
        }


def _ai_opinion(session) -> dict | None:
    """The newest finished vetting.score job for this interview, when the engine is on."""
    from apps.ai.models import AIJob

    job = (
        AIJob.objects.filter(engine="vetting.score", subject_ref=str(session.uuid), status="done")
        .order_by("-created_at")
        .first()
    )
    if job is None or job.ai_status not in ("ok", "cache"):
        return None
    return {**job.result, "disclosure": "AI second opinion, advice only"}


class StaffVettingViewSet(StaffReadViewSet):
    required_permission = "verification.decide"
    audit_name = "vetting"
    resource_type = "vetting_case"
    list_serializer_class = _VettingSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = VettingCase.objects.select_related("provider", "interview").order_by(
            "-created_at", "pk"
        )
        if p.get("stage"):
            qs = qs.filter(stage=p["stage"][:12])
        return qs


class StaffVettingDecisionView(StaffWriteView):
    """POST /staff/vetting/<case uuid>/decision {decision, note}. Interview stage: pass or fail.
    Portfolio stage: approve or reject (approve awards the Verified Pro badge)."""

    required_permission = "verification.decide"
    step_up_action = "verification.decide"

    @extend_schema(tags=["staff"], request=_Decision, responses={200: OpenApiTypes.OBJECT})
    @sensitive(
        "verification.decide", action="staff.vetting.decide", reason_required=False, step_up=True
    )
    def post(self, request, uuid):
        data = _Decision(data=request.data)
        data.is_valid(raise_exception=True)
        decision, note = data.validated_data["decision"], data.validated_data["note"]
        case = VettingCase.objects.filter(uuid=uuid).first()
        if case is None:
            raise NotFound("Vetting case not found.")
        if decision in ("pass", "fail"):
            session = InterviewSession.objects.filter(case=case).first()
            if session is None:
                raise vetting.VettingRefused("There is no interview to decide.")
            case = vetting.staff_interview_decision(session.uuid, request.user, decision, note)
        else:
            case = vetting.staff_final_decision(uuid, request.user, decision == "approve", note)
        return Response({"uuid": str(case.uuid), "stage": case.stage})
