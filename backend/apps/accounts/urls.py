"""Identity/auth routes (mounted under /api/v1/)."""

from django.urls import path

from .account_views import (
    DeletionView,
    OnboardingView,
    ProfileCompletenessView,
    RevokeSessionView,
    SecurityChangePasswordView,
    SecurityOverviewView,
    SignOutAllView,
    VerificationListView,
    VerificationSubmitView,
    VisibilityView,
)
from .views import (
    ChangePasswordView,
    ForgotPasswordView,
    GoogleAuthView,
    LoginView,
    LogoutView,
    MeView,
    MfaEnrolConfirmView,
    MfaEnrolStartView,
    RegisterView,
    ResendVerificationView,
    ResetPasswordView,
    SessionView,
    StepUpView,
    TokenRefreshView,
    VerifyEmailView,
)

urlpatterns = [
    # Auth (paths match the frontend authService exactly)
    path("auth/register", RegisterView.as_view(), name="auth-register"),
    path("auth/login", LoginView.as_view(), name="auth-login"),
    path("auth/logout", LogoutView.as_view(), name="auth-logout"),
    path("auth/refresh", TokenRefreshView.as_view(), name="auth-refresh"),
    path("auth/google", GoogleAuthView.as_view(), name="auth-google"),
    path("auth/step-up", StepUpView.as_view(), name="auth-step-up"),
    path("auth/mfa/enrol/start", MfaEnrolStartView.as_view(), name="auth-mfa-enrol-start"),
    path("auth/mfa/enrol/confirm", MfaEnrolConfirmView.as_view(), name="auth-mfa-enrol-confirm"),
    path("auth/forgot-password", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("auth/reset-password", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("auth/verify-email", VerifyEmailView.as_view(), name="auth-verify-email"),
    path(
        "auth/resend-verification",
        ResendVerificationView.as_view(),
        name="auth-resend-verification",
    ),
    # Session + user
    path("session", SessionView.as_view(), name="session"),
    path("users/me", MeView.as_view(), name="users-me"),
    path("users/me/change-password", ChangePasswordView.as_view(), name="users-change-password"),
    # Security center (frontend securityService)
    path("security", SecurityOverviewView.as_view(), name="security"),
    path("security/password", SecurityChangePasswordView.as_view(), name="security-password"),
    path("security/revoke", RevokeSessionView.as_view(), name="security-revoke"),
    path("security/revoke-all", SignOutAllView.as_view(), name="security-revoke-all"),
    # Account settings (frontend accountService)
    path("account/visibility", VisibilityView.as_view(), name="account-visibility"),
    path("account/deletion", DeletionView.as_view(), name="account-deletion"),
    # Onboarding (frontend onboardingService)
    path("onboarding", OnboardingView.as_view(), name="onboarding"),
    path("profile-completeness", ProfileCompletenessView.as_view(), name="profile-completeness"),
    # Verification (frontend identityService)
    path("verifications", VerificationListView.as_view(), name="verifications"),
    path("verifications/submit", VerificationSubmitView.as_view(), name="verifications-submit"),
]
