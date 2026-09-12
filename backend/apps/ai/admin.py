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
