from django.urls import path

from .views import (
    AnalyzeView,
    BlueprintView,
    ClaimSessionView,
    DiscoveryItemView,
    DiscoverySearchView,
    MatchesView,
    MatchFeedbackView,
    ReplyView,
    RouteView,
    UnifiedSearchView,
)

urlpatterns = [
    # discoveryService
    path("discovery/search", DiscoverySearchView.as_view(), name="discovery-search"),
    path("discovery/<str:item_id>", DiscoveryItemView.as_view(), name="discovery-item"),
    # engagementService
    path("engagement/analyze", AnalyzeView.as_view(), name="engagement-analyze"),
    path("engagement/reply", ReplyView.as_view(), name="engagement-reply"),
    path("engagement/claim", ClaimSessionView.as_view(), name="engagement-claim"),
    path("engagement/route", RouteView.as_view(), name="engagement-route"),
    path("engagement/blueprint", BlueprintView.as_view(), name="engagement-blueprint"),
    path("engagement/matches", MatchesView.as_view(), name="engagement-matches"),
    # unified search + feedback
    path("search", UnifiedSearchView.as_view(), name="unified-search"),
    path("matching/feedback", MatchFeedbackView.as_view(), name="matching-feedback"),
]
