"""Legal / privacy routes (mounted under /api/v1/)."""

from django.urls import path

from .operator_views import (
    OperatorBreachTransitionView,
    OperatorPrivacyRequestsView,
    OperatorPrivacyRequestTransitionView,
    OperatorProcessorActionView,
    OperatorProcessorsView,
    OperatorTransferAssessmentView,
)
from .views import (
    AcceptancesView,
    AccountDeletionCancelView,
    AccountDeletionDetailView,
    AccountDeletionRequestView,
    ConsentGrantView,
    ConsentListView,
    ConsentWithdrawView,
    CookiePreferencesView,
    DataExportDetailView,
    DataExportDownloadView,
    DataExportView,
    LegalDocumentCurrentView,
    LegalDocumentsView,
    LegalDocumentVersionView,
    MarketingPreferencesView,
    PrivacyOverviewView,
    PrivacyRequestDetailView,
    PrivacyRequestsView,
)

urlpatterns = [
    # Public legal documents
    path("legal/documents", LegalDocumentsView.as_view(), name="legal-documents"),
    path(
        "legal/documents/<str:policy_type>/current",
        LegalDocumentCurrentView.as_view(),
        name="legal-document-current",
    ),
    path(
        "legal/documents/<str:policy_type>/versions/<str:version>",
        LegalDocumentVersionView.as_view(),
        name="legal-document-version",
    ),
    # Policy acceptance
    path("legal/acceptances", AcceptancesView.as_view(), name="legal-acceptances"),
    # Consent
    path("privacy/overview", PrivacyOverviewView.as_view(), name="privacy-overview"),
    path("privacy/consents", ConsentListView.as_view(), name="privacy-consents"),
    path(
        "privacy/consents/<str:purpose>/grant",
        ConsentGrantView.as_view(),
        name="privacy-consent-grant",
    ),
    path(
        "privacy/consents/<str:purpose>/withdraw",
        ConsentWithdrawView.as_view(),
        name="privacy-consent-withdraw",
    ),
    # Cookie + marketing preferences
    path(
        "privacy/cookie-preferences",
        CookiePreferencesView.as_view(),
        name="privacy-cookie-preferences",
    ),
    path(
        "privacy/marketing-preferences",
        MarketingPreferencesView.as_view(),
        name="privacy-marketing-preferences",
    ),
    # Privacy requests
    path("privacy/requests", PrivacyRequestsView.as_view(), name="privacy-requests"),
    path(
        "privacy/requests/<str:request_id>",
        PrivacyRequestDetailView.as_view(),
        name="privacy-request-detail",
    ),
    # Data export
    path("privacy/export", DataExportView.as_view(), name="privacy-export"),
    path(
        "privacy/export/<str:export_id>",
        DataExportDetailView.as_view(),
        name="privacy-export-detail",
    ),
    path(
        "privacy/export/<str:export_id>/download",
        DataExportDownloadView.as_view(),
        name="privacy-export-download",
    ),
    # Account deletion request
    path(
        "account/deletion-request",
        AccountDeletionRequestView.as_view(),
        name="account-deletion-request",
    ),
    path(
        "account/deletion-request/<str:request_id>",
        AccountDeletionDetailView.as_view(),
        name="account-deletion-detail",
    ),
    path(
        "account/deletion-request/<str:request_id>/cancel",
        AccountDeletionCancelView.as_view(),
        name="account-deletion-cancel",
    ),
    # ── Operator / compliance APIs (Phase 15) — IsPrivacyAdmin gated ──────────
    path(
        "legal/operator/privacy-requests",
        OperatorPrivacyRequestsView.as_view(),
        name="operator-privacy-requests",
    ),
    path(
        "legal/operator/privacy-requests/<str:request_id>/transition",
        OperatorPrivacyRequestTransitionView.as_view(),
        name="operator-privacy-request-transition",
    ),
    path(
        "legal/operator/processors",
        OperatorProcessorsView.as_view(),
        name="operator-processors",
    ),
    path(
        "legal/operator/processors/<str:processor_id>/<str:action>",
        OperatorProcessorActionView.as_view(),
        name="operator-processor-action",
    ),
    path(
        "legal/operator/transfer-assessments/<str:assessment_id>/<str:decision>",
        OperatorTransferAssessmentView.as_view(),
        name="operator-transfer-assessment",
    ),
    path(
        "legal/operator/breaches",
        OperatorBreachTransitionView.as_view(),
        name="operator-breaches",
    ),
    path(
        "legal/operator/breaches/<str:incident_id>/transition",
        OperatorBreachTransitionView.as_view(),
        name="operator-breach-transition",
    ),
]
