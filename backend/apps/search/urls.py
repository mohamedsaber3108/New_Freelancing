from django.urls import path

from .views import (
    MatchInviteListView,
    MatchRequestCreateView,
    MatchRequestDetailView,
    MatchRespondView,
)

# Included BEFORE apps.discovery.urls: `discovery/<str:item_id>` there would claim
# `discovery/match-requests` first.
urlpatterns = [
    path("discovery/match-requests", MatchRequestCreateView.as_view(), name="match-request-create"),
    path(
        "discovery/match-requests/<uuid:request_id>",
        MatchRequestDetailView.as_view(),
        name="match-request-detail",
    ),
    path(
        "discovery/match-requests/<uuid:request_id>/respond",
        MatchRespondView.as_view(),
        name="match-request-respond",
    ),
    path("discovery/match-invites", MatchInviteListView.as_view(), name="match-invite-list"),
]
