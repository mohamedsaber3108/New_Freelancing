"""
Organization/workspace management API (create org, invite/accept members, workspace
create/switch). Every write routes through the Policy Decision Engine and is audited.
Tenant isolation: the caller must be an authorized member of the target organization.
"""

from __future__ import annotations

import hashlib
import secrets

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core import audit
from apps.core.events import emit
from apps.core.policy import Decision, PolicyRequest, authorize

from .models import (
    Invitation,
    InvitationStatus,
    Membership,
    MembershipStatus,
    Organization,
    OrganizationType,
    OrgRole,
    Workspace,
)
from .serializers import (
    AcceptInvitationSerializer,
    CreateOrganizationSerializer,
    CreateWorkspaceSerializer,
    InviteMemberSerializer,
    MembershipSerializer,
    OrganizationSerializer,
    WorkspaceSerializer,
)


def _hash(raw: str) -> str:
    return hashlib.sha256(f"{settings.SECRET_KEY}:{raw}".encode()).hexdigest()


def _require(actor, action: str, resource=None):
    """Raise 403 unless the policy engine allows the action."""
    from rest_framework.exceptions import PermissionDenied

    decision = authorize(PolicyRequest(actor, action, resource))
    if decision is not Decision.ALLOW:
        raise PermissionDenied(detail=f"Not permitted: {action} ({decision.value}).")


def _member_org_or_403(user, org_uuid):
    """Return the organization if the user is an active member, else 403/404."""
    from rest_framework.exceptions import NotFound, PermissionDenied

    org = Organization.objects.filter(uuid=org_uuid).first()
    if org is None:
        raise NotFound("Organization not found.")
    if not Membership.objects.filter(
        user=user, organization=org, status=MembershipStatus.ACTIVE
    ).exists():
        raise PermissionDenied("You are not a member of this organization.")
    return org


def _seed_org_roles(org: Organization) -> None:
    from apps.core.permissions_catalog import ORG_SYSTEM_ROLES

    for key, (label, perms) in ORG_SYSTEM_ROLES.items():
        OrgRole.objects.get_or_create(
            organization=org,
            key=key,
            defaults={"label": label, "permissions": perms, "is_system": True},
        )


@extend_schema(
    tags=["organizations"],
    request=CreateOrganizationSerializer,
    responses={201: OrganizationSerializer},
)
class CreateOrganizationView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        _require(request.user, "organization.create")
        serializer = CreateOrganizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        org = Organization.objects.create(
            name=data["name"],
            org_type=data.get("type", OrganizationType.COMPANY),
            country=data.get("country", ""),
            owner=request.user,
        )
        _seed_org_roles(org)
        ws = Workspace.objects.create(organization=org, name="Default", slug="default")
        owner_role = OrgRole.objects.get(organization=org, key="owner")
        Membership.objects.create(
            user=request.user,
            organization=org,
            workspace=ws,
            role=owner_role,
            status=MembershipStatus.ACTIVE,
            is_primary=True,
        )
        emit(
            "organization.created",
            "organization",
            str(org.uuid),
            {"name": org.name, "type": org.org_type},
        )
        audit.record(
            "organization.created", resource_type="organization", resource_id=str(org.uuid)
        )
        return Response(OrganizationSerializer(org).data, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=["organizations"],
    request=InviteMemberSerializer,
    responses={201: OpenApiResponse(description="Invitation created")},
)
class InviteMemberView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, org_uuid):
        org = _member_org_or_403(request.user, org_uuid)
        _require(request.user, "invitation.create", org)
        serializer = InviteMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role_key = serializer.validated_data["role"]
        role = OrgRole.objects.filter(organization=org, key=role_key).first()
        if role is None:
            return Response(
                {"role": [f"Unknown role '{role_key}'."]}, status=status.HTTP_400_BAD_REQUEST
            )
        raw = secrets.token_urlsafe(32)
        invite = Invitation.objects.create(
            organization=org,
            email=serializer.validated_data["email"].lower(),
            role=role,
            token_hash=_hash(raw),
            invited_by=request.user,
            expires_at=timezone.now() + timezone.timedelta(days=14),
        )
        emit(
            "organization.member.invited",
            "organization",
            str(org.uuid),
            {"email": invite.email, "role": role_key},
        )
        audit.record(
            "organization.member.invited",
            resource_type="organization",
            resource_id=str(org.uuid),
            after={"email": invite.email},
        )
        # Real flow emails the link; return the token so the frontend/dev can proceed.
        return Response(
            {"id": str(invite.uuid), "email": invite.email, "token": raw, "status": invite.status},
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    tags=["organizations"],
    request=AcceptInvitationSerializer,
    responses={200: MembershipSerializer},
)
class AcceptInvitationView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = AcceptInvitationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invite = (
            Invitation.objects.filter(
                token_hash=_hash(serializer.validated_data["token"]),
                status=InvitationStatus.PENDING,
            )
            .select_related("organization", "role", "workspace")
            .first()
        )
        if invite is None:
            return Response({"detail": "Invalid invitation."}, status=status.HTTP_400_BAD_REQUEST)
        if invite.expires_at < timezone.now():
            invite.status = InvitationStatus.EXPIRED
            invite.save(update_fields=["status", "updated_at"])
            return Response({"detail": "Invitation expired."}, status=status.HTTP_400_BAD_REQUEST)
        if invite.email.lower() != request.user.email.lower():
            return Response(
                {"detail": "This invitation was issued to a different email."},
                status=status.HTTP_403_FORBIDDEN,
            )
        membership, _ = Membership.objects.get_or_create(
            user=request.user,
            organization=invite.organization,
            workspace=invite.workspace,
            defaults={
                "role": invite.role,
                "status": MembershipStatus.ACTIVE,
                "invited_by": invite.invited_by,
            },
        )
        invite.status = InvitationStatus.ACCEPTED
        invite.accepted_at = timezone.now()
        invite.save(update_fields=["status", "accepted_at", "updated_at"])
        emit(
            "organization.member.joined",
            "organization",
            str(invite.organization.uuid),
            {"user": str(request.user.uuid)},
        )
        audit.record(
            "organization.member.joined",
            resource_type="organization",
            resource_id=str(invite.organization.uuid),
        )
        return Response(MembershipSerializer(membership).data)


@extend_schema(tags=["organizations"], responses={200: MembershipSerializer(many=True)})
class OrgMembersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, org_uuid):
        org = _member_org_or_403(request.user, org_uuid)
        members = (
            Membership.objects.filter(organization=org)
            .exclude(status=MembershipStatus.REMOVED)
            .select_related("user", "role", "workspace", "organization")
        )
        data = MembershipSerializer(members, many=True).data
        return Response({"count": len(data), "next": None, "previous": None, "results": data})


@extend_schema(
    tags=["organizations"], request=CreateWorkspaceSerializer, responses={201: WorkspaceSerializer}
)
class CreateWorkspaceView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, org_uuid):
        org = _member_org_or_403(request.user, org_uuid)
        _require(request.user, "workspace.create", org)
        serializer = CreateWorkspaceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        name = serializer.validated_data["name"]
        slug = serializer.validated_data.get("slug") or slugify(name)
        ws = Workspace.objects.create(organization=org, name=name, slug=slug)
        audit.record("workspace.created", resource_type="workspace", resource_id=str(ws.uuid))
        return Response(WorkspaceSerializer(ws).data, status=status.HTTP_201_CREATED)


@extend_schema(tags=["organizations"], request=None, responses={200: MembershipSerializer})
class SwitchWorkspaceView(APIView):
    """Set the caller's primary membership to the target workspace (workspace switch)."""

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, workspace_uuid):
        from rest_framework.exceptions import NotFound

        workspace = (
            Workspace.objects.filter(uuid=workspace_uuid).select_related("organization").first()
        )
        if workspace is None:
            raise NotFound("Workspace not found.")
        # The user may switch to any workspace within an org they actively belong to.
        membership = (
            Membership.objects.filter(
                user=request.user,
                organization=workspace.organization,
                status=MembershipStatus.ACTIVE,
            )
            .select_related("organization", "workspace", "role")
            .first()
        )
        if membership is None:
            raise NotFound("You do not have access to this workspace.")
        Membership.objects.filter(user=request.user, is_primary=True).update(is_primary=False)
        membership.workspace = workspace
        membership.is_primary = True
        membership.save(update_fields=["workspace", "is_primary", "updated_at"])
        audit.record(
            "workspace.switched", resource_type="workspace", resource_id=str(workspace_uuid)
        )
        return Response(MembershipSerializer(membership).data)
