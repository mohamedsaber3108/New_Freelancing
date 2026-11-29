"""Staff read-only routes (mounted under /api/v1/)."""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import (
    StaffAuditViewSet,
    StaffBriefViewSet,
    StaffContractViewSet,
    StaffDisputeViewSet,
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
router.register("staff/audit", StaffAuditViewSet, basename="staff-audit")
router.register("staff/organizations", StaffOrganizationViewSet, basename="staff-organizations")
router.register("staff/verifications", StaffVerificationViewSet, basename="staff-verifications")

_UUID = "<uuid:uuid>"

urlpatterns = [
    path("staff/metrics/", StaffMetricsView.as_view(), name="staff-metrics"),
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
    path("", include(router.urls)),
]
