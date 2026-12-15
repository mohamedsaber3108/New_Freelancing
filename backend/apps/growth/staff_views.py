"""Staff endpoints for growth: funnel, retention, lifecycle rules and drafts.

Same house rules as apps.staffapi: staff + named permission + MFA, throttled, every read or write
audited. They reuse `IsStaffWithPermission`; nothing in apps.staffapi is changed.
"""

from __future__ import annotations

from django.db import transaction
from django.db.models import Count, Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core import audit
from apps.core.staff_actions import sensitive
from apps.staffapi.permissions import IsStaffWithPermission

from . import analytics, lifecycle, referrals
from .models import LifecycleMessage, LifecycleRule, MessageStatus, Referral, ReferralStatus


class _StaffRead(APIView):
    permission_classes = [IsStaffWithPermission]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "staff_read"
    required_permission = "config.manage"


class _StaffWrite(APIView):
    permission_classes = [IsStaffWithPermission]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "staff_write"
    required_permission = "config.manage"


def _weeks(request) -> int:
    try:
        return max(1, min(int(request.query_params.get("weeks", 8)), 26))
    except ValueError:
        raise ValidationError({"weeks": "Must be a whole number."}) from None


class StaffFunnelView(_StaffRead):
    """GET /staff/growth/funnel?weeks=8: users per funnel step per week, and weekly cohorts."""

    @extend_schema(tags=["staff"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        weeks = _weeks(request)
        audit.record(
            "staff.growth.funnel", resource_type="analytics", actor=request.user,
            ip=request.META.get("REMOTE_ADDR") or None,
        )  # fmt: skip
        return Response(
            {**analytics.funnel_by_week(weeks), "cohorts": analytics.retention_cohorts(weeks)}
        )


def _rule_row(rule: LifecycleRule) -> dict:
    return {
        "uuid": str(rule.uuid),
        "key": rule.key,
        "trigger": rule.trigger,
        "delayHours": rule.delay_hours,
        "channel": rule.channel,
        "whatsappTemplate": rule.whatsapp_template,
        "contentSource": rule.content_source,
        "maxPerUser": rule.max_per_user,
        "weeklyCap": rule.weekly_cap,
        "enabled": rule.enabled,
        "drafts": (
            getattr(rule, "draft_count", None)
            if hasattr(rule, "draft_count")
            else rule.messages.filter(status=MessageStatus.DRAFT).count()
        ),
    }


class StaffLifecycleRulesView(_StaffRead):
    @extend_schema(tags=["staff"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        rules = LifecycleRule.objects.annotate(
            draft_count=Count("messages", filter=Q(messages__status=MessageStatus.DRAFT))
        )
        return Response({"rules": [_rule_row(r) for r in rules]})


class RuleToggleSerializer(serializers.Serializer):
    enabled = serializers.BooleanField()
    reason = serializers.CharField(min_length=3, max_length=500)


class StaffLifecycleRuleToggleView(_StaffWrite):
    """POST /staff/growth/lifecycle-rules/<uuid>/enabled {enabled, reason}. The only way a rule
    starts producing messages."""

    @extend_schema(
        tags=["staff"], request=RuleToggleSerializer, responses={200: OpenApiTypes.OBJECT}
    )
    @sensitive(
        "config.manage", action="growth.lifecycle.rule_toggled", resource_type="lifecycle_rule"
    )
    def post(self, request, uuid):
        data = RuleToggleSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            rule = LifecycleRule.objects.select_for_update().filter(uuid=uuid).first()
            if rule is None:
                raise NotFound()
            before = {"enabled": rule.enabled}
            rule.enabled = data.validated_data["enabled"]
            rule.save(update_fields=["enabled", "updated_at"])
            request.staff_action.change(
                resource_type="lifecycle_rule",
                resource_id=rule.uuid,
                before=before,
                after={"enabled": rule.enabled},
            )
        return Response(_rule_row(rule))


class StaffLifecycleDraftApproveView(_StaffWrite):
    """POST /staff/growth/lifecycle-messages/<uuid>/approve: release one AI draft."""

    @extend_schema(tags=["staff"], request=None, responses={200: OpenApiTypes.OBJECT})
    @sensitive(
        "config.manage",
        action="staff.growth.lifecycle.approve",
        resource_type="lifecycle_message",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, uuid):
        message = LifecycleMessage.objects.filter(uuid=uuid).first()
        if message is None:
            raise NotFound()
        message = lifecycle.approve_draft(message, request.user)
        return Response({"uuid": str(message.uuid), "status": message.status})


def _referral_row(r: Referral) -> dict:
    return {
        "uuid": str(r.uuid),
        "status": r.status,
        "flags": r.flags,
        "referrer": r.referrer.email,
        "referred": r.referred.email,
        "createdAt": r.created_at.isoformat(),
    }


class StaffReferralsView(_StaffRead):
    """GET /staff/growth/referrals?status=held: referrals for review (default: held ones)."""

    @extend_schema(tags=["staff"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        wanted = request.query_params.get("status", ReferralStatus.HELD)
        if wanted not in ReferralStatus.values:
            raise ValidationError({"status": "Unknown status."})
        audit.record(
            "staff.growth.referrals.list", resource_type="referral", actor=request.user,
            ip=request.META.get("REMOTE_ADDR") or None,
        )  # fmt: skip
        rows = (
            Referral.objects.filter(status=wanted)
            .select_related("referrer", "referred")
            .order_by("-created_at")[:200]
        )
        return Response({"results": [_referral_row(r) for r in rows]})


class ReferralReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["release", "reject"])
    reason = serializers.CharField(min_length=3, max_length=500)


class StaffReferralReviewView(_StaffWrite):
    """POST /staff/growth/referrals/<uuid>/review {decision, reason}. Held referrals never pay out
    by themselves; this is the only way out of the hold."""

    @extend_schema(
        tags=["staff"], request=ReferralReviewSerializer, responses={200: OpenApiTypes.OBJECT}
    )
    @sensitive("config.manage", action="growth.referral.reviewed", resource_type="referral")
    def post(self, request, uuid):
        data = ReferralReviewSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        referral = Referral.objects.select_related("referrer", "referred").filter(uuid=uuid).first()
        if referral is None:
            raise NotFound()
        before = {"status": referral.status}
        try:
            referral = referrals.review_held(referral, data.validated_data["decision"])
        except referrals.ReferralError as exc:
            raise ValidationError({"decision": [exc.message]}) from None
        request.staff_action.change(
            resource_type="referral",
            resource_id=referral.uuid,
            before=before,
            after={"status": referral.status},
        )
        return Response(_referral_row(referral))
