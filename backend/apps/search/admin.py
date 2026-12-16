from django.contrib import admin

from apps.core import audit

from . import ranking
from .models import RankingConfig, SearchDocument, SearchMetricDaily


@admin.register(RankingConfig)
class RankingConfigAdmin(admin.ModelAdmin):
    """Staff edit weights here. Each change is audited; nothing edits weights automatically."""

    list_display = ("version", "status", "traffic_pct", "updated_at")
    list_filter = ("status",)

    def save_model(self, request, obj, form, change):
        before = RankingConfig.objects.filter(pk=obj.pk).values("weights", "status").first()
        super().save_model(request, obj, form, change)
        ranking.clear_cache()
        audit.record(
            "search.ranking_config_saved",
            resource_type="ranking_config",
            resource_id=str(obj.uuid),
            before=before,
            after={"weights": obj.weights, "status": obj.status, "traffic_pct": obj.traffic_pct},
            actor=request.user,
        )

    def has_delete_permission(self, request, obj=None):
        return False  # retire a version instead; CandidateMatch rows refer to it by name


class _ReadOnly(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SearchDocument)
class SearchDocumentAdmin(_ReadOnly):
    list_display = ("title", "kind", "is_visible", "is_seed", "indexed_at")
    list_filter = ("kind", "is_visible", "is_seed")
    search_fields = ("title",)
    exclude = ("tsv", "embedding")


@admin.register(SearchMetricDaily)
class SearchMetricDailyAdmin(_ReadOnly):
    list_display = ("day", "ranking_version", "impressions", "ctr_at_10", "hire_rate")
    list_filter = ("ranking_version",)
