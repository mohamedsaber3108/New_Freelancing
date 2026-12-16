"""
Core abstract + foundation models for USAM.

- UUIDModel / TimeStampedModel / SoftDeleteModel: base mixins every domain model uses.
- BaseModel: the standard combination (public UUID + timestamps).
- AuditLog: append-only record of sensitive actions.
- IdempotencyKey: dedupe store for money/state-changing operations.
- OutboxEvent / InboxEvent: transactional-outbox + idempotent-consumer foundation.

These implement the M0 foundations required by USAM_IMPLEMENTATION_PLAN files 05/07/08.
"""

import uuid

from django.conf import settings
from django.db import models


class UUIDModel(models.Model):
    """Public-facing UUID identifier on every model (never expose PK ids)."""

    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)

    class Meta:
        abstract = True


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SoftDeleteQuerySet(models.QuerySet):
    def alive(self):
        return self.filter(is_deleted=False)

    def dead(self):
        return self.filter(is_deleted=True)


class SoftDeleteModel(models.Model):
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = SoftDeleteQuerySet.as_manager()

    class Meta:
        abstract = True

    def soft_delete(self):
        from django.utils import timezone

        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at", "updated_at"])


class BaseModel(UUIDModel, TimeStampedModel):
    """Standard base: public UUID + created/updated timestamps."""

    class Meta:
        abstract = True


# ── Audit ─────────────────────────────────────────────────────────────────
class AuditLog(UUIDModel, models.Model):
    """Append-only audit record for sensitive actions (auth/financial/admin/AI)."""

    actor_id = models.CharField(max_length=64, null=True, blank=True, db_index=True)
    actor_type = models.CharField(max_length=32, default="user")  # user|agent|system|service
    action = models.CharField(max_length=128, db_index=True)
    resource_type = models.CharField(max_length=128, blank=True, default="")
    resource_id = models.CharField(max_length=64, blank=True, default="", db_index=True)
    organization_id = models.CharField(max_length=64, blank=True, default="", db_index=True)
    workspace_id = models.CharField(max_length=64, blank=True, default="")
    before = models.JSONField(null=True, blank=True)
    after = models.JSONField(null=True, blank=True)
    reason = models.TextField(blank=True, default="")
    request_id = models.CharField(max_length=64, blank=True, default="")
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["action", "created_at"])]

    def __str__(self) -> str:
        return f"{self.action} by {self.actor_type}:{self.actor_id}"


# ── Idempotency ─────────────────────────────────────────────────────────────
class IdempotencyKey(TimeStampedModel):
    """Dedupe store for money/state-changing operations (Idempotency-Key header)."""

    key = models.CharField(max_length=200, db_index=True)
    actor_id = models.CharField(max_length=64, blank=True, default="")
    operation = models.CharField(max_length=128)
    request_hash = models.CharField(max_length=128, blank=True, default="")
    response_ref = models.JSONField(null=True, blank=True)
    status = models.CharField(max_length=16, default="in_progress")  # in_progress|completed|failed

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["key", "operation"], name="uq_idempotency_key_op"),
        ]


# ── Events: transactional outbox + idempotent inbox ──────────────────────────
class OutboxEvent(UUIDModel, models.Model):
    """Domain events written in the same DB transaction as the state change."""

    STATUS_PENDING = "PENDING"
    STATUS_PUBLISHING = "PUBLISHING"
    STATUS_PUBLISHED = "PUBLISHED"
    STATUS_FAILED = "FAILED"
    STATUS_DEAD_LETTER = "DEAD_LETTER"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PUBLISHING, "Publishing"),
        (STATUS_PUBLISHED, "Published"),
        (STATUS_FAILED, "Failed"),
        (STATUS_DEAD_LETTER, "Dead letter"),
    ]

    event_type = models.CharField(max_length=128, db_index=True)  # <domain>.<entity>.<past_tense>
    event_version = models.PositiveIntegerField(default=1)
    aggregate_type = models.CharField(max_length=64)
    aggregate_id = models.CharField(max_length=64, db_index=True)
    actor_type = models.CharField(max_length=32, default="system")
    actor_id = models.CharField(max_length=64, blank=True, default="")
    organization_id = models.CharField(max_length=64, blank=True, default="", db_index=True)
    workspace_id = models.CharField(max_length=64, blank=True, default="")
    correlation_id = models.CharField(max_length=64, blank=True, default="", db_index=True)
    causation_id = models.CharField(max_length=64, blank=True, default="")
    payload = models.JSONField(default=dict)
    metadata = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True
    )
    attempts = models.PositiveIntegerField(default=0)
    available_at = models.DateTimeField(auto_now_add=True, db_index=True)
    published_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["available_at"]
        indexes = [models.Index(fields=["status", "available_at"])]

    def __str__(self) -> str:
        return f"{self.event_type} [{self.status}]"


class InboxEvent(UUIDModel, models.Model):
    """Idempotent consumer record: (event_id, consumer_name) processed at most once."""

    event_id = models.UUIDField(db_index=True)
    consumer_name = models.CharField(max_length=128)
    status = models.CharField(max_length=16, default="processed")
    attempts = models.PositiveIntegerField(default=1)
    error = models.TextField(blank=True, default="")
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event_id", "consumer_name"], name="uq_inbox_event_consumer"
            ),
        ]


class DeadLetterEvent(UUIDModel, TimeStampedModel):
    """Quarantine for events that exhausted retries; admin can inspect/retry/replay."""

    original_event_id = models.UUIDField(null=True, blank=True)
    event_type = models.CharField(max_length=128)
    consumer = models.CharField(max_length=128, blank=True, default="")
    attempts = models.PositiveIntegerField(default=0)
    payload = models.JSONField(default=dict)
    error = models.TextField(blank=True, default="")
    correlation_id = models.CharField(max_length=64, blank=True, default="")


# ── Maker / checker (Spec 12) ────────────────────────────────────────────────
class MakerChecker(UUIDModel, TimeStampedModel):
    """A money or high-risk staff action that needs a second, different staff approver.

    The maker proposes (`pending`). A different staff user approves or rejects. Approval runs the
    registered executor in the same transaction, so the row is `executed` only if the action
    happened. Rows are never deleted.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        EXECUTED = "executed", "Executed"
        REJECTED = "rejected", "Rejected"

    action = models.CharField(max_length=64, db_index=True)  # e.g. refund.execute
    resource_type = models.CharField(max_length=64, blank=True, default="")
    resource_id = models.CharField(max_length=64, blank=True, default="", db_index=True)
    payload = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    maker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="maker_checker_made"
    )
    maker_reason = models.CharField(max_length=2000, blank=True, default="")
    checker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="maker_checker_checked",
    )
    checker_reason = models.CharField(max_length=2000, blank=True, default="")
    decided_at = models.DateTimeField(null=True, blank=True)
    result = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(checker__isnull=True) | ~models.Q(checker=models.F("maker")),
                name="maker_checker_differ",
            ),
            models.UniqueConstraint(
                fields=["action", "resource_id"],
                condition=models.Q(status="pending"),
                name="maker_checker_one_pending",
            ),
        ]


# ── Runtime config (Spec 12 task 6) ──────────────────────────────────────────
class RuntimeConfig(UUIDModel, TimeStampedModel):
    """A value staff can change without a deploy, one row per key. The code reads it through
    `apps.core.runtime_config.get(key, default)`, so a missing row means the setting default.
    Only keys listed in `runtime_config.KEYS` can be written, with their limits."""

    key = models.CharField(max_length=80, unique=True)
    value = models.JSONField(default=dict, blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        db_table = "core_runtime_config"
