"""
Read-only staff API (FRL-ADM-01). Mounted under /api/v1/staff/.

Every list and detail read writes an AuditLog row (actor = request.user). The row holds the
filter NAMES and the result count, never the filter values, so searches for an email do not
copy that email into the audit table. No write methods exist on any view set.
"""

from __future__ import annotations

import uuid as uuid_lib
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import VerificationCase
from apps.core import audit
from apps.core.models import AuditLog
from apps.core.pagination import EnvelopePageNumberPagination
from apps.engagement.models import ClientRequest, ContractRecord, Dispute
from apps.finance.models import LedgerEntry

from .permissions import IsStaffWithPermission
from .serializers import (
    StaffAuditSerializer,
    StaffBriefDetailSerializer,
    StaffBriefListSerializer,
    StaffContractDetailSerializer,
    StaffContractListSerializer,
    StaffDisputeDetailSerializer,
    StaffDisputeListSerializer,
    StaffUserSerializer,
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
        p = self.request.query_params
        qs = Dispute.objects.select_related("project", "opened_by").order_by("-created_at", "pk")
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        project = _uuid_param(p, "project")
        if project:
            qs = qs.filter(project__uuid=project)
        return qs


class StaffAuditViewSet(StaffReadViewSet):
    required_permission = "audit.read"
    audit_name = "audit"
    resource_type = "audit_log"
    list_serializer_class = StaffAuditSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = AuditLog.objects.all().order_by("-created_at", "pk")
        if p.get("actor"):
            qs = qs.filter(actor_id=p["actor"])
        if p.get("action"):
            qs = qs.filter(action__startswith=p["action"][:128])
        if p.get("resource_type"):
            qs = qs.filter(resource_type=p["resource_type"])
        start = _date_param(p, "date_from")
        end = _date_param(p, "date_to")
        if start:
            qs = qs.filter(created_at__date__gte=start)
        if end:
            qs = qs.filter(created_at__date__lte=end)
        return qs
