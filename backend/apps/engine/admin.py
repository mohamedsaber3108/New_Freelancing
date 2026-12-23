from django.contrib import admin

from .models import EngineRun


@admin.register(EngineRun)
class EngineRunAdmin(admin.ModelAdmin):
    """Read-only: runs are written by the runner only. Retry is on the staff Engines screen."""

    list_display = ("engine", "status", "attempts", "idem_key", "duration_ms", "created_at")
    list_filter = ("status", "engine")
    search_fields = ("engine", "idem_key")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
