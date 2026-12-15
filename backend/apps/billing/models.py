"""
Billing & Payouts — finance completion (blueprint Domain 9 part 2, spec 09/10).

- Subscription / Retainer: recurring billing with cycle + dunning states.
- Coupon: discount codes applied at billing.
- Compensation: platform-issued make-good (credit or refund).
- PayoutBatch/PayoutItem tracking beyond the finance.Payout ledger record.

The ledger (apps.finance) remains the source of truth for money movement; these models track
the *scheduling* and *lifecycle* of recurring billing + payouts. All money is Decimal.
"""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel

ZERO = Decimal("0.00")


class BillingInterval(models.TextChoices):
    WEEKLY = "weekly", "Weekly"
    MONTHLY = "monthly", "Monthly"
    QUARTERLY = "quarterly", "Quarterly"
    ANNUAL = "annual", "Annual"


class BillingStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    PAST_DUE = "past_due", "Past due"
    PAUSED = "paused", "Paused"
    CANCELLED = "cancelled", "Cancelled"
    ENDING = "ending", "Ending"


class Subscription(BaseModel):
    """A recurring platform subscription (plan) for a user/org."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="subscriptions",
    )
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="subscriptions",
    )
    plan = models.CharField(max_length=64, default="pro")
    interval = models.CharField(
        max_length=12, choices=BillingInterval.choices, default=BillingInterval.MONTHLY
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    status = models.CharField(
        max_length=12, choices=BillingStatus.choices, default=BillingStatus.ACTIVE
    )
    next_bill_at = models.DateField(null=True, blank=True, db_index=True)
    dunning_attempts = models.PositiveIntegerField(default=0)
    coupon_code = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "billing_subscription"
        ordering = ["-created_at"]


class Retainer(BaseModel):
    """A recurring client<->provider retainer with included hours + overage."""

    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, null=True, blank=True, related_name="retainers"
    )
    client_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="retainers",
    )
    client_name = models.CharField(max_length=200, blank=True, default="")
    monthly_amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    hours_included = models.PositiveIntegerField(default=0)
    hours_used = models.PositiveIntegerField(default=0)
    overage_rate = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO)
    deliverables = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=12, choices=BillingStatus.choices, default=BillingStatus.ACTIVE
    )
    next_bill_at = models.DateField(null=True, blank=True, db_index=True)
    renews_at = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "billing_retainer"
        ordering = ["-created_at"]

    @property
    def overage_hours(self) -> int:
        return max(0, self.hours_used - self.hours_included)


class Coupon(BaseModel):
    code = models.CharField(max_length=40, unique=True, db_index=True)
    percent_off = models.PositiveIntegerField(default=0)
    amount_off = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    active = models.BooleanField(default=True)
    max_redemptions = models.PositiveIntegerField(default=0)  # 0 = unlimited
    redemptions = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "billing_coupon"

    def discount(self, amount: Decimal) -> Decimal:
        if self.percent_off:
            return (amount * Decimal(self.percent_off) / Decimal("100")).quantize(Decimal("0.01"))
        return min(self.amount_off, amount)


class Compensation(BaseModel):
    """Platform-issued make-good (service credit or refund) for an incident/SLA breach."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="compensations",
    )
    reference = models.CharField(max_length=64, db_index=True)
    kind = models.CharField(max_length=12, default="credit")  # credit|refund
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    reason = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=16, default="issued")

    class Meta:
        db_table = "billing_compensation"
        ordering = ["-created_at"]


class PayoutBatch(BaseModel):
    """A weekly payout run.

    Without PAYOUT_REQUIRE_APPROVAL the job pays at once and the batch ends `processed` (the
    earlier behaviour). With it, the job only drafts the batch (maker). A different staff user
    approves it (checker), a bank file is exported, and staff mark it paid after the bank
    confirms.
    """

    STATUS = [
        ("draft", "Draft, waiting for a checker"),
        ("approved", "Approved"),
        ("exported", "Bank file exported"),
        ("paid", "Paid"),
        ("cancelled", "Cancelled"),
        ("processed", "Processed"),
    ]
    reference = models.CharField(max_length=64, db_index=True)
    currency = models.CharField(max_length=3, default="USD")
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    item_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=16, choices=STATUS, default="processed")
    maker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payout_batches_made",
    )
    checker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payout_batches_checked",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "billing_payout_batch"
        ordering = ["-created_at"]


class PayoutBatchItem(BaseModel):
    """One provider's payout in a batch. Holds a masked destination only, never a full account."""

    batch = models.ForeignKey(PayoutBatch, on_delete=models.CASCADE, related_name="items")
    provider_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payout_batch_items"
    )
    destination = models.ForeignKey(
        "finance.PayoutDestination", on_delete=models.PROTECT, related_name="batch_items"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="EGP")
    reference = models.CharField(max_length=64, db_index=True)
    status = models.CharField(max_length=16, default="pending")  # pending|in_transit|paid

    class Meta:
        db_table = "billing_payout_batch_item"
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["batch", "provider_user"], name="uniq_batch_provider"),
        ]


class BillingInvoiceRun(BaseModel):
    """Audit record of a billing cycle run (subscription or retainer charge)."""

    subject_type = models.CharField(max_length=16)  # subscription|retainer
    subject_id = models.CharField(max_length=64, db_index=True)
    reference = models.CharField(max_length=64, db_index=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    status = models.CharField(max_length=16, default="charged")  # charged|failed|dunning
    detail = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "billing_invoice_run"
        ordering = ["-created_at"]
