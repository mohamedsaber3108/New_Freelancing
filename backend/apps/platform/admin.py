from django.contrib import admin

from .models import (
    CalendarEvent,
    ClientRecord,
    Conversation,
    DataRoom,
    Document,
    DocumentFolder,
    FreelancerPlanPrice,
    Lead,
    Message,
    PlatformNotification,
    SupportTicket,
)


@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "kind", "date", "start")
    list_filter = ("kind",)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "folder", "doc_type", "restricted", "updated_at")
    list_filter = ("doc_type", "restricted")


@admin.register(DataRoom)
class DataRoomAdmin(admin.ModelAdmin):
    list_display = ("project", "user", "status", "download_control", "expires_at")
    list_filter = ("status", "download_control")


@admin.register(Message)
class FlaggedMessageAdmin(admin.ModelAdmin):
    """Moderator queue: flagged messages only, never the whole private chat (Q5 default)."""

    list_display = ("conversation", "author", "body", "created_at")

    def get_queryset(self, request):
        return super().get_queryset(request).filter(flagged=True)

    def has_add_permission(self, request):
        return False


admin.site.register(
    [DocumentFolder, PlatformNotification, SupportTicket, Conversation, Lead, ClientRecord]
)


@admin.register(FreelancerPlanPrice)
class FreelancerPlanPriceAdmin(admin.ModelAdmin):
    list_display = ("plan", "interval", "amount", "currency", "active")
