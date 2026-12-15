"""Staff read-only routes (mounted under /api/v1/)."""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .trust_views import (
    StaffDisputeApproveView,
    StaffDisputeDecisionView,
    StaffDisputeMediationView,
    StaffFraudClearHoldView,
    StaffFraudRestrictView,
    StaffFraudReviewView,
    StaffFraudSignalViewSet,
    StaffRiskProfileViewSet,
    StaffVettingDecisionView,
    StaffVettingViewSet,
)
from .views import (
    StaffAuditViewSet,
    StaffBriefViewSet,
    StaffContractViewSet,
    StaffDisputeViewSet,
    StaffEngineListView,
    StaffEngineRunRetryView,
    StaffEngineRunViewSet,
    StaffMetricsView,
    StaffOrganizationViewSet,
    StaffUserSuspendView,
    StaffUserViewSet,
    StaffVerificationDecisionView,
    StaffVerificationViewSet,
)

router = SimpleRouter(trailing_slash=False)
router.register("staff/users", StaffUserViewSet, basename="staff-users")
router.register("staff/briefs", StaffBriefViewSet, basename="staff-briefs")
router.register("staff/contracts", StaffContractViewSet, basename="staff-contracts")
router.register("staff/disputes", StaffDisputeViewSet, basename="staff-disputes")
router.register("staff/engine-runs", StaffEngineRunViewSet, basename="staff-engine-runs")
router.register("staff/audit", StaffAuditViewSet, basename="staff-audit")
router.register("staff/organizations", StaffOrganizationViewSet, basename="staff-organizations")
router.register("staff/verifications", StaffVerificationViewSet, basename="staff-verifications")
router.register("staff/fraud/signals", StaffFraudSignalViewSet, basename="staff-fraud-signals")
router.register("staff/fraud/profiles", StaffRiskProfileViewSet, basename="staff-fraud-profiles")
router.register("staff/vetting", StaffVettingViewSet, basename="staff-vetting")

_UUID = "<uuid:uuid>"

urlpatterns = [
    path("staff/metrics/", StaffMetricsView.as_view(), name="staff-metrics"),
    path("staff/engines", StaffEngineListView.as_view(), name="staff-engines"),
    path(
        f"staff/engine-runs/{_UUID}/retry",
        StaffEngineRunRetryView.as_view(),
        name="staff-engine-run-retry",
    ),
    path(
        f"staff/users/{_UUID}/suspend",
        StaffUserSuspendView.as_view(suspend=True),
        name="staff-user-suspend",
    ),
    path(
        f"staff/users/{_UUID}/unsuspend",
        StaffUserSuspendView.as_view(suspend=False),
        name="staff-user-unsuspend",
    ),
    path(
        f"staff/verifications/{_UUID}/decision",
        StaffVerificationDecisionView.as_view(),
        name="staff-verification-decision",
    ),
    # Spec 09: Dispute Desk, fraud review queue, vetting decisions.
    path(
        f"staff/disputes/{_UUID}/mediation",
        StaffDisputeMediationView.as_view(),
        name="staff-dispute-mediation",
    ),
    path(
        f"staff/disputes/{_UUID}/decision",
        StaffDisputeDecisionView.as_view(),
        name="staff-dispute-decision",
    ),
    path(
        f"staff/disputes/{_UUID}/approval",
        StaffDisputeApproveView.as_view(),
        name="staff-dispute-approval",
    ),
    path(
        f"staff/fraud/signals/{_UUID}/review",
        StaffFraudReviewView.as_view(),
        name="staff-fraud-review",
    ),
    path(
        f"staff/fraud/signals/{_UUID}/restrict",
        StaffFraudRestrictView.as_view(),
        name="staff-fraud-restrict",
    ),
    path(
        f"staff/fraud/users/{_UUID}/clear-hold",
        StaffFraudClearHoldView.as_view(),
        name="staff-fraud-clear-hold",
    ),
    path(
        f"staff/vetting/{_UUID}/decision",
        StaffVettingDecisionView.as_view(),
        name="staff-vetting-decision",
    ),
    path("", include(router.urls)),
]
