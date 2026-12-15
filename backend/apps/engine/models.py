"""EngineRun: one execution (with its retries) of a registered engine."""

from django.db import models

from apps.core.models import BaseModel


class RunStatus(models.TextChoices):
    QUEUED = "queued", "Queued"
    RUNNING = "running", "Running"
    SUCCEEDED = "succeeded", "Succeeded"
    FAILED_RETRYABLE = "failed_retryable", "Failed (will retry)"
    FAILED_PERMANENT = "failed_permanent", "Failed (dead-lettered)"
    SKIPPED_DUPLICATE = "skipped_duplicate", "Skipped (duplicate)"


class EngineRun(BaseModel):
    engine = models.CharField(max_length=128, db_index=True)
    idem_key = models.CharField(max_length=200)
    status = models.CharField(
        max_length=20, choices=RunStatus.choices, default=RunStatus.QUEUED, db_index=True
    )
    attempts = models.PositiveIntegerField(default=0)
    # Small JSON payload the engine was called with (ids only, never PII). Needed for retry.
    input_ref = models.JSONField(default=dict, blank=True)
    output_ref = models.JSONField(default=dict, blank=True)
    error = models.TextField(blank=True, default="")
    cost_usd = models.DecimalField(max_digits=12, decimal_places=6, default=0)
    tokens_in = models.PositiveIntegerField(default=0)
    tokens_out = models.PositiveIntegerField(default=0)
    duration_ms = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "engine_run"
        ordering = ["-created_at"]
        constraints = [
            # Only one successful run per (engine, key). Duplicates are recorded as skipped.
            models.UniqueConstraint(
                fields=["engine", "idem_key"],
                condition=models.Q(status="succeeded"),
                name="uq_engine_run_succeeded",
            ),
        ]
        indexes = [models.Index(fields=["engine", "created_at"])]

    def __str__(self) -> str:
        return f"{self.engine} {self.idem_key} [{self.status}]"
