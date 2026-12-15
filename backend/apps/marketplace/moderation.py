"""
Staff moderation of services (SV-01, ADMIN 4.3). Staff only (`moderation.manage`).

Content is never deleted: a decision only moves the service status and leaves one
append-only ModerationDecision row plus one audit row, both with the reason.

  approve : review    -> published
  reject  : review    -> draft      (reason required; the owner sees it and may resubmit)
  hide    : published -> paused     (reason required)
  restore : paused    -> published  (only when the last decision was "hide")
"""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai import hooks as ai_hooks
from apps.core.events import emit
from apps.core.staff_actions import sensitive
from apps.legal.permissions import HasPlatformPermission

from .models import ModerationAction, ModerationDecision, Service, ServiceStatus

A = ModerationAction
S = ServiceStatus
# action -> (required current status, new status, reason required)
TRANSITIONS = {
    A.APPROVE: (S.REVIEW, S.PUBLISHED, False),
    A.REJECT: (S.REVIEW, S.DRAFT, True),
    A.HIDE: (S.PUBLISHED, S.PAUSED, True),
    A.RESTORE: (S.PAUSED, S.PUBLISHED, False),
}
QUEUE_STATUSES = {S.REVIEW, S.PUBLISHED, S.PAUSED}
MAX_REASON = 2000


_UNSET = object()


class CanModerate(HasPlatformPermission):
    required_permissions = ("moderation.manage",)


def _card(svc: Service, screen=_UNSET) -> dict:
    last = svc.moderation.first()
    return {
        "id": str(svc.uuid),
        "title": svc.title,
        "slug": svc.slug,
        "providerId": str(svc.provider.uuid),
        "providerName": svc.provider.name,
        "status": svc.status,
        "submittedAt": svc.updated_at.isoformat(),
        "reviewDueAt": (
            svc.updated_at + timedelta(hours=settings.SERVICE_REVIEW_TARGET_HOURS)
        ).isoformat(),
        "lastDecision": _decision(last) if last else None,
        # Advice from the AI screen (rules, plus a model when enabled). Staff decide.
        "aiScreen": ai_hooks.latest_screen(svc.uuid) if screen is _UNSET else screen,
    }


def _decision(d: ModerationDecision) -> dict:
    return {
        "action": d.action,
        "reason": d.reason,
        "at": d.created_at.isoformat(),
        "toStatus": d.to_status,
    }


def owner_state(svc: Service, last: ModerationDecision | None) -> dict | None:
    """Bilingual state the owner sees: "In review" or "Rejected: <reason>" (else None)."""
    if svc.status == S.REVIEW:
        return {
            "key": "in_review",
            "labelEn": "In review",
            "labelAr": "قيد المراجعة",
            "reason": "",
        }
    if svc.status == S.DRAFT and last and last.action == A.REJECT:
        return {
            "key": "rejected",
            "labelEn": f"Rejected: {last.reason}",
            "labelAr": f"مرفوض: {last.reason}",
            "reason": last.reason,
        }
    return None


def owner_view(svc: Service) -> dict | None:
    """What the service owner may see: latest decision plus a bilingual state label."""
    last = svc.moderation.first()
    state = owner_state(svc, last)
    if not last:
        return {"state": state} if state else None
    return {**_decision(last), "state": state}


@extend_schema(tags=["moderation"])
class ModerationServiceQueueView(APIView):
    permission_classes = [IsAuthenticated, CanModerate]

    def get(self, request):
        wanted = request.query_params.get("status", S.REVIEW)
        if wanted not in QUEUE_STATUSES:
            return Response({"status": ["Use review, published or paused."]}, status=400)
        qs = (
            Service.objects.filter(status=wanted)
            .select_related("provider")
            .prefetch_related("moderation")
            .order_by("updated_at")  # oldest waiting first
        )
        rows = list(qs[:200])
        screens = ai_hooks.latest_screens([s.uuid for s in rows])
        data = [_card(s, screens.get(str(s.uuid))) for s in rows]
        return Response({"count": len(data), "next": None, "previous": None, "results": data})


@extend_schema(
    tags=["moderation"],
    request=inline_serializer(
        name="ModerationDecisionIn",
        fields={
            "action": drf.ChoiceField(choices=ModerationAction.choices),
            "reason": drf.CharField(required=False, max_length=MAX_REASON, allow_blank=True),
        },
    ),
)
class ModerationServiceDecisionView(APIView):
    permission_classes = [IsAuthenticated, CanModerate]

    @sensitive(
        "moderation.manage",
        action=lambda view, request: f"service.moderation.{request.data.get('action')}",
        resource_type="service",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, service_id):
        action = request.data.get("action")
        reason = str(request.data.get("reason") or "").strip()
        if action not in TRANSITIONS:
            return Response({"action": ["Use approve, reject, hide or restore."]}, status=400)
        if len(reason) > MAX_REASON:
            return Response({"reason": ["Too long."]}, status=400)
        needs_from, to_status, reason_required = TRANSITIONS[action]
        if reason_required and not reason:
            return Response({"reason": ["A reason is required."]}, status=400)

        svc = (
            Service.objects.select_for_update(of=("self",))
            .select_related("provider")
            .filter(uuid=service_id)
            .first()
        )
        if svc is None:
            raise NotFound("Service not found.")
        if svc.status != needs_from:
            return Response(
                {"detail": f"Cannot {action} a service that is {svc.status}."},
                status=status.HTTP_409_CONFLICT,
            )
        if action == A.RESTORE:
            last = svc.moderation.first()
            if last is None or last.action != A.HIDE:
                return Response(
                    {"detail": "Only a service hidden by staff can be restored by staff."},
                    status=status.HTTP_409_CONFLICT,
                )

        before = svc.status
        svc.status = to_status
        svc.save(update_fields=["status", "updated_at"])
        ModerationDecision.objects.create(
            service=svc,
            service_uuid=svc.uuid,
            reviewer=request.user,
            action=action,
            from_status=before,
            to_status=to_status,
            reason=reason,
        )
        request.staff_action.change(
            resource_type="service",
            resource_id=svc.uuid,
            before={"status": before},
            after={"status": to_status},
        )
        if to_status == S.PUBLISHED:
            emit("service.published", "service", str(svc.uuid), {"title": svc.title})
        return Response(_card(svc))
