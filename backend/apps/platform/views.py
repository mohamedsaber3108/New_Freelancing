"""
Platform shared-layer + freelancer growth/CRM APIs. All authenticated + ownership-scoped.
GET and save share paths for prefs/settings/privacy/ai-memory (differentiated by HTTP method).
"""

from __future__ import annotations

from django.db.models import Count, Q
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core import audit

from . import freelancer_projections as fp
from . import freelancer_settings, messaging
from . import projections as pj
from . import system_status
from .freelancer_settings import FreelancerSettingsSerializer
from .models import Conversation, PlatformNotification

# Generic free-form JSON body for settings/save + action POST endpoints.
_JsonBody = inline_serializer(name="JsonBody", fields={"payload": drf.DictField(required=False)})


def _list(results):
    return {"count": len(results), "next": None, "previous": None, "results": results}


# ── platform shared layer ──────────────────────────────────────────────────────
@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="Conversation list")})
class ConversationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # One query for all unread counts. Rows copied from the old JSON list count as read.
        unread = Count(
            "rows",
            filter=Q(
                rows__read_at__isnull=True,
                rows__legacy__isnull=True,
                rows__deleted_at__isnull=True,
            )
            & ~Q(rows__sender=request.user),
        )
        qs = Conversation.objects.filter(members=request.user).annotate(n_unread=unread)
        return Response(_list([pj.conversation(c, c.n_unread) for c in qs]))


@extend_schema(
    tags=["platform"], responses={200: OpenApiResponse(description="ConversationThread")}
)
class ThreadView(APIView):
    permission_classes = [IsAuthenticated]

    def _conversation(self, request, thread_id):
        # Only members read or write. A non-member gets 404, so ids do not leak.
        c = Conversation.objects.filter(uuid=thread_id, members=request.user).first()
        if not c:
            raise NotFound("Conversation not found.")
        return c

    throttle_scope = "thread_post"  # rate is in settings DEFAULT_THROTTLE_RATES; POST only

    def get_throttles(self):
        throttles = [t() for t in self.throttle_classes]
        if self.request.method == "POST":
            throttles.append(ScopedRateThrottle())
        return throttles

    def get(self, request, thread_id):
        c = self._conversation(request, thread_id)
        try:
            limit = int(request.query_params.get("limit", pj.THREAD_DEFAULT_LIMIT))
            raw_before = request.query_params.get("before")
            before = int(raw_before) if raw_before not in (None, "") else None
        except ValueError:
            raise ValidationError({"detail": "limit and before must be whole numbers."})
        limit = max(1, min(limit, pj.THREAD_MAX_LIMIT))
        return Response(pj.conversation_thread(c, request.user, limit, before))

    @extend_schema(request=_JsonBody, responses={201: OpenApiResponse(description="ChatMessage")})
    def post(self, request, thread_id):
        c = self._conversation(request, thread_id)
        if not isinstance(request.data, dict):  # a JSON list or string body
            raise ValidationError({"body": "Send a JSON object."})
        body = request.data.get("body")
        attachments = request.data.get("attachments") or []
        if body is None and attachments:
            body = ""
        if not isinstance(body, str) or len(body) > messaging.MAX_BODY:
            raise ValidationError({"body": "Write 1 to 5000 characters."})
        try:
            out = messaging.post(
                c,
                request.user,
                body,
                reply_to=request.data.get("replyTo"),
                attachments=attachments,
            )
        except messaging.MessageError as exc:
            raise _message_error(exc) from exc
        return Response(out, status=201)


def _message_error(exc):
    if exc.status == 404:
        return NotFound(exc.message)
    if exc.status == 409:
        return Conflict(exc.message)
    return ValidationError({exc.field: exc.message})


class Conflict(APIException):
    status_code = 409
    default_code = "conflict"


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="ChatMessage")})
class ThreadMessageView(APIView):
    """Edit (PATCH, within the edit window) or soft delete (DELETE) your own message."""

    permission_classes = [IsAuthenticated]
    throttle_scope = "thread_post"

    def get_throttles(self):
        return [*super().get_throttles(), ScopedRateThrottle()]

    def _conversation(self, request, thread_id):
        c = Conversation.objects.filter(uuid=thread_id, members=request.user).first()
        if not c:
            raise NotFound("Conversation not found.")
        return c

    @extend_schema(request=_JsonBody, responses={200: OpenApiResponse(description="ChatMessage")})
    def patch(self, request, thread_id, message_id):
        c = self._conversation(request, thread_id)
        body = request.data.get("body") if isinstance(request.data, dict) else None
        if not isinstance(body, str) or len(body) > messaging.MAX_BODY:
            raise ValidationError({"body": "Write 1 to 5000 characters."})
        try:
            return Response(messaging.edit(c, request.user, message_id, body))
        except messaging.MessageError as exc:
            raise _message_error(exc) from exc

    def delete(self, request, thread_id, message_id):
        c = self._conversation(request, thread_id)
        try:
            return Response(messaging.delete(c, request.user, message_id))
        except messaging.MessageError as exc:
            raise _message_error(exc) from exc


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="Notification list")})
class NotificationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = PlatformNotification.objects.filter(user=request.user, archived=False)
        return Response(_list([pj.notification(n) for n in qs]))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="Notification")})
class NotificationUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=_JsonBody, responses={200: OpenApiResponse(description="Notification")})
    def post(self, request):
        data = request.data or {}
        n = PlatformNotification.objects.filter(uuid=data.get("id"), user=request.user).first()
        if not n:
            raise NotFound("Notification not found.")
        if "read" in data:
            n.read = bool(data["read"])
        if "archived" in data:
            n.archived = bool(data["archived"])
        n.save(update_fields=["read", "archived", "updated_at"])
        return Response(pj.notification(n))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="Notifications")})
class NotificationReadAllView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=_JsonBody, responses={200: OpenApiResponse(description="Notifications")})
    def post(self, request):
        PlatformNotification.objects.filter(user=request.user, read=False).update(read=True)
        qs = PlatformNotification.objects.filter(user=request.user, archived=False)
        return Response({"results": [pj.notification(n) for n in qs]})


@extend_schema(
    tags=["platform"], responses={200: OpenApiResponse(description="NotificationPreferences")}
)
class NotificationPreferencesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(pj.notification_preferences(request.user))

    @extend_schema(
        request=_JsonBody, responses={200: OpenApiResponse(description="NotificationPreferences")}
    )
    def post(self, request):
        return Response(pj.save_notification_preferences(request.user, request.data or {}))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="CalendarData")})
class CalendarView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(pj.calendar_data(request.user))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="DocumentsData")})
class DocumentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(pj.documents_data(request.user))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="DataRoom")})
class DataRoomView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(pj.data_room(request.user))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="SupportData")})
class SupportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(pj.support_data(request.user))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="SupportTicket")})
class TicketOpenView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=_JsonBody, responses={200: OpenApiResponse(description="SupportTicket")})
    def post(self, request):
        return Response(pj.open_ticket(request.user, request.data or {}))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="ProfileSettings")})
class ProfileSettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(pj.profile_settings(request.user))

    @extend_schema(
        request=_JsonBody, responses={200: OpenApiResponse(description="ProfileSettings")}
    )
    def post(self, request):
        return Response(pj.save_profile_settings(request.user, request.data or {}))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="PrivacySettings")})
class PrivacyView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(pj.privacy_settings(request.user))

    @extend_schema(
        request=_JsonBody, responses={200: OpenApiResponse(description="PrivacySettings")}
    )
    def post(self, request):
        return Response(pj.save_privacy_settings(request.user, request.data or {}))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="AIMemorySettings")})
class AIMemoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(pj.ai_memory(request.user))

    @extend_schema(
        request=_JsonBody, responses={200: OpenApiResponse(description="AIMemorySettings")}
    )
    def post(self, request):
        return Response(pj.save_ai_memory(request.user, request.data or {}))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="AIMemorySettings")})
class ForgetMemoryView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=_JsonBody, responses={200: OpenApiResponse(description="AIMemorySettings")}
    )
    def post(self, request):
        return Response(pj.forget_memory(request.user, (request.data or {}).get("id")))


@extend_schema(tags=["platform"], responses={200: OpenApiResponse(description="SystemStatus")})
class SystemStatusView(APIView):
    """Measured service status. Public: a visitor must see it without an account."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(system_status.current())


# ── freelancer growth / CRM ─────────────────────────────────────────────────────
@extend_schema(
    tags=["freelancer"], responses={200: OpenApiResponse(description="FreelancerOverview")}
)
class FreelancerOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(fp.overview(request.user))


@extend_schema(
    tags=["freelancer"], responses={200: OpenApiResponse(description="Opportunity list")}
)
class FreelancerOpportunitiesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_list(fp.opportunities(request.user)))


@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="Opportunity")})
class FreelancerOpportunityActionView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=_JsonBody, responses={200: OpenApiResponse(description="Opportunity")})
    def post(self, request):
        data = request.data or {}
        return Response(fp.opportunity_action(request.user, data.get("id"), data.get("action")))


@extend_schema(
    tags=["freelancer"], responses={200: OpenApiResponse(description="MatchPreferences")}
)
class MatchPreferencesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(pj.match_preferences(request.user))


@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="Lead list")})
class FreelancerLeadsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_list(fp.leads(request.user)))


@extend_schema(
    tags=["freelancer"], responses={200: OpenApiResponse(description="ClientRecord list")}
)
class FreelancerClientsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_list(fp.clients(request.user)))


@extend_schema(
    tags=["freelancer"], responses={200: OpenApiResponse(description="FreelancerAnalytics")}
)
class FreelancerAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(fp.analytics(request.user))


@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="GrowthPlan")})
class FreelancerGrowthView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(fp.growth(request.user))


@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="LearningPlan")})
class FreelancerLearningView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(fp.learning(request.user))


@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="LaunchpadState")})
class FreelancerLaunchpadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(fp.launchpad(request.user))


@extend_schema(
    tags=["freelancer"], responses={200: OpenApiResponse(description="FreelancerSettings")}
)
class FreelancerSettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(fp.settings(request.user))

    @extend_schema(
        request=FreelancerSettingsSerializer,
        responses={200: OpenApiResponse(description="FreelancerSettings")},
    )
    def patch(self, request):
        serializer = FreelancerSettingsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = freelancer_settings.save(request.user, serializer.validated_data)
        audit.record(
            "freelancer.settings.updated",
            resource_type="user",
            resource_id=str(request.user.uuid),
            after={"sections": sorted(serializer.validated_data)},
        )
        return Response(result)


@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="AgentMessage")})
class FreelancerAgentView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=_JsonBody, responses={200: OpenApiResponse(description="AgentMessage")})
    def post(self, request):
        return Response(fp.agent_reply(request.user, (request.data or {}).get("prompt", "")))


# ── freelancer retainers (from billing) ──────────────────────────────────────────
@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="Retainer list")})
class FreelancerRetainersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.billing.models import Retainer

        qs = Retainer.objects.filter(provider__owner_user=request.user)
        results = [
            {
                "id": str(r.uuid),
                "client": r.client_name,
                "monthlyValue": float(r.monthly_amount),
                "currency": r.currency,
                "hoursIncluded": r.hours_included,
                "hoursUsed": r.hours_used,
                "deliverables": r.deliverables or [],
                "overageRate": float(r.overage_rate),
                "overageHours": r.overage_hours,
                "renewsAt": (r.renews_at.isoformat() if r.renews_at else ""),
                "status": (
                    "active"
                    if r.status == "active"
                    else "paused" if r.status == "paused" else "ending"
                ),
            }
            for r in qs
        ]
        return Response(_list(results))
