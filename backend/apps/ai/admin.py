from django.contrib import admin

from .models import AIConversation, AIMessage


@admin.register(AIConversation)
class AIConversationAdmin(admin.ModelAdmin):
    list_display = ("uuid", "user", "surface", "title", "created_at")
    list_filter = ("surface",)


@admin.register(AIMessage)
class AIMessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "user", "role", "provider", "created_at")
    list_filter = ("role", "provider")


from .models import AIBudgetUsage, AICall, AIEngineConfig, AIPricing  # noqa: E402


@admin.register(AIEngineConfig)
class AIEngineConfigAdmin(admin.ModelAdmin):
    """Adapter, model and the on/off switch per engine. Seeded deterministic and off."""

    list_display = ("engine", "adapter", "model", "fallback_model", "enabled", "eval_threshold")
    list_filter = ("adapter", "enabled")


@admin.register(AIPricing)
class AIPricingAdmin(admin.ModelAdmin):
    """USD per million tokens. A model with no row here is never called."""

    list_display = ("model", "input_per_mtok", "output_per_mtok", "cached_input_per_mtok")


@admin.register(AICall)
class AICallAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "engine",
        "model",
        "outcome",
        "cost_usd",
        "tokens_in",
        "tokens_out",
    )
    list_filter = ("engine", "outcome", "cache_hit")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(AIBudgetUsage)
class AIBudgetUsageAdmin(admin.ModelAdmin):
    list_display = ("scope", "period", "spent_usd", "reserved_usd")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
