from django.contrib import admin

from .models import (
    CandidateMatch,
    DiscoverySession,
    DiscoveryTurn,
    MatchFeedback,
    MatchRequest,
    Problem,
    Recommendation,
    RoutingDecision,
)


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ("goal", "intent", "priority", "confidence", "created_at")
    list_filter = ("intent", "priority")
    search_fields = ("goal", "raw_input")


@admin.register(DiscoverySession)
class DiscoverySessionAdmin(admin.ModelAdmin):
    list_display = ("uuid", "user", "status", "created_at")


@admin.register(DiscoveryTurn)
class DiscoveryTurnAdmin(admin.ModelAdmin):
    list_display = ("session", "role", "position", "created_at")


@admin.register(RoutingDecision)
class RoutingDecisionAdmin(admin.ModelAdmin):
    list_display = ("problem", "recommended_path", "confidence", "created_at")


@admin.register(MatchRequest)
class MatchRequestAdmin(admin.ModelAdmin):
    list_display = ("uuid", "user", "mode", "ranking_version", "created_at")


@admin.register(CandidateMatch)
class CandidateMatchAdmin(admin.ModelAdmin):
    list_display = ("match_request", "kind", "target_uuid", "score", "rank", "risk_level")
    list_filter = ("kind", "risk_level")


@admin.register(MatchFeedback)
class MatchFeedbackAdmin(admin.ModelAdmin):
    list_display = ("candidate_uuid", "kind", "created_at")
    list_filter = ("kind",)


@admin.register(Recommendation)
class RecommendationAdmin(admin.ModelAdmin):
    list_display = ("user", "context", "kind", "target_uuid", "score", "shown", "accepted")
    list_filter = ("context", "kind")
