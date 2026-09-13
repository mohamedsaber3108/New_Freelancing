from django.urls import path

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
]
