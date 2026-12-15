"""Staff read-only routes (mounted under /api/v1/)."""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from . import admin_ops, finance_console, help_cms, support_inbox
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

router.register(
    "staff/finance/intents", finance_console.IntentViewSet, basename="staff-fin-intents"
)
router.register("staff/finance/orders", finance_console.OrderViewSet, basename="staff-fin-orders")
router.register("staff/finance/ledger", finance_console.LedgerViewSet, basename="staff-fin-ledger")
router.register(
    "staff/finance/mismatches", finance_console.MismatchViewSet, basename="staff-fin-mismatches"
)
router.register(
    "staff/finance/refunds", finance_console.RefundViewSet, basename="staff-fin-refunds"
)
router.register(
    "staff/finance/payout-batches", finance_console.PayoutBatchViewSet, basename="staff-fin-batches"
)
router.register(
    "staff/finance/approvals", finance_console.ApprovalViewSet, basename="staff-fin-approvals"
)
router.register("staff/support/tickets", support_inbox.TicketViewSet, basename="staff-tickets")
router.register("staff/help/articles", help_cms.ArticleViewSet, basename="staff-help-articles")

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
    path("staff/mfa-status", admin_ops.StaffMfaStatusView.as_view(), name="staff-mfa-status"),
    path("staff/flags", admin_ops.StaffFlagsView.as_view(), name="staff-flags"),
    path("staff/flags/<str:key>", admin_ops.StaffFlagSetView.as_view(), name="staff-flag-set"),
    path("staff/config", admin_ops.StaffConfigView.as_view(), name="staff-config"),
    path("staff/audit/export", admin_ops.StaffAuditExportView.as_view(), name="staff-audit-export"),
    path(
        "staff/finance/approvals/<uuid:uuid>/decision",
        finance_console.StaffApprovalDecisionView.as_view(),
        name="staff-fin-approval-decision",
    ),
    path(
        "staff/finance/payout-batches/build",
        finance_console.StaffBatchBuildView.as_view(),
        name="staff-fin-batch-build",
    ),
    *[
        path(
            f"staff/finance/payout-batches/{_UUID}/{act}",
            finance_console.StaffBatchActionView.as_view(act=act),
            name=f"staff-fin-batch-{act}",
        )
        for act in ("approve", "export", "paid", "cancel")
    ],
    *[
        path(
            f"staff/support/tickets/{_UUID}/{act}",
            support_inbox.TicketActionView.as_view(act=act),
            name=f"staff-ticket-{act}",
        )
        for act in ("reply", "assign", "status", "priority")
    ],
    path(
        "staff/help/articles/create", help_cms.ArticleCreateView.as_view(), name="staff-help-create"
    ),
    path(
        f"staff/help/articles/{_UUID}/edit",
        help_cms.ArticleActionView.as_view(),
        name="staff-help-edit",
    ),
    *[
        path(
            f"staff/help/articles/{_UUID}/{act}",
            help_cms.ArticleActionView.as_view(act=act),
            name=f"staff-help-{act}",
        )
        for act in ("publish", "unpublish", "archive")
    ],
    path("", include(router.urls)),
]
