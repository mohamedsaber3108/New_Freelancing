"""Core admin (Unfold) — audit, idempotency, outbox visibility for operators."""

from django.contrib import admin
from unfold.admin import ModelAdmin as UnfoldModelAdmin

from .models import AuditLog, DeadLetterEvent, IdempotencyKey, InboxEvent, OutboxEvent


@admin.register(AuditLog)
class AuditLogAdmin(UnfoldModelAdmin):
    list_display = [
        "action",
        "actor_type",
        "actor_id",
        "resource_type",
        "resource_id",
        "created_at",
    ]
    list_filter = ["actor_type", "action", "created_at"]
    search_fields = ["action", "actor_id", "resource_id", "request_id"]
    ordering = ["-created_at"]
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    def has_add_permission(self, request):  # append-only
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OutboxEvent)
class OutboxEventAdmin(UnfoldModelAdmin):
    list_display = [
        "event_type",
        "aggregate_type",
        "aggregate_id",
        "status",
        "attempts",
        "created_at",
    ]
    list_filter = ["status", "event_type", "created_at"]
    search_fields = ["event_type", "aggregate_id", "correlation_id"]
    ordering = ["-created_at"]
    readonly_fields = ["uuid", "created_at", "published_at"]


@admin.register(InboxEvent)
class InboxEventAdmin(UnfoldModelAdmin):
    list_display = ["event_id", "consumer_name", "status", "attempts", "processed_at"]
    list_filter = ["consumer_name", "status"]
    search_fields = ["event_id", "consumer_name"]
    ordering = ["-processed_at"]


@admin.register(DeadLetterEvent)
class DeadLetterEventAdmin(UnfoldModelAdmin):
    list_display = ["event_type", "consumer", "attempts", "created_at"]
    list_filter = ["event_type", "consumer"]
    search_fields = ["event_type", "original_event_id", "correlation_id"]
    ordering = ["-created_at"]


@admin.register(IdempotencyKey)
class IdempotencyKeyAdmin(UnfoldModelAdmin):
    list_display = ["key", "operation", "status", "actor_id", "created_at"]
    list_filter = ["operation", "status"]
    search_fields = ["key", "actor_id"]
    ordering = ["-created_at"]
