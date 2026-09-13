"""Organization routes (mounted under /api/v1/)."""

from django.urls import path

from .management_views import (
    AcceptInvitationView,
    CreateOrganizationView,
    CreateWorkspaceView,
    InviteMemberView,
    OrgMembersView,
    SwitchWorkspaceView,
)
from .views import MyMembershipsView, MyOrganizationsView, MyWorkspacesView

urlpatterns = [
    # Read (caller-scoped)
    path("organizations", MyOrganizationsView.as_view(), name="my-organizations"),
    path("workspaces", MyWorkspacesView.as_view(), name="my-workspaces"),
    path("memberships", MyMembershipsView.as_view(), name="my-memberships"),
    # Management
    path("organizations/create", CreateOrganizationView.as_view(), name="org-create"),
    path("organizations/<uuid:org_uuid>/members", OrgMembersView.as_view(), name="org-members"),
    path(
        "organizations/<uuid:org_uuid>/invitations", InviteMemberView.as_view(), name="org-invite"
    ),
    path(
        "organizations/<uuid:org_uuid>/workspaces",
        CreateWorkspaceView.as_view(),
        name="org-workspace-create",
    ),
    path("invitations/accept", AcceptInvitationView.as_view(), name="invitation-accept"),
    path(
        "workspaces/<uuid:workspace_uuid>/switch",
        SwitchWorkspaceView.as_view(),
        name="workspace-switch",
    ),
]
