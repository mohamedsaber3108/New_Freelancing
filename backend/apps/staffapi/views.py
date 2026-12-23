"""
Read-only staff API (FRL-ADM-01). Mounted under /api/v1/staff/.

Every list and detail read writes an AuditLog row (actor = request.user). The row holds the
filter NAMES and the result count, never the filter values, so searches for an email do not
copy that email into the audit table. No write methods exist on any view set. The only writes
(FRL-ADM-04) are the separate POST views at the bottom: each needs its own staff permission, the
MFA claim, a fresh step-up, a reason, an audit row with before/after, and refuses the caller's own
account. Verification level is a human decision only: no AI path calls these views.
"""

from __future__ import annotations

import uuid as uuid_lib
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status as http
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import AccountStatus, VerificationCase, VerificationStatus
from apps.accounts.permissions import StepUpPermission
from apps.core import audit
from apps.core.models import AuditLog
from apps.core.pagination import EnvelopePageNumberPagination
from apps.core.staff_actions import sensitive
from apps.engagement.models import ClientRequest, ContractRecord, Dispute
from apps.engine import runner as engine_runner
from apps.engine.models import EngineRun, RunStatus
from apps.engine.services import engine_overview
from apps.finance.models import LedgerEntry
from apps.organizations.models import Organization

from .permissions import IsStaffWithPermission
from .serializers import (
    ReasonSerializer,
    StaffAuditSerializer,
    StaffBriefDetailSerializer,
    StaffBriefListSerializer,
    StaffContractDetailSerializer,
    StaffContractListSerializer,
    StaffDisputeDetailSerializer,
    StaffDisputeListSerializer,
    StaffEngineRunSerializer,
    StaffOrganizationSerializer,
    StaffUserDetailSerializer,
    StaffUserSerializer,
    StaffVerificationEvidenceSerializer,
    StaffVerificationSerializer,
    VerificationDecisionSerializer,
)

User = get_user_model()

UUID_RE = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"


class StaffPagination(EnvelopePageNumberPagination):
    page_size = 20
    max_page_size = 50


def _uuid_param(params, name):
    raw = params.get(name)
    if not raw:
        return None
    try:
        return uuid_lib.UUID(raw)
    except ValueError:
        raise ValidationError({name: "Must be a UUID."}) from None


def _date_param(params, name):
    raw = params.get(name)
    if not raw:
        return None
    parsed = parse_date(raw) if len(raw) == 10 else None
    if parsed is None:
        raise ValidationError({name: "Use YYYY-MM-DD."})
    return parsed


class StaffReadViewSet(viewsets.ReadOnlyModelViewSet):
    """Base: staff-only, throttled, paginated, audited reads."""

    permission_classes = [IsStaffWithPermission]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "staff_read"
    pagination_class = StaffPagination
    filter_backends: list = []  # filters are explicit in get_queryset (fixed allow-list)
    lookup_field = "uuid"
    lookup_value_regex = UUID_RE

    required_permission: str = ""  # set per view set
    audit_name: str = ""  # e.g. "users" -> staff.users.list / staff.users.read
    resource_type: str = ""
    list_serializer_class = None
    detail_serializer_class = None

    def get_serializer_class(self):
        if self.action == "retrieve":
            return self.detail_serializer_class or self.list_serializer_class
        return self.list_serializer_class

    def _audit(self, verb, *, resource_id="", count=None):
        request = self.request
        names = sorted(k for k in request.query_params if k not in ("page", "page_size"))
        audit.record(
            f"staff.{self.audit_name}.{verb}",
            resource_type=self.resource_type,
            resource_id=resource_id,
            after={"filters": names, "count": count},
            actor=request.user,
            ip=request.META.get("REMOTE_ADDR") or None,
        )

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        self._audit("list", count=response.data.get("count"))
        return response

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        self._audit("read", resource_id=str(kwargs.get("uuid", "")))
        return response


OPEN_BRIEF_EXCLUDED = ("draft", "closed")
ACTIVE_CONTRACT_STATUS = "active"
PENDING_VERIFICATION = "pending"
ESCROW_ACCOUNT_CODE = "escrow"


def _escrow_held():
    """Held escrow = debits minus credits on the platform escrow account (an asset). One query."""
    rows = list(
        LedgerEntry.objects.filter(
            account__code=ESCROW_ACCOUNT_CODE,
            account__owner_user__isnull=True,
            account__owner_organization__isnull=True,
        )
        .values("account__currency")
        .annotate(d=Sum("debit"), c=Sum("credit"))
    )
    if len(rows) > 1:
        return {"value": None, "reason": "more than one currency; not summed", "unit": None}
    if not rows:
        return {"value": None, "reason": "none held", "unit": None}
    row = rows[0]
    held = (row["d"] or Decimal("0")) - (row["c"] or Decimal("0"))
    return {"value": f"{held:.2f}", "reason": None, "unit": row["account__currency"]}


class StaffMetricsView(APIView):
    """
    GET /api/v1/staff/metrics/ : read-only overview numbers (FRL-ADM-03).

    Each metric is one query, with its own definition text and as_of time. A number that cannot
    be computed honestly is returned as null with a reason, never as 0. Same access rules, audit
    and throttle as the list views.
    """

    permission_classes = [IsStaffWithPermission]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "staff_read"
    required_permission = "admin.access"

    def get(self, request):
        def counted(key, definition, qs):
            return {
                "key": key,
                "value": qs.count(),
                "reason": None,
                "unit": None,
                "definition": definition,
                "as_of": timezone.now().isoformat(),
            }

        metrics = [
            counted(
                "open_briefs",
                "Client requests that are not draft and not closed.",
                ClientRequest.objects.exclude(status__in=OPEN_BRIEF_EXCLUDED),
            ),
            counted(
                "active_contracts",
                "Contract records with status active.",
                ContractRecord.objects.filter(status=ACTIVE_CONTRACT_STATUS),
            ),
            counted(
                "open_disputes",
                "Disputes with any status other than resolved.",
                Dispute.objects.exclude(status="resolved"),
            ),
            counted(
                "verification_queue",
                "Verification cases with status pending (waiting for a staff decision).",
                VerificationCase.objects.filter(status=PENDING_VERIFICATION),
            ),
        ]
        escrow = _escrow_held()
        metrics.append(
            {
                "key": "escrow_held",
                **escrow,
                "definition": (
                    "Debits minus credits on the platform escrow ledger account. "
                    "Read-only sum; no money is moved."
                ),
                "as_of": timezone.now().isoformat(),
            }
        )
        audit.record(
            "staff.metrics.read",
            resource_type="metrics",
            after={"count": len(metrics)},
            actor=request.user,
            ip=request.META.get("REMOTE_ADDR") or None,
        )
        return Response({"metrics": metrics})


class StaffUserViewSet(StaffReadViewSet):
    required_permission = "support.manage"
    audit_name = "users"
    resource_type = "user"
    list_serializer_class = StaffUserSerializer
    detail_serializer_class = StaffUserDetailSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = User.objects.all().order_by("-date_joined", "pk")
        if p.get("role"):
            qs = qs.filter(role=p["role"])
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        if p.get("is_staff") in ("true", "false"):
            qs = qs.filter(is_staff=p["is_staff"] == "true")
        if p.get("q"):
            q = p["q"][:100]
            qs = qs.filter(
                Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
            )
        return qs


class StaffBriefViewSet(StaffReadViewSet):
    required_permission = "moderation.manage"
    audit_name = "briefs"
    resource_type = "client_request"
    list_serializer_class = StaffBriefListSerializer
    detail_serializer_class = StaffBriefDetailSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = ClientRequest.objects.select_related("organization", "owner_user").order_by(
            "-created_at", "pk"
        )
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        owner = _uuid_param(p, "owner")
        if owner:
            qs = qs.filter(owner_user__uuid=owner)
        if p.get("q"):
            q = p["q"][:100]
            qs = qs.filter(Q(title__icontains=q) | Q(reference__icontains=q))
        return qs


class StaffContractViewSet(StaffReadViewSet):
    required_permission = "compliance.manage"
    audit_name = "contracts"
    resource_type = "contract_record"
    list_serializer_class = StaffContractListSerializer
    detail_serializer_class = StaffContractDetailSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = ContractRecord.objects.select_related("organization", "owner_user").order_by(
            "-created_at", "pk"
        )
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        if p.get("is_signed") in ("true", "false"):
            qs = qs.filter(is_signed=p["is_signed"] == "true")
        if p.get("q"):
            q = p["q"][:100]
            qs = qs.filter(Q(title__icontains=q) | Q(reference__icontains=q))
        return qs


class StaffDisputeViewSet(StaffReadViewSet):
    required_permission = "dispute.manage"
    audit_name = "disputes"
    resource_type = "dispute"
    list_serializer_class = StaffDisputeListSerializer
    detail_serializer_class = StaffDisputeDetailSerializer

    def get_queryset(self):
        """Spec 09 desk: open disputes first, then by stage deadline (soonest first, no deadline
        last), then newest. `?sort=newest` keeps the old order."""
        from django.db.models import Case, F, IntegerField, Value, When

        p = self.request.query_params
        qs = Dispute.objects.select_related("project", "opened_by", "milestone")
        if p.get("sort") == "newest":
            qs = qs.order_by("-created_at", "pk")
        else:
            closed = Case(
                When(status="resolved", then=Value(1)),
                default=Value(0),
                output_field=IntegerField(),
            )
            qs = qs.order_by(closed, F("stage_due_at").asc(nulls_last=True), "-created_at", "pk")
        if self.action == "retrieve":
            qs = qs.prefetch_related("evidence_items", "proposals", "decisions")
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        project = _uuid_param(p, "project")
        if project:
            qs = qs.filter(project__uuid=project)
        return qs


def audit_queryset(p):
    """The audit filters, shared by the list and the CSV export (fixed allow-list)."""
    qs = AuditLog.objects.all().order_by("-created_at", "pk")
    if p.get("actor"):
        qs = qs.filter(actor_id=p["actor"])
    if p.get("action"):
        qs = qs.filter(action__startswith=p["action"][:128])
    if p.get("resource_type"):
        qs = qs.filter(resource_type=p["resource_type"])
    if p.get("resource_id"):
        qs = qs.filter(resource_id=p["resource_id"][:64])
    start = _date_param(p, "date_from")
    end = _date_param(p, "date_to")
    if start:
        qs = qs.filter(created_at__date__gte=start)
    if end:
        qs = qs.filter(created_at__date__lte=end)
    return qs


class StaffAuditViewSet(StaffReadViewSet):
    required_permission = "audit.read"
    audit_name = "audit"
    resource_type = "audit_log"
    list_serializer_class = StaffAuditSerializer

    def get_queryset(self):
        return audit_queryset(self.request.query_params)


class StaffOrganizationViewSet(StaffReadViewSet):
    required_permission = "support.manage"
    audit_name = "organizations"
    resource_type = "organization"
    list_serializer_class = StaffOrganizationSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = (
            Organization.objects.select_related("owner")
            .annotate(member_count=Count("memberships", filter=Q(memberships__status="active")))
            .order_by("-created_at", "pk")
        )
        if p.get("org_type"):
            qs = qs.filter(org_type=p["org_type"])
        if p.get("is_active") in ("true", "false"):
            qs = qs.filter(is_active=p["is_active"] == "true")
        if p.get("q"):
            q = p["q"][:100]
            qs = qs.filter(Q(name__icontains=q) | Q(legal_name__icontains=q))
        return qs


class StaffVerificationViewSet(StaffReadViewSet):
    """Verification queue. Defaults to pending cases; `status=` picks another status."""

    required_permission = "verification.review"
    audit_name = "verifications"
    resource_type = "verification_case"
    list_serializer_class = StaffVerificationSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = VerificationCase.objects.select_related("user").order_by("created_at", "pk")
        if self.action == "list":
            qs = qs.filter(status=p.get("status") or PENDING_VERIFICATION)
        if p.get("tier"):
            qs = qs.filter(tier=p["tier"])
        return qs

    @action(detail=True, methods=["get"], url_path="evidence")
    def evidence(self, request, uuid=None):
        """The submitted evidence. Every view writes its own audit row."""
        case = self.get_object()
        audit.record(
            "staff.verifications.evidence_view",
            resource_type=self.resource_type,
            resource_id=str(case.uuid),
            after={"user": str(case.user.uuid), "tier": case.tier},
            actor=request.user,
            ip=request.META.get("REMOTE_ADDR") or None,
        )
        return Response(StaffVerificationEvidenceSerializer(case).data)


class Conflict(APIException):
    status_code = http.HTTP_409_CONFLICT
    default_detail = "The record is not in a state that allows this change."
    default_code = "conflict"


class StaffWriteView(APIView):
    """Base for the staff writes: staff permission + MFA + fresh step-up, then audit."""

    permission_classes = [IsStaffWithPermission, StepUpPermission]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "staff_write"

    def _audit(self, request, *, resource_type, resource_id, before, after):
        """Tell the `@sensitive` guard what changed; it writes the audit row."""
        request.staff_action.change(
            resource_type=resource_type, resource_id=resource_id, before=before, after=after
        )


class StaffUserSuspendView(StaffWriteView):
    """POST /staff/users/<uuid>/suspend and /unsuspend. Reversible; login and listings stop."""

    required_permission = "user.suspend"
    step_up_action = "user.suspend"
    suspend = True

    @sensitive(
        "user.suspend",
        action=lambda view, request: (
            "staff.users.suspend" if view.suspend else "staff.users.unsuspend"
        ),
    )
    def post(self, request, uuid):
        data = ReasonSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            user = get_object_or_404(User.objects.select_for_update(), uuid=uuid)
            if user.pk == request.user.pk:
                raise PermissionDenied("You cannot change your own account.")
            want_from = AccountStatus.ACTIVE if self.suspend else AccountStatus.SUSPENDED
            if user.is_deleted or user.status != want_from:
                raise Conflict()
            before = {"status": user.status, "is_active": user.is_active}
            user.status = AccountStatus.SUSPENDED if self.suspend else AccountStatus.ACTIVE
            user.is_active = not self.suspend
            user.save(update_fields=["status", "is_active", "updated_at"])
            after = {"status": user.status, "is_active": user.is_active}
            self._audit(
                request, resource_type="user", resource_id=user.uuid, before=before, after=after
            )
        return Response({"uuid": str(user.uuid), **after})


class StaffVerificationDecisionView(StaffWriteView):
    """POST /staff/verifications/<uuid>/decision {decision, reason}. Human decision only."""

    required_permission = "verification.decide"
    step_up_action = "verification.decide"

    @sensitive("verification.decide", action="staff.verifications.decide")
    def post(self, request, uuid):
        data = VerificationDecisionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        approve = data.validated_data["decision"] == "approve"
        with transaction.atomic():
            case = get_object_or_404(
                VerificationCase.objects.select_for_update(of=("self",)).select_related("user"),
                uuid=uuid,
            )
            if case.user_id == request.user.pk:
                raise PermissionDenied("You cannot decide your own verification.")
            if case.status != VerificationStatus.PENDING:
                raise Conflict()
            before = {"status": case.status, "tier": case.tier}
            # Spec 09: the decision and its reason go through the KycProvider seam (manual staff
            # decision only). The user reads the reason on their verification page.
            from apps.trust import kyc

            kyc.get_provider().record_decision(
                case, approve=approve, reason=request.staff_action.reason, staff=request.user
            )
            after = {"status": case.status, "tier": case.tier}
            self._audit(
                request,
                resource_type="verification_case",
                resource_id=case.uuid,
                before=before,
                after=after,
            )
        return Response({"uuid": str(case.uuid), **after})


class StaffEngineListView(APIView):
    """GET /staff/engines: every registered engine with last run, 24 h success rate, p95, dead
    letters. Read-only; each read writes an audit row."""

    permission_classes = [IsStaffWithPermission]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "staff_read"
    required_permission = "config.manage"

    @extend_schema(tags=["staff"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        rows = engine_overview()
        audit.record(
            "staff.engines.list",
            resource_type="engine",
            after={"count": len(rows)},
            actor=request.user,
            ip=request.META.get("REMOTE_ADDR") or None,
        )
        return Response({"engines": rows})


class StaffEngineRunViewSet(StaffReadViewSet):
    required_permission = "config.manage"
    audit_name = "engine_runs"
    resource_type = "engine_run"
    list_serializer_class = StaffEngineRunSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = EngineRun.objects.order_by("-created_at", "pk")
        if p.get("engine"):
            qs = qs.filter(engine=p["engine"][:128])
        if p.get("status") in RunStatus.values:
            qs = qs.filter(status=p["status"])
        return qs


class StaffEngineRunRetryView(StaffWriteView):
    """POST /staff/engine-runs/<uuid>/retry {reason}. Re-queues a failed run."""

    required_permission = "config.manage"
    step_up_action = "engine.retry"

    @extend_schema(tags=["staff"], request=ReasonSerializer, responses={200: OpenApiTypes.OBJECT})
    @sensitive("config.manage", action="staff.engine_runs.retry")
    def post(self, request, uuid):
        data = ReasonSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            run = get_object_or_404(EngineRun.objects.select_for_update(), uuid=uuid)
            if run.status not in (RunStatus.FAILED_PERMANENT, RunStatus.FAILED_RETRYABLE):
                raise Conflict()
            before = {"status": run.status, "attempts": run.attempts}
            engine_runner.retry_run(run)
            self._audit(
                request,
                resource_type="engine_run",
                resource_id=run.uuid,
                before=before,
                after={"status": RunStatus.QUEUED},
            )
        run.refresh_from_db()
        return Response({"uuid": str(run.uuid), "status": run.status})
