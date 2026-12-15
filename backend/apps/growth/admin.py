from django.contrib import admin

from .models import (
    AnalyticsEvent,
    LifecycleMessage,
    LifecycleRule,
    Referral,
    ReferralCode,
    ReferralReward,
)


@admin.register(LifecycleRule)
class LifecycleRuleAdmin(admin.ModelAdmin):
    list_display = ("key", "trigger", "channel", "content_source", "enabled")
    list_filter = ("enabled", "trigger", "channel")


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ("referrer", "referred", "status", "flags", "created_at")
    list_filter = ("status",)
    # Held referrals are reviewed here; rewards are never edited by hand.
    readonly_fields = ("ip_hash", "device_hash", "flags", "qualified_at", "milestone_uuid")


class _ReadOnly(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ReferralReward)
class ReferralRewardAdmin(_ReadOnly):
    list_display = ("referral", "beneficiary", "role", "amount", "currency", "ledger_reference")


@admin.register(AnalyticsEvent)
class AnalyticsEventAdmin(_ReadOnly):
    list_display = ("name", "source", "ts")


@admin.register(LifecycleMessage)
class LifecycleMessageAdmin(_ReadOnly):
    list_display = ("rule", "user", "channel", "status", "created_at")
    list_filter = ("status", "channel")


admin.site.register(ReferralCode)
