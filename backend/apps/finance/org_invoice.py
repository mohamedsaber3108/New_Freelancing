"""Monthly consolidated invoice for an organization (Spec 11 req 4.5).

It is a statement, not a new legal document: it takes no number from the gap-free invoice
sequence and issues nothing to a tax authority. It lists the invoices that already exist (each
with its own number) for milestones of the organization's projects, issued in the month, with
totals per currency.
"""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from datetime import date
from decimal import Decimal

from django.http import HttpResponse
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core import audit
from apps.core.authz import has_org_permission

from .models import Invoice

ZERO = Decimal("0.00")


def consolidated(org, year: int, month: int) -> dict:
    from apps.engagement.models import Milestone

    milestone_ids = Milestone.objects.filter(project__organization=org).values_list(
        "uuid", flat=True
    )
    invoices = list(
        Invoice.objects.filter(
            milestone_uuid__in=list(milestone_ids),
            issued_at__year=year,
            issued_at__month=month,
        ).order_by("issued_at", "sequence")
    )
    totals: dict[str, Decimal] = defaultdict(lambda: ZERO)
    for inv in invoices:
        totals[inv.currency] += inv.amount
    return {
        "organization": org.name,
        "period": f"{year}-{month:02d}",
        "legalDocument": False,
        "lines": [
            {
                "number": i.number,
                "date": i.issued_at.isoformat() if i.issued_at else None,
                "project": i.project,
                "kind": i.kind,
                "amount": str(i.amount),
                "currency": i.currency,
                "status": i.status,
            }
            for i in invoices
        ],
        "totals": [{"currency": c, "amount": str(v)} for c, v in sorted(totals.items())],
    }


def _safe(v) -> str:
    t = str(v)
    return "'" + t if t[:1] in ("=", "+", "-", "@") else t


def to_csv(data: dict) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["number", "date", "project", "kind", "amount", "currency", "status"])
    for ln in data["lines"]:
        w.writerow(
            [
                ln["number"],
                ln["date"],
                _safe(ln["project"]),
                ln["kind"],
                ln["amount"],
                ln["currency"],
                ln["status"],
            ]
        )
    return out.getvalue()


@extend_schema(tags=["finance"], responses={200: OpenApiResponse(description="Consolidated")})
class ConsolidatedInvoiceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, org_uuid):
        from apps.organizations.models import MembershipStatus, Organization

        org = Organization.objects.filter(
            uuid=org_uuid,
            memberships__user=request.user,
            memberships__status=MembershipStatus.ACTIVE,
        ).first()
        if org is None:
            raise NotFound("Organization not found.")
        if not has_org_permission(request.user, org.id, "invoice.read"):
            raise PermissionDenied("Not permitted: invoice.read.")
        today = date.today()
        try:
            year = int(request.query_params.get("year", today.year))
            month = int(request.query_params.get("month", today.month))
            if not (1 <= month <= 12 and 2000 <= year <= 2100):
                raise ValueError
        except ValueError:
            raise ValidationError("year and month must be valid numbers.") from None
        data = consolidated(org, year, month)
        if request.query_params.get("export") == "csv":
            audit.record(
                "invoice.consolidated.exported",
                resource_type="organization",
                resource_id=str(org.uuid),
                actor=request.user,
            )
            resp = HttpResponse(to_csv(data), content_type="text/csv; charset=utf-8")
            resp["Content-Disposition"] = f'attachment; filename="invoices-{year}-{month:02d}.csv"'
            return resp
        return Response(data)
