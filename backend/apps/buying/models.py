"""Buying paths (Spec 11 req 2.3, 2.4, 2.5).

- SolutionEstimateRequest / Estimate: a guaranteed price for a solution, from provider estimates.
- ConsultationSlot / ConsultationBooking: book an expert's slot; per-slot or per-minute metering.
- TeamRequest: a squad proposed for a solution, with one assignment per role.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class EstimateRequestStatus(models.TextChoices):
    OPEN = "open", "Open"
    PRICED = "priced", "Priced"
    NOT_ENOUGH = "not_enough", "Not enough estimates"
    CANCELLED = "cancelled", "Cancelled"


class SolutionEstimateRequest(BaseModel):
    solution = models.ForeignKey(
        "marketplace.Solution", on_delete=models.CASCADE, related_name="estimate_requests"
    )
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="estimate_requests"
    )
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    brief = models.TextField(blank=True, default="")
    deadline = models.DateTimeField(db_index=True)
    min_estimates = models.PositiveIntegerField(default=3)
    status = models.CharField(
        max_length=12,
        choices=EstimateRequestStatus.choices,
        default=EstimateRequestStatus.OPEN,
        db_index=True,
    )
    invited = models.ManyToManyField("talent.Provider", related_name="estimate_invites", blank=True)
    # Result, set once when the request closes.
    price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    sample_size = models.PositiveIntegerField(default=0)
    used_estimates = models.PositiveIntegerField(default=0)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "buying_estimate_request"
        ordering = ["-created_at"]


class Estimate(BaseModel):
    request = models.ForeignKey(
        SolutionEstimateRequest, on_delete=models.CASCADE, related_name="estimates"
    )
    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, related_name="solution_estimates"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3)
    days = models.PositiveIntegerField()
    notes = models.CharField(max_length=1000, blank=True, default="")

    class Meta:
        db_table = "buying_estimate"
        ordering = ["amount"]
        constraints = [
            models.UniqueConstraint(fields=["request", "provider"], name="uq_estimate_per_provider")
        ]


class ConsultationSlot(BaseModel):
    expert = models.ForeignKey("marketplace.Expert", on_delete=models.CASCADE, related_name="slots")
    start = models.DateTimeField(db_index=True)
    end = models.DateTimeField()

    class Meta:
        db_table = "buying_consultation_slot"
        ordering = ["start"]
        constraints = [
            models.UniqueConstraint(fields=["expert", "start"], name="uq_slot_expert_start")
        ]


class BookingStatus(models.TextChoices):
    PENDING_PAYMENT = "pending_payment", "Waiting for payment"
    CONFIRMED = "confirmed", "Confirmed"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


class Metering(models.TextChoices):
    PER_SLOT = "per_slot", "Per slot"
    PER_MINUTE = "per_minute", "Per minute"


class ConsultationBooking(BaseModel):
    reference = models.CharField(max_length=32, unique=True)
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="consultation_bookings"
    )
    expert = models.ForeignKey(
        "marketplace.Expert", on_delete=models.PROTECT, related_name="bookings"
    )
    consultation_type = models.ForeignKey(
        "marketplace.ConsultationType", on_delete=models.PROTECT, related_name="bookings"
    )
    # A slot has at most one live booking: the unique column is cleared when it is cancelled.
    slot = models.OneToOneField(
        ConsultationSlot, on_delete=models.PROTECT, null=True, related_name="booking"
    )
    slot_start = models.DateTimeField()
    slot_end = models.DateTimeField()
    metering = models.CharField(max_length=12, choices=Metering.choices, default=Metering.PER_SLOT)
    # Server-side price snapshot at booking time; the client never sends an amount.
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3)
    status = models.CharField(
        max_length=16,
        choices=BookingStatus.choices,
        default=BookingStatus.PENDING_PAYMENT,
        db_index=True,
    )
    questions = models.JSONField(default=dict, blank=True)
    # After the call
    actual_minutes = models.PositiveIntegerField(null=True, blank=True)
    # "call" when the minutes were measured by the spec 07 call, "typed" when the provider entered
    # them (a consultation held outside the app).
    minutes_source = models.CharField(max_length=8, blank=True, default="")
    billed_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    refund_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    notes = models.JSONField(default=list, blank=True)  # the expert's own notes
    # Spec 05 meeting.recap built from pasted or uploaded text (notes or a transcript). Empty
    # until someone submits text; the recap then reads from here instead of the notes alone.
    recap = models.JSONField(default=dict, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "buying_consultation_booking"
        ordering = ["-created_at"]


class TeamRequestStatus(models.TextChoices):
    PROPOSED = "proposed", "Proposed"
    CONTRACTED = "contracted", "Contract drafted"
    CANCELLED = "cancelled", "Cancelled"


class TeamRequest(BaseModel):
    """A squad for one solution. `contract` is the ONE contract for the whole squad (Spec 08
    contract service); `split` is how its total is divided between the members."""

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="team_requests"
    )
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    solution = models.ForeignKey(
        "marketplace.Solution", on_delete=models.CASCADE, related_name="team_requests"
    )
    budget = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3)
    assignments = models.JSONField(default=list)  # [{role, providerId, name, cost, score}]
    gaps = models.JSONField(default=list)  # roles nobody could fill within the budget
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    status = models.CharField(
        max_length=12, choices=TeamRequestStatus.choices, default=TeamRequestStatus.PROPOSED
    )
    contract = models.OneToOneField(
        "engagement.ContractRecord",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="team_request",
    )
    split = models.JSONField(default=list, blank=True)  # [{role, providerId, name, amount}]

    class Meta:
        db_table = "buying_team_request"
        ordering = ["-created_at"]
