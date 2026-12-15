"""Thin views for the Freelancer growth OS (Spec 10). Logic lives in the freelancer_* modules."""

from __future__ import annotations

from datetime import date

from django.http import HttpResponse
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core import audit

from . import (
    freelancer_alerts,
    freelancer_crm,
    freelancer_earnings,
    freelancer_entitlements,
    freelancer_pricing,
    freelancer_profile,
)
from . import freelancer_projections as fp
from .models import SavedSearch

_Body = OpenApiResponse(description="JSON body")


def _body(request) -> dict:
    return request.data if isinstance(request.data, dict) else {}


# ── profile strength ─────────────────────────────────────────────────────────────────────
@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="ProfileStrength")})
class ProfileStrengthView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(freelancer_profile.strength(request.user))


# ── saved searches ───────────────────────────────────────────────────────────────────────
def _search_doc(s: SavedSearch) -> dict:
    return {
        "id": str(s.uuid),
        "name": s.name,
        "filters": s.filters,
        "alertMode": s.alert_mode,
        "active": s.active,
        "createdAt": s.created_at.isoformat(),
    }


def _alert_mode(value) -> str:
    if value not in ("instant", "digest"):
        raise ValidationError({"alertMode": "Use instant or digest."})
    return value


@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="Saved searches")})
class SavedSearchesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = SavedSearch.objects.filter(user=request.user, kind="request")
        docs = [_search_doc(s) for s in rows]
        return Response({"count": len(docs), "next": None, "previous": None, "results": docs})

    @extend_schema(request=None, responses={201: OpenApiResponse(description="Saved search")})
    def post(self, request):
        data = _body(request)
        mine = SavedSearch.objects.filter(user=request.user)
        if mine.count() >= freelancer_alerts.MAX_SEARCHES_PER_USER:
            raise ValidationError({"detail": "You have reached the limit of saved searches."})
        s = SavedSearch.objects.create(
            user=request.user,
            kind="request",
            name=str(data.get("name") or "").strip()[:120],
            filters=freelancer_alerts.clean_filters(data.get("filters")),
            alert_mode=_alert_mode(data.get("alertMode", "digest")),
        )
        audit.record(
            "freelancer.saved_search.created", resource_type="saved_search", resource_id=str(s.uuid)
        )
        return Response(_search_doc(s), status=201)


@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="Saved search")})
class SavedSearchDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _row(self, request, search_id) -> SavedSearch:
        row = SavedSearch.objects.filter(user=request.user, uuid=search_id).first()
        if row is None:
            raise NotFound("Saved search not found.")
        return row

    @extend_schema(request=None)
    def patch(self, request, search_id):
        row, data = self._row(request, search_id), _body(request)
        if "name" in data:
            row.name = str(data["name"] or "").strip()[:120]
        if "filters" in data:
            row.filters = freelancer_alerts.clean_filters(data["filters"])
        if "alertMode" in data:
            row.alert_mode = _alert_mode(data["alertMode"])
        if "active" in data:
            if not isinstance(data["active"], bool):
                raise ValidationError({"active": "Use true or false."})
            row.active = data["active"]
        row.save()
        return Response(_search_doc(row))

    def delete(self, request, search_id):
        self._row(request, search_id).delete()
        return Response({"deleted": True})


# ── entitlements and Pro ─────────────────────────────────────────────────────────────────
@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="Entitlements")})
class EntitlementsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(freelancer_entitlements.summary(request.user))


# ── pricing stats ────────────────────────────────────────────────────────────────────────
@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="PricingStat")})
class PricingStatsView(APIView):
    """Accepted-price quartiles for a request (`requestId`) or a `skill` cluster and `scope`."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.engagement.models import ClientRequest
        from apps.search.builders import OPEN_REQUEST

        q = request.query_params
        currency = q.get("currency")
        if q.get("requestId"):
            r = ClientRequest.objects.filter(uuid=q["requestId"]).first()
            if r is None or (r.status not in OPEN_REQUEST and r.owner_user_id != request.user.id):
                raise NotFound("Request not found.")
            cluster = freelancer_pricing.cluster_for(r.title, r.problem)
            scope = freelancer_pricing.scope_size(r.problem)
        else:
            cluster, scope = q.get("skill"), q.get("scope")
        return Response(freelancer_pricing.lookup(cluster, scope, currency))


# ── CRM ──────────────────────────────────────────────────────────────────────────────────
@extend_schema(tags=["freelancer"], request=None, responses={201: _Body})
class LeadCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        lead = freelancer_crm.create_lead(request.user, _body(request))
        return Response(fp.lead_doc(lead), status=201)


@extend_schema(tags=["freelancer"], request=None, responses={200: _Body})
class LeadDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, lead_id):
        lead = freelancer_crm.update_lead(request.user, lead_id, _body(request))
        return Response(fp.lead_doc(lead))

    def delete(self, request, lead_id):
        freelancer_crm.delete_lead(request.user, lead_id)
        return Response({"deleted": True})


@extend_schema(tags=["freelancer"], request=None, responses={201: _Body})
class ClientCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        row = freelancer_crm.create_client(request.user, _body(request))
        return Response(fp.client_doc(row), status=201)


@extend_schema(tags=["freelancer"], request=None, responses={200: _Body})
class ClientDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, client_id):
        row = freelancer_crm.update_client(request.user, client_id, _body(request))
        return Response(fp.client_doc(row))

    def delete(self, request, client_id):
        freelancer_crm.delete_client(request.user, client_id)
        return Response({"deleted": True})


# ── earnings ─────────────────────────────────────────────────────────────────────────────
@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="Earnings")})
class EarningsSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(freelancer_earnings.summary(request.user))


@extend_schema(tags=["freelancer"], responses={200: OpenApiResponse(description="CSV")})
class EarningsExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            year = int(request.query_params.get("year", date.today().year))
            if not 2000 <= year <= 2100:
                raise ValueError
        except ValueError:
            raise ValidationError({"year": "Use a year like 2026."}) from None
        if request.query_params.get("format") == "json":  # the web app saves the file itself
            csv_text = freelancer_earnings.export_csv(request.user, year)
            return Response({"filename": f"earnings-{year}.csv", "csv": csv_text})
        resp = HttpResponse(
            freelancer_earnings.export_csv(request.user, year), content_type="text/csv"
        )
        resp["Content-Disposition"] = f'attachment; filename="earnings-{year}.csv"'
        return resp
