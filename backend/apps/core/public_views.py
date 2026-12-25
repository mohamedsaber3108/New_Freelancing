"""
The only views allowed to use `AllowAny`, each with the reason it is public.

Rule (security steering, rule 2): a view that is open to anonymous callers must be listed here.
`tests/unit/test_public_views.py` walks the URL resolver and fails for any `AllowAny` view that is
missing, and for any entry that is no longer public (so the list cannot rot).

Every public view also gets:
- an anonymous throttle. The global default is `AnonRateThrottle` (scope `anon`, 30/min unless
  THROTTLE_ANON is set). A view that replaces `throttle_classes` must still name a throttle scope.
- a request body limit of PUBLIC_MAX_BODY_BYTES, enforced by `PublicBodyLimitMiddleware`.

shortcut: the body limit reads Content-Length. A chunked request without it is bounded only by
Django's DATA_UPLOAD_MAX_MEMORY_SIZE and by nginx client_max_body_size. Enforce it at the proxy too.
"""

from __future__ import annotations

from django.http import JsonResponse

PUBLIC_MAX_BODY_BYTES = 64 * 1024

PUBLIC_VIEWS: dict[str, str] = {
    "apps.accounts.views.ForgotPasswordView": (
        "password reset request, caller is logged out by definition"
    ),
    "apps.accounts.views.GoogleAuthView": ("sign in with Google, caller is logged out"),
    "apps.accounts.views.LoginView": ("login, caller is logged out"),
    "apps.accounts.views.MfaEnrolConfirmView": (
        "MFA enrolment during login, proves identity with an enrolment token in the body"
    ),
    "apps.accounts.views.MfaEnrolStartView": (
        "MFA enrolment during login, proves identity with an enrolment token in the body"
    ),
    "apps.accounts.views.RegisterView": ("sign up, caller is logged out"),
    "apps.accounts.views.ResendVerificationView": (
        "resend verification email, caller may not be able to log in yet"
    ),
    "apps.accounts.views.ResetPasswordView": ("password reset with an emailed token"),
    "apps.accounts.views.TokenRefreshView": (
        "JWT refresh, authenticated by the refresh token in the body"
    ),
    "apps.accounts.views.VerifyEmailView": ("email verification link with an emailed token"),
    "apps.discovery.views.AnalyzeView": (
        "public problem analysis (Dalel entry); an anonymous call stores an expiring session "
        "that is deleted after DISCOVERY_ANON_RETENTION_HOURS unless claimed"
    ),
    "apps.discovery.views.BlueprintView": ("public blueprint preview for the discovery flow"),
    "apps.discovery.views.DiscoveryItemView": ("public catalog item read"),
    "apps.discovery.views.DiscoverySearchView": ("public catalog search"),
    "apps.discovery.views.MatchesView": ("public provider matches preview for the discovery flow"),
    "apps.discovery.views.ReplyView": ("public discovery chat reply, deterministic"),
    "apps.discovery.views.RouteView": ("public solution router preview"),
    "apps.discovery.views.UnifiedSearchView": ("public site search"),
    "apps.engagement.views.InterviewView": ("public scoping interview preview, deterministic"),
    "apps.engagement.views.ProposalView": (
        "public proposal preview, deterministic, nothing stored"
    ),
    "apps.trust.api.DssFormulaView": (
        "help centre: the published DSS formula and level thresholds, no user data"
    ),
    "apps.realtime.call_views.LiveKitWebhookView": (
        "LiveKit room and egress events; proves itself with a JWT signed by our API secret "
        "that carries the body digest, and answers 404 while calls are off"
    ),
    "apps.finance.views.QuoteView": (
        "public price quote preview, computed server side, nothing stored"
    ),
    "apps.finance.views.StripeWebhookView": (
        "called by Stripe, authenticated by the signature header, not by a user"
    ),
    "apps.helpcentre.views.HelpArticleDetailView": ("public help article, published ones only"),
    "apps.helpcentre.views.HelpArticleListView": ("public help article list, published only"),
    "apps.helpcentre.views.HomepageMetricsView": (
        "public homepage numbers from real counts, hidden below the minimum sample"
    ),
    "apps.growth.views.LandingPageView": (
        "public programmatic landing data, visible providers only"
    ),
    "apps.growth.views.SectorPageView": (
        "public service category x industry page data, visible providers only"
    ),
    "apps.growth.views.PageMetaView": ("public page meta for server-side rendering"),
    "apps.growth.views.SitemapIndexView": ("public sitemap index for crawlers"),
    "apps.growth.views.SitemapPartView": ("public sitemap pages for crawlers"),
    "apps.finance.payment_views.PaymobWebhookView": (
        "called by Paymob, authenticated by the HMAC query parameter, not by a user"
    ),
    "apps.finance.payment_views.MpgsWebhookView": (
        "called by MPGS, authenticated by the X-Notification-Secret header, not by a user"
    ),
    "apps.finance.link_views.PaymentLinkPublicView": (
        "payment link page for a client without an account; the unguessable token is the access"
    ),
    "apps.finance.link_views.PaymentLinkPayView": (
        "pays a payment link; the amount comes from the link, never from the request"
    ),
    "apps.finance.link_views.PaymentLinkStatusView": (
        "return page polls the payment status by a random intent id; returns status only"
    ),
    "apps.files.views.SignedContentView": (
        "local file download, authenticated by a signed link that expires in minutes"
    ),
    "apps.legal.views.LegalDocumentCurrentView": ("public legal text"),
    "apps.legal.views.LegalDocumentVersionView": ("public legal text"),
    "apps.legal.views.LegalDocumentsView": ("public legal text"),
    "apps.marketplace.views.ExpertProfileView": ("public catalog read"),
    "apps.marketplace.views.ServiceListView": ("public catalog read"),
    "apps.marketplace.views.ServiceOfferingView": ("public catalog read"),
    "apps.marketplace.views.SolutionListView": ("public catalog read"),
    "apps.marketplace.views.SolutionOfferingView": ("public catalog read"),
    "apps.marketplace.views.TeamListView": ("public catalog read"),
    "apps.marketplace.views.TeamProfileView": ("public catalog read"),
    "apps.talent.catalog_views.ProofOfWorkListView": ("public proof of work read"),
    "apps.talent.catalog_views.ReviewsListView": ("public reviews read"),
    "apps.talent.catalog_views.SkillsCatalogView": ("public skills catalog"),
    "apps.talent.views.ProviderDetailView": ("public provider profile read"),
    "apps.talent.views.ProviderListView": ("public provider list read"),
    "apps.talent.views.TalentProfileView": ("public talent profile read"),
    "apps.platform.notify_views.UnsubscribeView": (
        "unsubscribe link in an email, authenticated by its signed token; GET changes nothing"
    ),
    "apps.platform.views.SystemStatusView": (
        "status page for visitors: measured component states only, no user data; cached"
    ),
    "drf_spectacular.views.SpectacularAPIView": ("OpenAPI schema"),
    "drf_spectacular.views.SpectacularRedocView": ("API docs page"),
    "drf_spectacular.views.SpectacularSwaggerView": ("API docs page"),
}


def view_key(cls) -> str:
    return f"{cls.__module__}.{cls.__qualname__}"


class PublicBodyLimitMiddleware:
    """Reject oversized bodies on public views before any parsing happens."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        cls = getattr(view_func, "cls", None) or getattr(view_func, "view_class", None)
        if cls is None or view_key(cls) not in PUBLIC_VIEWS:
            return None
        try:
            length = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = PUBLIC_MAX_BODY_BYTES + 1
        if length > PUBLIC_MAX_BODY_BYTES:
            return JsonResponse(
                {
                    "success": False,
                    "data": None,
                    "message": "Request body too large.",
                    "errors": None,
                    "code": "PAYLOAD_TOO_LARGE",
                },
                status=413,
            )
        return None
