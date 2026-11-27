from django.urls import path

from .proposals import (
    FreelancerProposalDetailView,
    FreelancerProposalSendView,
    FreelancerProposalsView,
    FreelancerProposalWithdrawView,
    OrgProposalsView,
)
from .views import (
    FreelancerGenerateProposalView,
    FreelancerProjectDetailView,
    FreelancerProjectsView,
    InterviewView,
    OrgDisputeOpenView,
    OrgDisputesView,
    OrgIntegrationsView,
    OrgIntegrationToggleView,
    OrgMemberInviteView,
    OrgMembersView,
    OrgOrgView,
    OrgProcurementView,
    OrgProjectDetailView,
    OrgProjectsView,
    OrgRequestAnswerView,
    OrgRequestDetailView,
    OrgRequestsView,
    OrgSectionView,
    PlatformContractDetailView,
    PlatformContractsView,
    ProposalView,
)

urlpatterns = [
    # engagementService journey tail
    path("engagement/interview", InterviewView.as_view(), name="engagement-interview"),
    path("engagement/proposal", ProposalView.as_view(), name="engagement-proposal"),
    # orgService
    path("org/requests", OrgRequestsView.as_view(), name="org-requests"),
    path("org/requests/<uuid:request_id>", OrgRequestDetailView.as_view(), name="org-request"),
    path("org/request-answer", OrgRequestAnswerView.as_view(), name="org-request-answer"),
    path("org/projects", OrgProjectsView.as_view(), name="org-projects"),
    path("org/projects/<uuid:project_id>", OrgProjectDetailView.as_view(), name="org-project"),
    path("org/disputes", OrgDisputesView.as_view(), name="org-disputes"),
    path("org/dispute-open", OrgDisputeOpenView.as_view(), name="org-dispute-open"),
    path("org/integrations", OrgIntegrationsView.as_view(), name="org-integrations"),
    path(
        "org/integrations/toggle",
        OrgIntegrationToggleView.as_view(),
        name="org-integrations-toggle",
    ),
    path("org/members", OrgMembersView.as_view(), name="org-members"),
    path("org/members/invite", OrgMemberInviteView.as_view(), name="org-members-invite"),
    path("org/org", OrgOrgView.as_view(), name="org-org"),
    path("org/procurement", OrgProcurementView.as_view(), name="org-procurement"),
    path("org/sections/<str:persona>/<str:key>", OrgSectionView.as_view(), name="org-section"),
    # platformService contracts
    path("platform/contracts", PlatformContractsView.as_view(), name="platform-contracts"),
    path(
        "platform/contract/<uuid:contract_id>",
        PlatformContractDetailView.as_view(),
        name="platform-contract",
    ),
    # freelancerService projects / proposals
    path("freelancer/projects", FreelancerProjectsView.as_view(), name="freelancer-projects"),
    path(
        "freelancer/projects/<uuid:project_id>",
        FreelancerProjectDetailView.as_view(),
        name="freelancer-project",
    ),
    path("freelancer/proposals", FreelancerProposalsView.as_view(), name="freelancer-proposals"),
    path(
        "freelancer/proposals/<uuid:proposal_id>",
        FreelancerProposalDetailView.as_view(),
        name="freelancer-proposal",
    ),
    path(
        "freelancer/proposals/<uuid:proposal_id>/send",
        FreelancerProposalSendView.as_view(),
        name="freelancer-proposal-send",
    ),
    path(
        "freelancer/proposals/<uuid:proposal_id>/withdraw",
        FreelancerProposalWithdrawView.as_view(),
        name="freelancer-proposal-withdraw",
    ),
    path("org/proposals", OrgProposalsView.as_view(), name="org-proposals"),
    path(
        "freelancer/proposals/generate",
        FreelancerGenerateProposalView.as_view(),
        name="freelancer-proposals-generate",
    ),
]
