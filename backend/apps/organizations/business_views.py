"""Business OS API (Spec 11 req 4). Every route is scoped to one organization the caller belongs to.

A caller who is not an active member gets 404 (the organization is not revealed). A member
without the permission gets 403.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers as drf
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core import audit
from apps.core.authz import has_org_permission

from . import business
from .models import (
    ApprovalPolicy,
    ApprovalRequest,
    Budget,
    BudgetScope,
    MembershipStatus,
    Organization,
    PrivatePoolEntry,
)


def _org_for(user, org_uuid) -> Organization:
    org = Organization.objects.filter(
        uuid=org_uuid,
        memberships__user=user,
        memberships__status=MembershipStatus.ACTIVE,
    ).first()
    if org is None:
        raise NotFound("Organization not found.")
    return org


def _need(user, org, permission: str) -> None:
    if not has_org_permission(user, org.id, permission):
        raise PermissionDenied(f"Not permitted: {permission}.")


def _money(value, field: str) -> Decimal:
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValidationError({field: "Enter a number."}) from None
    if not d.is_finite() or d <= 0 or d >= Decimal("1e12"):
        raise ValidationError({field: "Enter an amount above zero."})
    return d.quantize(Decimal("0.01"))


def _policy_json(p: ApprovalPolicy) -> dict:
    return {
        "id": str(p.uuid),
        "action": p.action,
        "threshold": str(p.threshold),
        "currency": p.currency,
        "approverRoles": p.approver_roles,
        "isActive": p.is_active,
    }


def _request_json(r: ApprovalRequest) -> dict:
    return {
        "id": str(r.uuid),
        "action": r.action,
        "reference": r.reference,
        "amount": str(r.amount),
        "currency": r.currency,
        "status": r.status,
        "requestedBy": r.requested_by.email if r.requested_by else None,
        "decidedBy": r.decided_by.email if r.decided_by else None,
        "decidedAt": r.decided_at.isoformat() if r.decided_at else None,
        "note": r.decision_note,
        "createdAt": r.created_at.isoformat(),
        "approverRoles": (r.policy.approver_roles if r.policy else []),
    }


class _PolicyIn(drf.Serializer):
    threshold = drf.CharField()
    currency = drf.RegexField(r"^[A-Z]{3}$", default="EGP")
    approverRoles = drf.ListField(child=drf.CharField(max_length=64), min_length=1, max_length=8)


@extend_schema(tags=["organizations"], responses={200: OpenApiResponse(description="policies")})
class ApprovalPoliciesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, org_uuid):
        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "finance.read")
        rows = ApprovalPolicy.objects.filter(organization=org)
        return Response({"results": [_policy_json(p) for p in rows]})

    @extend_schema(request=_PolicyIn)
    def post(self, request, org_uuid):
        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "finance.manage")
        s = _PolicyIn(data=request.data)
        s.is_valid(raise_exception=True)
        roles = set(s.validated_data["approverRoles"])
        known = set(org.roles.values_list("key", flat=True))
        if not roles <= known:
            raise ValidationError({"approverRoles": "Unknown role for this organization."})
        p = ApprovalPolicy.objects.create(
            organization=org,
            threshold=_money(s.validated_data["threshold"], "threshold"),
            currency=s.validated_data["currency"],
            approver_roles=sorted(roles),
        )
        audit.record(
            "approval.policy.created",
            resource_type="approval_policy",
            resource_id=str(p.uuid),
            after=_policy_json(p),
            actor=request.user,
        )
        return Response(_policy_json(p), status=status.HTTP_201_CREATED)


@extend_schema(tags=["organizations"], responses={204: None})
class ApprovalPolicyDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, org_uuid, policy_uuid):
        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "finance.manage")
        p = ApprovalPolicy.objects.filter(organization=org, uuid=policy_uuid).first()
        if p is None:
            raise NotFound("Policy not found.")
        p.is_active = False
        p.save(update_fields=["is_active", "updated_at"])
        audit.record(
            "approval.policy.disabled",
            resource_type="approval_policy",
            resource_id=str(p.uuid),
            actor=request.user,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=["organizations"], responses={200: OpenApiResponse(description="requests")})
class ApprovalRequestsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, org_uuid):
        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "finance.read")
        qs = ApprovalRequest.objects.filter(organization=org).select_related(
            "policy", "requested_by", "decided_by"
        )
        if request.query_params.get("status"):
            qs = qs.filter(status=request.query_params["status"])
        return Response({"results": [_request_json(r) for r in qs[:200]]})


class _DecisionIn(drf.Serializer):
    note = drf.CharField(max_length=500, required=False, allow_blank=True, default="")


@extend_schema(
    tags=["organizations"], request=_DecisionIn, responses={200: OpenApiResponse(description="ok")}
)
class ApprovalDecisionView(APIView):
    permission_classes = [IsAuthenticated]
    approve = True

    def post(self, request, request_uuid):
        s = _DecisionIn(data=request.data)
        s.is_valid(raise_exception=True)
        req = business.decide(request_uuid, request.user, self.approve, s.validated_data["note"])
        return Response(_request_json(req))


class ApprovalRejectView(ApprovalDecisionView):
    approve = False


class _BudgetIn(drf.Serializer):
    name = drf.CharField(max_length=160)
    amount = drf.CharField()
    currency = drf.RegexField(r"^[A-Z]{3}$", default="EGP")
    scope = drf.ChoiceField(choices=BudgetScope.values, default="organization")
    projectId = drf.UUIDField(required=False)
    period = drf.ChoiceField(choices=["monthly", "quarterly", "total"], default="monthly")
    alertPct = drf.IntegerField(min_value=1, max_value=100, default=80)
    hardStop = drf.BooleanField(default=True)
    hardStopPct = drf.IntegerField(min_value=1, max_value=200, default=100)


@extend_schema(tags=["organizations"], responses={200: OpenApiResponse(description="budgets")})
class BudgetsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, org_uuid):
        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "finance.read")
        budgets = list(
            Budget.objects.filter(organization=org, is_active=True).select_related("project")
        )
        rows = business.spend_rows(org)  # one ledger read for all budgets
        return Response({"results": [business.budget_status(b, rows=rows) for b in budgets]})

    @extend_schema(request=_BudgetIn)
    def post(self, request, org_uuid):
        from apps.engagement.models import Project

        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "finance.manage")
        s = _BudgetIn(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        if d["alertPct"] > d["hardStopPct"]:
            raise ValidationError({"alertPct": "The alert must come before the hard stop."})
        project = None
        if d["scope"] == BudgetScope.PROJECT:
            # The project must belong to this organization: a uuid from another one is a 404.
            project = Project.objects.filter(organization=org, uuid=d.get("projectId")).first()
            if project is None:
                raise NotFound("Project not found.")
        b = Budget.objects.create(
            organization=org,
            scope=d["scope"],
            project=project,
            name=d["name"],
            amount=_money(d["amount"], "amount"),
            currency=d["currency"],
            period=d["period"],
            alert_pct=d["alertPct"],
            hard_stop=d["hardStop"],
            hard_stop_pct=d["hardStopPct"],
        )
        audit.record(
            "budget.created", resource_type="budget", resource_id=str(b.uuid), actor=request.user
        )
        return Response(business.budget_status(b), status=status.HTTP_201_CREATED)


def _pool_json(e: PrivatePoolEntry) -> dict:
    p = e.provider
    return {
        "id": str(e.uuid),
        "providerId": str(p.uuid),
        "name": p.name,
        "headline": p.headline,
        "tags": e.tags,
        "note": e.note,
    }


class _PoolIn(drf.Serializer):
    providerId = drf.UUIDField()
    tags = drf.ListField(child=drf.CharField(max_length=40), max_length=10, default=list)
    note = drf.CharField(max_length=500, required=False, allow_blank=True, default="")


@extend_schema(tags=["organizations"], responses={200: OpenApiResponse(description="pool")})
class PrivatePoolView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, org_uuid):
        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "talentpool.manage")
        rows = PrivatePoolEntry.objects.filter(organization=org).select_related("provider")
        return Response({"results": [_pool_json(e) for e in rows]})

    @extend_schema(request=_PoolIn)
    def post(self, request, org_uuid):
        from apps.talent.models import ProfileVisibility, Provider

        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "talentpool.manage")
        s = _PoolIn(data=request.data)
        s.is_valid(raise_exception=True)
        provider = Provider.objects.filter(
            uuid=s.validated_data["providerId"], visibility=ProfileVisibility.MARKETPLACE
        ).first()
        if provider is None:
            raise NotFound("Provider not found.")
        try:
            entry, _ = PrivatePoolEntry.objects.update_or_create(
                organization=org,
                provider=provider,
                defaults={
                    "tags": [t.strip() for t in s.validated_data["tags"] if t.strip()],
                    "note": s.validated_data["note"],
                    "added_by": request.user,
                },
            )
        except IntegrityError:  # lost a race: the entry exists
            entry = PrivatePoolEntry.objects.get(organization=org, provider=provider)
        return Response(_pool_json(entry), status=status.HTTP_201_CREATED)


@extend_schema(tags=["organizations"], responses={204: None})
class PrivatePoolEntryView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, org_uuid, entry_uuid):
        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "talentpool.manage")
        deleted, _ = PrivatePoolEntry.objects.filter(organization=org, uuid=entry_uuid).delete()
        if not deleted:
            raise NotFound("Entry not found.")
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=["organizations"], responses={200: OpenApiResponse(description="results")})
class PrivatePoolSearchView(APIView):
    """Search providers by name, headline or skill. Members of the private pool come first."""

    permission_classes = [IsAuthenticated]

    def get(self, request, org_uuid):
        from django.db.models import Q

        from apps.talent.models import ProfileVisibility, Provider

        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "talent.search")
        q = (request.query_params.get("q") or "").strip()[:80]
        pool = {
            e.provider_id: e
            for e in PrivatePoolEntry.objects.filter(organization=org).select_related("provider")
        }
        qs = Provider.objects.filter(visibility=ProfileVisibility.MARKETPLACE)
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(headline__icontains=q) | Q(title__icontains=q))
        found = list(qs.order_by("-rating")[:50])
        in_pool = [p for p in found if p.id in pool]
        # A pool member that the text query did not match is still shown when the query is empty.
        if not q:
            seen = {p.id for p in in_pool}
            in_pool += [e.provider for pid, e in pool.items() if pid not in seen]
        rest = [p for p in found if p.id not in pool]
        out = [
            {
                "providerId": str(p.uuid),
                "name": p.name,
                "headline": p.headline,
                "rating": p.rating,
                "inPool": p.id in pool,
                "tags": pool[p.id].tags if p.id in pool else [],
            }
            for p in in_pool + rest
        ]
        return Response({"results": out, "poolFirst": True, "poolSize": len(pool)})


def _window(request):
    def parse(name):
        raw = request.query_params.get(name)
        if not raw:
            return None
        try:
            return timezone.make_aware(datetime.strptime(raw, "%Y-%m-%d"))
        except ValueError:
            raise ValidationError({name: "Use YYYY-MM-DD."}) from None

    return parse("from"), parse("to")


@extend_schema(tags=["organizations"], responses={200: OpenApiResponse(description="spend")})
class SpendAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, org_uuid):
        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "finance.read")
        since, until = _window(request)
        rows = business.spend_rows(org, since=since, until=until)
        return Response(
            {
                "total": [
                    {
                        "currency": c,
                        "amount": str(sum(r["amount"] for r in rows if r["currency"] == c)),
                    }
                    for c in sorted({r["currency"] for r in rows})
                ],
                "byProvider": business.spend_by(rows, "provider"),
                "byCategory": business.spend_by(rows, "category"),
                "byProject": business.spend_by(rows, "project"),
                "byMonth": business.spend_by(rows, "month"),
                "teamBreakdown": None,  # projects have no team link yet: nothing is invented
            }
        )


@extend_schema(tags=["organizations"], responses={200: OpenApiResponse(description="csv")})
class SpendCsvView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, org_uuid):
        org = _org_for(request.user, org_uuid)
        _need(request.user, org, "finance.read")
        since, until = _window(request)
        rows = business.spend_rows(org, since=since, until=until)
        audit.record(
            "spend.exported",
            resource_type="organization",
            resource_id=str(org.uuid),
            actor=request.user,
        )
        resp = HttpResponse(business.spend_csv(rows), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = 'attachment; filename="spend.csv"'
        return resp
