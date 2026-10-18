"""Legal / privacy routes (mounted under /api/v1/)."""

from django.urls import path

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
]
