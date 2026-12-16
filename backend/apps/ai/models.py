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
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_conversations"
    )
    surface = models.CharField(max_length=32, default="assistant")  # assistant|freelancer_agent
    title = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        db_table = "ai_conversation"
        ordering = ["-created_at"]


class AIMessage(BaseModel):
    conversation = models.ForeignKey(
        AIConversation, on_delete=models.CASCADE, related_name="messages", null=True, blank=True
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_messages"
    )
    role = models.CharField(max_length=12, default="assistant")  # user|assistant|system
    content = models.TextField(blank=True, default="")
    provider = models.CharField(max_length=32, default="deterministic")

    class Meta:
        db_table = "ai_message"
        ordering = ["created_at"]


# ── Gateway (Spec 05) ─────────────────────────────────────────────────────────
class AIEngineConfig(BaseModel):
    """Per-engine routing. Model names live here, never in engine code. Seeded as deterministic."""

    engine = models.CharField(max_length=64, unique=True)
    adapter = models.CharField(max_length=24, default="deterministic")
    model = models.CharField(max_length=80, blank=True, default="")
    fallback_model = models.CharField(max_length=80, blank=True, default="")
    max_output_tokens = models.PositiveIntegerField(default=800)
    cache_ttl_s = models.PositiveIntegerField(default=86400)
    eval_threshold = models.FloatField(default=0.6)  # 0..1, score a model must reach
    prompt_version = models.CharField(max_length=16, default="v1")
    enabled = models.BooleanField(default=False)

    class Meta:
        db_table = "ai_engine_config"
        ordering = ["engine"]

    def __str__(self) -> str:
        return f"{self.engine} [{self.adapter}{'' if self.enabled else ', off'}]"


class AIPricing(BaseModel):
    """USD per million tokens, editable by staff (prices change; never hard-code them)."""

    model = models.CharField(max_length=80, unique=True)
    input_per_mtok = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    output_per_mtok = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    cached_input_per_mtok = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    batch_discount = models.DecimalField(max_digits=4, decimal_places=3, default=0.5)

    class Meta:
        db_table = "ai_pricing"
        ordering = ["model"]


class AIJob(BaseModel):
    """One asynchronous refinement request. The API hands out its uuid as the run id.

    `payload` holds the user's own input only until the job finishes (then it is blanked), so
    engine runs keep ids only in `input_ref`.
    """

    engine = models.CharField(max_length=64, db_index=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    status = models.CharField(
        max_length=12, default="queued", db_index=True
    )  # queued|batched|done|failed
    ai_status = models.CharField(max_length=24, blank=True, default="")
    payload = models.JSONField(default=dict, blank=True)
    baseline = models.JSONField(default=dict, blank=True)
    result = models.JSONField(default=dict, blank=True)
    subject_ref = models.CharField(max_length=80, blank=True, default="", db_index=True)
    # Provider batch this job was sent in (status "batched" until the poller reads the answer).
    batch_id = models.CharField(max_length=120, blank=True, default="", db_index=True)

    class Meta:
        db_table = "ai_job"
        ordering = ["-created_at"]


class AICall(BaseModel):
    """One gateway call (a cache hit or a budget refusal is a call with cost 0)."""

    engine = models.CharField(max_length=64, db_index=True)
    purpose = models.CharField(max_length=64, blank=True, default="")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    org_ref = models.CharField(max_length=64, blank=True, default="")
    adapter = models.CharField(max_length=24, blank=True, default="")
    model = models.CharField(max_length=80, blank=True, default="")
    prompt_version = models.CharField(max_length=16, blank=True, default="")
    tokens_in = models.PositiveIntegerField(default=0)
    tokens_out = models.PositiveIntegerField(default=0)
    tokens_cached = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=12, decimal_places=6, default=0)
    latency_ms = models.PositiveIntegerField(default=0)
    # ok | cache | confident | budget_exceeded | invalid_output | error | off
    outcome = models.CharField(max_length=24, db_index=True)
    cache_hit = models.BooleanField(default=False)
    trace_id = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = "ai_call"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["engine", "created_at"])]


class AIBudgetUsage(BaseModel):
    """Spend and reservations per scope and period. Updated only under a row lock."""

    scope = models.CharField(max_length=96)  # user:<id> | org:<ref> | engine:<name> | global
    period = models.CharField(max_length=10)  # 2026-12-15 (day) or 2026-12 (month)
    spent_usd = models.DecimalField(max_digits=12, decimal_places=6, default=0)
    reserved_usd = models.DecimalField(max_digits=12, decimal_places=6, default=0)

    class Meta:
        db_table = "ai_budget_usage"
        constraints = [
            models.UniqueConstraint(fields=["scope", "period"], name="uq_ai_budget_scope_period")
        ]
