"""Growth routes (mounted under /api/v1/)."""

from django.urls import path

from .staff_views import (
    StaffFunnelView,
    StaffLifecycleDraftApproveView,
    StaffLifecycleRulesView,
    StaffLifecycleRuleToggleView,
    StaffReferralReviewView,
    StaffReferralsView,
)
from .views import (
    AnalyticsIngestView,
    LandingPageView,
    PageMetaView,
    ReferralAttachView,
    ReferralMeView,
    SectorPageView,
    SitemapIndexView,
    SitemapPartView,
)

urlpatterns = [
    # Public SEO feeds
    path("seo/sitemap.xml", SitemapIndexView.as_view(), name="seo-sitemap-index"),
    path("seo/sitemap/<slug:kind>/<int:page>", SitemapPartView.as_view(), name="seo-sitemap-part"),
    path("seo/meta/<slug:kind>/<str:ident>", PageMetaView.as_view(), name="seo-meta"),
    path("seo/landing/<slug:skill>/<slug:city>", LandingPageView.as_view(), name="seo-landing"),
    path("seo/sector/<slug:category>/<slug:industry>", SectorPageView.as_view(), name="seo-sector"),
    # Referrals and analytics (signed-in users)
    path("growth/referrals/me", ReferralMeView.as_view(), name="growth-referral-me"),
    path("growth/referrals/attach", ReferralAttachView.as_view(), name="growth-referral-attach"),
    path("growth/analytics/events", AnalyticsIngestView.as_view(), name="growth-analytics-ingest"),
    # Staff
    path("staff/growth/funnel", StaffFunnelView.as_view(), name="staff-growth-funnel"),
    path(
        "staff/growth/lifecycle-rules",
        StaffLifecycleRulesView.as_view(),
        name="staff-growth-lifecycle-rules",
    ),
    path(
        "staff/growth/lifecycle-rules/<uuid:uuid>/enabled",
        StaffLifecycleRuleToggleView.as_view(),
        name="staff-growth-lifecycle-rule-toggle",
    ),
    path("staff/growth/referrals", StaffReferralsView.as_view(), name="staff-growth-referrals"),
    path(
        "staff/growth/referrals/<uuid:uuid>/review",
        StaffReferralReviewView.as_view(),
        name="staff-growth-referral-review",
    ),
    path(
        "staff/growth/lifecycle-messages/<uuid:uuid>/approve",
        StaffLifecycleDraftApproveView.as_view(),
        name="staff-growth-lifecycle-approve",
    ),
]
