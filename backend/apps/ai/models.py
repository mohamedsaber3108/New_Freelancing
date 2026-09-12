"""
AI layer persistence (blueprint Domain 14, spec 13).

Stores assistant conversations/messages so the AI surface is stateful per user. The AI layer
ENHANCES the deterministic engines — it is never the sole source of truth (see providers.py).
"""
from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class AIConversation(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="ai_conversations")
    surface = models.CharField(max_length=32, default="assistant")  # assistant|freelancer_agent
    title = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        db_table = "ai_conversation"
        ordering = ["-created_at"]


class AIMessage(BaseModel):
    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE,
                                     related_name="messages", null=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="ai_messages")
    role = models.CharField(max_length=12, default="assistant")  # user|assistant|system
    content = models.TextField(blank=True, default="")
    provider = models.CharField(max_length=32, default="deterministic")

    class Meta:
        db_table = "ai_message"
        ordering = ["created_at"]
