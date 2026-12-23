"""Organization/workspace API (M0 foundation: read the caller's memberships/workspaces).

Tenant isolation: results are always scoped to the authenticated user's memberships —
never to a client-supplied organization id.
"""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework.generics import ListAPIView

from .models import Membership, Organization, Workspace
from .serializers import MembershipSerializer, OrganizationSerializer, WorkspaceSerializer


@extend_schema(tags=["organizations"])
class MyMembershipsView(ListAPIView):
    serializer_class = MembershipSerializer
    queryset = Membership.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Membership.objects.none()
        return (
            Membership.objects.filter(user=self.request.user)
            .exclude(status="removed")
            .select_related("organization", "workspace", "role", "user")
            .order_by("-is_primary", "-created_at")
        )


@extend_schema(tags=["organizations"])
class MyOrganizationsView(ListAPIView):
    serializer_class = OrganizationSerializer
    queryset = Organization.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Organization.objects.none()
        org_ids = (
            Membership.objects.filter(user=self.request.user)
            .exclude(status="removed")
            .values_list("organization_id", flat=True)
        )
        return Organization.objects.filter(id__in=org_ids).order_by("name")


@extend_schema(tags=["organizations"])
class MyWorkspacesView(ListAPIView):
    serializer_class = WorkspaceSerializer
    queryset = Workspace.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Workspace.objects.none()
        org_ids = (
            Membership.objects.filter(user=self.request.user)
            .exclude(status="removed")
            .values_list("organization_id", flat=True)
        )
        return Workspace.objects.filter(organization_id__in=org_ids, is_active=True).select_related(
            "organization"
        )
