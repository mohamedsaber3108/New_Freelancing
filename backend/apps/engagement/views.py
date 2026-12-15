"""
Commercial & Delivery APIs matching the frontend orgService, freelancerService (projects/
proposals), platformService (contracts), and engagementService (interview/proposal).

Ownership/tenant filtered: users see their own projects/requests/disputes/contracts (and
their organization's). Reads return empty lists when there is no data (never fake data).
"""

from __future__ import annotations

import uuid as uuidlib

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core import audit
from apps.core.authz import has_org_permission, visible_requests
from apps.core.events import emit

from . import assemblers, builders
from .models import ClientRequest, ContractRecord, Dispute, Integration, Procurement, Project


def _list(results):
    return {"count": len(results), "next": None, "previous": None, "results": results}


def _visible_request(user, request_id):
    """A request the user owns or shares through an organization. Else None (the view gives 404)."""
    try:
        return visible_requests(user).filter(uuid=request_id).first()
    except (ValueError, DjangoValidationError):
        return None


def _may_answer(user, r) -> bool:
    if r.owner_user_id == user.id:
        return True
    return bool(
        r.organization_id and has_org_permission(user, r.organization_id, "engagement.create")
    )


def _org_ids(user):
    from apps.organizations.models import Membership

    return list(
        Membership.objects.filter(user=user, status="active").values_list(
            "organization_id", flat=True
        )
    )


def _my_projects(user):
    return (
        Project.objects.filter(Q(client_user=user) | Q(organization_id__in=_org_ids(user)))
        .prefetch_related(
            "milestones",
            "deliverables",
            "change_requests",
            "risks",
            "qa_checks",
            "task_columns__cards__milestone",
        )
        .select_related("contract", "order", "outcome")
        .distinct()
    )


# ── engagementService: interview / proposal ──────────────────────────────────
@extend_schema(
    tags=["engagement"],
    request=inline_serializer(
        name="InterviewRequest", fields={"candidate": drf.DictField(), "brief": drf.DictField()}
    ),
    responses={200: OpenApiResponse(description="InterviewKit")},
)
class InterviewView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data or {}
        return Response(builders.interview_kit(data.get("candidate", {}), data.get("brief", {})))


@extend_schema(
    tags=["engagement"],
    request=inline_serializer(
        name="ProposalRequest",
        fields={
            "candidate": drf.DictField(),
            "brief": drf.DictField(),
            "blueprint": drf.DictField(),
        },
    ),
    responses={200: OpenApiResponse(description="ProposalDraft")},
)
class ProposalView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data or {}
        return Response(
            builders.proposal_draft(
                data.get("candidate", {}), data.get("brief", {}), data.get("blueprint", {})
            )
        )


# ── orgService: requests ─────────────────────────────────────────────────────
@extend_schema(tags=["org"], responses={200: OpenApiResponse(description="ClientRequest list")})
class OrgRequestsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = ClientRequest.objects.filter(
            Q(owner_user=request.user) | Q(organization_id__in=_org_ids(request.user))
        ).distinct()
        return Response(_list([assemblers.client_request(r) for r in qs]))


@extend_schema(tags=["org"], responses={200: OpenApiResponse(description="ClientRequest")})
class OrgRequestDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, request_id):
        r = _visible_request(request.user, request_id)
        if not r:
            raise NotFound("Request not found.")
        return Response(assemblers.client_request(r))


@extend_schema(
    tags=["org"],
    request=inline_serializer(
        name="AnswerClarificationRequest",
        fields={"id": drf.CharField(), "questionId": drf.CharField(), "answer": drf.CharField()},
    ),
    responses={200: OpenApiResponse(description="ClientRequest")},
)
class OrgRequestAnswerView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data or {}
        r = _visible_request(request.user, data.get("id"))
        if not r:
            raise NotFound("Request not found.")
        if not _may_answer(request.user, r):
            raise PermissionDenied("You cannot answer for this request.")
        clarifications = r.clarifications or []
        for c in clarifications:
            if c.get("id") == data.get("questionId"):
                c["answer"] = data.get("answer", "")
        r.clarifications = clarifications
        r.save(update_fields=["clarifications", "updated_at"])
        emit(
            "request.clarified",
            "client_request",
            str(r.uuid),
            {"questionId": data.get("questionId")},
        )
        return Response(assemblers.client_request(r))


# ── orgService: projects ─────────────────────────────────────────────────────
@extend_schema(tags=["org"], responses={200: OpenApiResponse(description="ProjectWorkspace list")})
class OrgProjectsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            _list([assemblers.project_workspace(p) for p in _my_projects(request.user)])
        )


@extend_schema(tags=["org"], responses={200: OpenApiResponse(description="ProjectWorkspace")})
class OrgProjectDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        p = _my_projects(request.user).filter(uuid=project_id).first()
        if not p:
            raise NotFound("Project not found.")
        return Response(assemblers.project_workspace(p))


# ── orgService: disputes ─────────────────────────────────────────────────────
@extend_schema(tags=["org"], responses={200: OpenApiResponse(description="Dispute list")})
class OrgDisputesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Dispute.objects.filter(
            Q(opened_by=request.user) | Q(project__in=_my_projects(request.user))
        ).distinct()
        return Response(_list([assemblers.dispute(d) for d in qs]))


@extend_schema(
    tags=["org"],
    request=inline_serializer(
        name="OpenDisputeRequest", fields={"project": drf.CharField(), "reason": drf.CharField()}
    ),
    responses={200: OpenApiResponse(description="Dispute")},
)
class OrgDisputeOpenView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data or {}
        project = _my_projects(request.user).filter(uuid=data.get("project")).first()
        d = Dispute.objects.create(
            project=project,
            opened_by=request.user,
            project_label=(project.name if project else data.get("project", "")),
            reason=data.get("reason", ""),
            status="open",
            timeline=[
                {
                    "id": uuidlib.uuid4().hex,
                    "title": "Dispute opened",
                    "at": "",
                    "detail": data.get("reason", ""),
                }
            ],
        )
        emit("dispute.opened", "dispute", str(d.uuid), {"project": data.get("project")})
        audit.record("dispute.opened", resource_type="dispute", resource_id=str(d.uuid))
        return Response(assemblers.dispute(d))


# ── orgService: integrations ─────────────────────────────────────────────────
@extend_schema(tags=["org"], responses={200: OpenApiResponse(description="Integration list")})
class OrgIntegrationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Integration.objects.filter(organization_id__in=_org_ids(request.user))
        return Response(_list([assemblers.integration(i) for i in qs]))


@extend_schema(
    tags=["org"],
    request=inline_serializer(name="ToggleIntegrationRequest", fields={"id": drf.CharField()}),
    responses={200: OpenApiResponse(description="Integration")},
)
class OrgIntegrationToggleView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.utils import timezone

        i = Integration.objects.filter(
            external_id=request.data.get("id"), organization_id__in=_org_ids(request.user)
        ).first()
        if not i:
            raise NotFound("Integration not found.")
        if i.status == "connected":
            i.status = "available"
            i.connected_at = None
        else:
            i.status = "connected"
            i.connected_at = timezone.now()
        i.save(update_fields=["status", "connected_at", "updated_at"])
        return Response(assemblers.integration(i))


# ── orgService: members / org / procurement ──────────────────────────────────
@extend_schema(tags=["org"], responses={200: OpenApiResponse(description="OrgMember list")})
class OrgMembersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.organizations.models import Membership

        qs = Membership.objects.filter(organization_id__in=_org_ids(request.user)).select_related(
            "user", "role"
        )
        results = [
            {
                "id": str(m.uuid),
                "name": m.user.get_full_name() or m.user.email,
                "email": m.user.email,
                "role": m.role.key,
                "department": "",
                "team": "",
                "status": m.status,
                "permissions": m.role.permissions or [],
            }
            for m in qs
        ]
        return Response(_list(results))


@extend_schema(
    tags=["org"],
    request=inline_serializer(
        name="InviteMemberRequest",
        fields={
            "name": drf.CharField(),
            "email": drf.EmailField(),
            "role": drf.CharField(),
            "department": drf.CharField(),
            "team": drf.CharField(),
        },
    ),
    responses={200: OpenApiResponse(description="OrgMember")},
)
class OrgMemberInviteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data or {}
        return Response(
            {
                "id": uuidlib.uuid4().hex,
                "name": data.get("name", ""),
                "email": data.get("email", ""),
                "role": data.get("role", "member"),
                "department": data.get("department", ""),
                "team": data.get("team", ""),
                "status": "invited",
                "permissions": [],
            }
        )


@extend_schema(tags=["org"], responses={200: OpenApiResponse(description="Org structure")})
class OrgOrgView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.organizations.models import Workspace

        org_ids = _org_ids(request.user)
        workspaces = Workspace.objects.filter(organization_id__in=org_ids).select_related(
            "organization"
        )
        return Response(
            {
                "departments": [],
                "teams": [],
                "workspaces": [
                    {"id": str(w.uuid), "name": w.name, "persona": "business", "plan": "standard"}
                    for w in workspaces
                ],
            }
        )


@extend_schema(tags=["org"], responses={200: OpenApiResponse(description="Procurement")})
class OrgProcurementView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        p = Procurement.objects.filter(organization_id__in=_org_ids(request.user)).first()
        if not p:
            return Response(assemblers.procurement(Procurement()))
        return Response(assemblers.procurement(p))


@extend_schema(tags=["org"], responses={200: OpenApiResponse(description="OrgSection")})
class OrgSectionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, persona, key):
        return Response(
            {
                "key": key,
                "persona": persona,
                "title": key.replace("-", " ").replace("_", " ").title(),
                "description": "",
                "blocks": [],
            }
        )


# ── platformService: contracts ───────────────────────────────────────────────
def _my_contracts(user):
    return ContractRecord.objects.filter(
        Q(owner_user=user) | Q(organization_id__in=_org_ids(user))
    ).distinct()


@extend_schema(
    tags=["contracts"], responses={200: OpenApiResponse(description="PlatformContract list")}
)
class PlatformContractsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            _list([assemblers.platform_contract(c) for c in _my_contracts(request.user)])
        )


@extend_schema(tags=["contracts"], responses={200: OpenApiResponse(description="PlatformContract")})
class PlatformContractDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, contract_id):
        c = _my_contracts(request.user).filter(uuid=contract_id).first()
        if not c:
            raise NotFound("Contract not found.")
        return Response(assemblers.platform_contract(c))


# ── freelancerService: projects / proposals ──────────────────────────────────
def _provider_projects(user):
    return (
        Project.objects.filter(provider__owner_user=user)
        .prefetch_related("milestones", "deliverables", "risks")
        .select_related("outcome")
        .distinct()
    )


@extend_schema(
    tags=["freelancer"], responses={200: OpenApiResponse(description="FreelancerProject list")}
)
class FreelancerProjectsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            _list([assemblers.freelancer_project(p) for p in _provider_projects(request.user)])
        )


@extend_schema(
    tags=["freelancer"], responses={200: OpenApiResponse(description="FreelancerProject")}
)
class FreelancerProjectDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        p = _provider_projects(request.user).filter(uuid=project_id).first()
        if not p:
            raise NotFound("Project not found.")
        return Response(assemblers.freelancer_project(p))


@extend_schema(
    tags=["freelancer"],
    request=inline_serializer(
        name="GenerateProposalRequest",
        fields={
            "opportunityId": drf.CharField(required=False),
            "tone": drf.CharField(required=False),
        },
    ),
    responses={200: OpenApiResponse(description="ProposalDoc")},
)
class FreelancerGenerateProposalView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data or {}
        return Response(
            builders.freelancer_proposal(
                data.get("opportunityId", ""), data.get("tone", "professional")
            )
        )
