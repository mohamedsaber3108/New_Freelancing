from django.urls import path

from . import api
from .views import (
    MilestoneAcceptView,
    ReputationView,
    ReviewSubjectsView,
    SubmitReviewView,
    TrustProfileView,
)

urlpatterns = [
    # platformService trust + reviews
    path("platform/trust", TrustProfileView.as_view(), name="platform-trust"),
    path("platform/reviews", ReviewSubjectsView.as_view(), name="platform-reviews"),
    path("platform/review-submit", SubmitReviewView.as_view(), name="platform-review-submit"),
    # freelancerService reputation
    path("freelancer/reputation", ReputationView.as_view(), name="freelancer-reputation"),
    # trust chain: milestone acceptance (QA -> accept -> outcome -> proof -> reputation)
    path(
        "engagement/milestone-accept",
        MilestoneAcceptView.as_view(),
        name="engagement-milestone-accept",
    ),
    # Spec 09
    path("platform/review-status", api.ReviewStatusView.as_view(), name="platform-review-status"),
    path(
        "platform/review-respond", api.ReviewRespondView.as_view(), name="platform-review-respond"
    ),
    path("trust/help/dss", api.DssFormulaView.as_view(), name="trust-dss-formula"),
    path(
        "trust/verification-status",
        api.VerificationStatusView.as_view(),
        name="trust-verification-status",
    ),
    path("trust/skill-tests", api.SkillTestListView.as_view(), name="trust-skill-tests"),
    path(
        "trust/skill-tests/<uuid:uuid>/start",
        api.SkillTestStartView.as_view(),
        name="trust-skill-test-start",
    ),
    path("trust/attempts", api.SkillAttemptListView.as_view(), name="trust-attempts"),
    path("trust/attempts/<uuid:uuid>", api.SkillAttemptView.as_view(), name="trust-attempt"),
    path(
        "trust/attempts/<uuid:uuid>/answers",
        api.SkillAttemptAnswersView.as_view(),
        name="trust-attempt-answers",
    ),
    path(
        "trust/attempts/<uuid:uuid>/submit",
        api.SkillAttemptSubmitView.as_view(),
        name="trust-attempt-submit",
    ),
    path("trust/vetting", api.VettingMeView.as_view(), name="trust-vetting"),
    path(
        "trust/vetting/interview",
        api.VettingInterviewView.as_view(),
        name="trust-vetting-interview",
    ),
    path("trust/disputes", api.DisputeListView.as_view(), name="trust-disputes"),
    path("trust/disputes/open", api.DisputeOpenView.as_view(), name="trust-dispute-open"),
    path(
        "trust/disputes/eligible",
        api.DisputableMilestonesView.as_view(),
        name="trust-disputes-eligible",
    ),
    path("trust/disputes/<uuid:uuid>", api.DisputeDetailView.as_view(), name="trust-dispute"),
    path(
        "trust/disputes/<uuid:uuid>/evidence",
        api.DisputeEvidenceView.as_view(),
        name="trust-dispute-evidence",
    ),
    path(
        "trust/disputes/<uuid:uuid>/proposals",
        api.DisputeProposalView.as_view(),
        name="trust-dispute-proposals",
    ),
    path(
        "trust/dispute-proposals/<uuid:uuid>/respond",
        api.DisputeProposalRespondView.as_view(),
        name="trust-dispute-proposal-respond",
    ),
]
