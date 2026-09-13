from django.contrib import admin

from .models import (
    CalendarEvent,
    ClientRecord,
    Conversation,
    DataRoom,
    Document,
    DocumentFolder,
    Lead,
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


admin.site.register([DocumentFolder, PlatformNotification, SupportTicket, Conversation, Lead,
                     ClientRecord])
