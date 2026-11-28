"""Staff read-only routes (mounted under /api/v1/)."""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import (
    StaffAuditViewSet,
    StaffBriefViewSet,
    StaffContractViewSet,
    StaffDisputeViewSet,
    StaffMetricsView,
    StaffUserViewSet,
)

router = SimpleRouter(trailing_slash=False)
router.register("staff/users", StaffUserViewSet, basename="staff-users")
router.register("staff/briefs", StaffBriefViewSet, basename="staff-briefs")
router.register("staff/contracts", StaffContractViewSet, basename="staff-contracts")
router.register("staff/disputes", StaffDisputeViewSet, basename="staff-disputes")
router.register("staff/audit", StaffAuditViewSet, basename="staff-audit")

urlpatterns = [
    path("staff/metrics/", StaffMetricsView.as_view(), name="staff-metrics"),
    path("", include(router.urls)),
]
