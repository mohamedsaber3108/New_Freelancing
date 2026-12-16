"""Organization routes (mounted under /api/v1/)."""

from django.urls import path

from .business_views import (
    ApprovalDecisionView,
    ApprovalPoliciesView,
    ApprovalPolicyDetailView,
    ApprovalRejectView,
    ApprovalRequestsView,
    BudgetsView,
    PrivatePoolEntryView,
    PrivatePoolSearchView,
    PrivatePoolView,
    SpendAnalyticsView,
    SpendCsvView,
)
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
    # Business OS (Spec 11)
    path(
        "organizations/<uuid:org_uuid>/approval-policies",
        ApprovalPoliciesView.as_view(),
        name="org-approval-policies",
    ),
    path(
        "organizations/<uuid:org_uuid>/approval-policies/<uuid:policy_uuid>",
        ApprovalPolicyDetailView.as_view(),
        name="org-approval-policy",
    ),
    path(
        "organizations/<uuid:org_uuid>/approvals",
        ApprovalRequestsView.as_view(),
        name="org-approvals",
    ),
    path(
        "approvals/<uuid:request_uuid>/approve",
        ApprovalDecisionView.as_view(),
        name="approval-approve",
    ),
    path(
        "approvals/<uuid:request_uuid>/reject", ApprovalRejectView.as_view(), name="approval-reject"
    ),
    path("organizations/<uuid:org_uuid>/budgets", BudgetsView.as_view(), name="org-budgets"),
    path(
        "organizations/<uuid:org_uuid>/private-pool",
        PrivatePoolView.as_view(),
        name="org-private-pool",
    ),
    path(
        "organizations/<uuid:org_uuid>/private-pool/search",
        PrivatePoolSearchView.as_view(),
        name="org-private-pool-search",
    ),
    path(
        "organizations/<uuid:org_uuid>/private-pool/<uuid:entry_uuid>",
        PrivatePoolEntryView.as_view(),
        name="org-private-pool-entry",
    ),
    path("organizations/<uuid:org_uuid>/spend", SpendAnalyticsView.as_view(), name="org-spend"),
    path("organizations/<uuid:org_uuid>/spend.csv", SpendCsvView.as_view(), name="org-spend-csv"),
]
