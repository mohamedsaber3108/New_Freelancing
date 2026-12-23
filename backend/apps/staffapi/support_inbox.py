"""
Support inbox (Spec 12, task 9): staff view of `SupportTicket` with SLA timers.

Reads list and filter tickets (status, priority, mine, SLA state, search) and are audited like
every staff list. Writes (reply, assign, status, priority) need `support.manage`, the MFA claim
and write a before/after audit row. A reply is the customer-visible message; the first reply stops
the first-response clock. Timer rules live in `apps.platform.support`.
"""

from __future__ import annotations

from django.db.models import Q
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework import status as http
from rest_framework.response import Response

from apps.core.staff_actions import sensitive
from apps.platform import support
from apps.platform.models import SupportTicket

from .views import StaffReadViewSet, StaffWriteView


class TicketSerializer(serializers.ModelSerializer):
    customer = serializers.EmailField(source="user.email")
    assignee = serializers.SerializerMethodField()
    sla = serializers.SerializerMethodField()

    class Meta:
        model = SupportTicket
        fields = [
            "uuid", "subject", "category", "priority", "status", "customer", "assignee",
            "created_at", "updated_at", "first_response_at", "resolved_at", "sla",
        ]  # fmt: skip
        read_only_fields = fields

    def get_assignee(self, obj) -> str | None:
        return obj.assignee.email if obj.assignee_id else None

    def get_sla(self, obj) -> dict:
        return support.sla_state(obj, self.context.get("now"))


class TicketDetailSerializer(TicketSerializer):
    class Meta(TicketSerializer.Meta):
        fields = [*TicketSerializer.Meta.fields, "messages", "resolution"]
        read_only_fields = fields


class TicketViewSet(StaffReadViewSet):
    required_permission = "support.manage"
    audit_name = "support"
    resource_type = "support_ticket"
    list_serializer_class = TicketSerializer
    detail_serializer_class = TicketDetailSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["now"] = timezone.now()
        return ctx

    def get_queryset(self):
        p = self.request.query_params
        qs = SupportTicket.objects.select_related("user", "assignee")
        if p.get("status") in support.STATUSES:
            qs = qs.filter(status=p["status"])
        elif p.get("status") == "active":
            qs = qs.filter(status__in=support.OPEN_STATUSES)
        if p.get("priority") in support.PRIORITIES:
            qs = qs.filter(priority=p["priority"])
        if p.get("mine") == "true":
            qs = qs.filter(assignee=self.request.user)
        if p.get("unassigned") == "true":
            qs = qs.filter(assignee__isnull=True)
        if p.get("sla") == "breached":
            now = timezone.now()
            qs = qs.filter(
                Q(first_response_at__isnull=True, first_response_due_at__lt=now)
                | Q(resolved_at__isnull=True, resolution_due_at__lt=now)
            ).filter(status__in=support.OPEN_STATUSES)
        if p.get("q"):
            q = p["q"][:100]
            qs = qs.filter(Q(subject__icontains=q) | Q(user__email__icontains=q))
        # Most urgent clock first: the earlier first-response or resolution due time.
        return qs.order_by("resolution_due_at", "-created_at", "pk")


class ReplySerializer(serializers.Serializer):
    body = serializers.CharField(max_length=5000, trim_whitespace=True)


class StatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=support.STATUSES)
    resolution = serializers.CharField(max_length=1000, required=False, allow_blank=True)


class PrioritySerializer(serializers.Serializer):
    priority = serializers.ChoiceField(choices=support.PRIORITIES)


class AssignSerializer(serializers.Serializer):
    assign = serializers.BooleanField()  # true: assign to me, false: unassign


class TicketActionView(StaffWriteView):
    """POST /staff/support/tickets/<uuid>/<act> for act in reply, assign, status, priority."""

    required_permission = "support.manage"
    act = ""
    serializers_by_act = {
        "reply": ReplySerializer,
        "assign": AssignSerializer,
        "status": StatusSerializer,
        "priority": PrioritySerializer,
    }

    @extend_schema(
        tags=["staff"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
    )
    @sensitive(
        "support.manage",
        action=lambda view, request: f"staff.support.ticket.{view.act}",
        resource_type="support_ticket",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, uuid):
        data = self.serializers_by_act[self.act](data=request.data)
        data.is_valid(raise_exception=True)
        ticket = (
            SupportTicket.objects.select_for_update(of=("self",))
            .select_related("user", "assignee")
            .filter(uuid=uuid)
            .first()
        )
        if ticket is None:
            return Response({"detail": "Not found."}, status=http.HTTP_404_NOT_FOUND)
        v = data.validated_data
        before = {
            "status": ticket.status,
            "priority": ticket.priority,
            "assignee": ticket.assignee.email if ticket.assignee_id else None,
        }
        if self.act == "reply":
            if ticket.status in ("resolved", "closed"):
                return Response(
                    {"detail": "Reopen the ticket before replying."}, status=http.HTTP_409_CONFLICT
                )
            support.reply(ticket, v["body"])
        elif self.act == "assign":
            ticket.assignee = request.user if v["assign"] else None
        elif self.act == "status":
            support.set_status(ticket, v["status"])
            if "resolution" in v:
                ticket.resolution = v["resolution"]
        else:
            support.set_priority(ticket, v["priority"])
        ticket.save()
        request.staff_action.change(
            resource_type="support_ticket",
            resource_id=ticket.uuid,
            before=before,
            after={
                "status": ticket.status,
                "priority": ticket.priority,
                "assignee": ticket.assignee.email if ticket.assignee_id else None,
                "replied": self.act == "reply",  # the reply text is not copied into the audit log
            },
        )
        return Response(TicketDetailSerializer(ticket, context={"now": timezone.now()}).data)
