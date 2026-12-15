"""
Growth domain (Spec 15): referrals, server-side analytics events, lifecycle messaging rules.

Nothing here moves money by itself. A referral reward becomes a ledger posting plus a `Credit`
row, and only through `referrals.grant_rewards` after the referred user's first accepted milestone.
"""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel

ZERO = Decimal("0.00")


# ── Referrals ────────────────────────────────────────────────────────────────
class ReferralCode(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="referral_code"
    )
    code = models.CharField(max_length=16, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "growth_referral_code"

    def __str__(self) -> str:
        return self.code


class ReferralStatus(models.TextChoices):
    PENDING = "pending", "Pending first accepted milestone"
    HELD = "held", "Held for staff review"
    REWARDED = "rewarded", "Rewarded"
    REJECTED = "rejected", "Rejected"


class Referral(BaseModel):
    """One row per referred user. A user can be referred once."""

    code = models.ForeignKey(ReferralCode, on_delete=models.PROTECT, related_name="referrals")
    referrer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="referrals_made"
    )
    referred = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="referral_received"
    )
    status = models.CharField(
        max_length=12, choices=ReferralStatus.choices, default=ReferralStatus.PENDING, db_index=True
    )
    # Only salted hashes are stored, never the raw address or device id.
    ip_hash = models.CharField(max_length=64, blank=True, default="", db_index=True)
    device_hash = models.CharField(max_length=64, blank=True, default="", db_index=True)
    flags = models.JSONField(default=list, blank=True)  # e.g. ["ip_burst", "device_reuse"]
    qualified_at = models.DateTimeField(null=True, blank=True)
    milestone_uuid = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = "growth_referral"
        ordering = ["-created_at"]


class RewardRole(models.TextChoices):
    REFERRER = "referrer", "Referrer"
    REFERRED = "referred", "Referred user"


class ReferralReward(BaseModel):
    referral = models.ForeignKey(Referral, on_delete=models.CASCADE, related_name="rewards")
    beneficiary = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="referral_rewards"
    )
    role = models.CharField(max_length=10, choices=RewardRole.choices)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    # Ledger transaction reference ("referral_reward", reference) and the Credit row share it.
    ledger_reference = models.CharField(max_length=96, unique=True)

    class Meta:
        db_table = "growth_referral_reward"
        constraints = [
            models.UniqueConstraint(fields=["referral", "role"], name="uq_reward_referral_role"),
        ]


# ── Analytics ────────────────────────────────────────────────────────────────
class AnalyticsEvent(models.Model):
    """
    A product event, stored only with analytics consent. `user_hash` is a keyed hash of the user's
    uuid, so the table has no direct identifier.

    shortcut: one plain table with a (name, ts) index. Partition by month and add a daily rollup
    table when it passes a few million rows.
    """

    name = models.CharField(max_length=64)
    user_hash = models.CharField(max_length=64, db_index=True)
    organization_id = models.CharField(max_length=64, blank=True, default="")
    props = models.JSONField(default=dict, blank=True)
    source = models.CharField(max_length=8, default="server")  # server | client
    ts = models.DateTimeField(db_index=True)

    class Meta:
        db_table = "growth_analytics_event"
        indexes = [models.Index(fields=["name", "ts"])]


# ── Lifecycle messaging ──────────────────────────────────────────────────────
class LifecycleTrigger(models.TextChoices):
    PROFILE_INCOMPLETE = "profile_incomplete", "Onboarding not finished"
    INTAKE_ABANDONED = "intake_abandoned", "Request left in draft"
    CONTRACT_UNFUNDED = "contract_unfunded", "Signed contract with no funded milestone"


class LifecycleChannel(models.TextChoices):
    IN_APP = "in_app", "In-app notification"
    EMAIL = "email", "Email (needs marketing opt-in)"
    # Needs LIFECYCLE_WHATSAPP_ENABLED, the user's WhatsApp marketing opt-in, a number and the
    # rule's approved template (BLOCKED-OWNER: a WhatsApp Business account and approved templates).
    WHATSAPP = "whatsapp", "WhatsApp (needs marketing opt-in, a number and an approved template)"


class ContentSource(models.TextChoices):
    TEMPLATE = "template", "Written by staff"
    AI = "ai", "Written by AI (stays draft until staff approve)"


class LifecycleRule(BaseModel):
    key = models.SlugField(max_length=64, unique=True)
    trigger = models.CharField(max_length=24, choices=LifecycleTrigger.choices)
    delay_hours = models.PositiveIntegerField(default=24)
    channel = models.CharField(
        max_length=8, choices=LifecycleChannel.choices, default=LifecycleChannel.IN_APP
    )
    content_source = models.CharField(
        max_length=10, choices=ContentSource.choices, default=ContentSource.TEMPLATE
    )
    subject_en = models.CharField(max_length=255)
    subject_ar = models.CharField(max_length=255, blank=True, default="")
    body_en = models.CharField(max_length=1000)
    body_ar = models.CharField(max_length=1000, blank=True, default="")
    # Frequency caps: per rule and user, and per user across all rules in 7 days.
    max_per_user = models.PositiveIntegerField(default=1)
    weekly_cap = models.PositiveIntegerField(default=2)
    # WhatsApp channel only: the name of the marketing template Meta approved (the message body
    # goes in as its one variable). Empty means nothing is sent on WhatsApp for this rule.
    whatsapp_template = models.CharField(max_length=64, blank=True, default="")
    # Off until staff turn it on. Nothing is produced for a disabled rule.
    enabled = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "growth_lifecycle_rule"
        ordering = ["key"]

    def __str__(self) -> str:
        return self.key


class MessageStatus(models.TextChoices):
    DRAFT = "draft", "Draft (needs staff approval)"
    QUEUED = "queued", "Queued (e-mail waits for the sender)"
    DELIVERED = "delivered", "Delivered"
    CANCELLED = "cancelled", "Cancelled"


class LifecycleMessage(BaseModel):
    rule = models.ForeignKey(LifecycleRule, on_delete=models.CASCADE, related_name="messages")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lifecycle_messages"
    )
    subject_ref = models.CharField(max_length=64, blank=True, default="")
    channel = models.CharField(max_length=8, choices=LifecycleChannel.choices)
    locale = models.CharField(max_length=8, default="en")
    subject = models.CharField(max_length=255)
    body = models.CharField(max_length=1000)
    status = models.CharField(
        max_length=10, choices=MessageStatus.choices, default=MessageStatus.DRAFT, db_index=True
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta:
        db_table = "growth_lifecycle_message"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["rule", "user", "subject_ref"], name="uq_lifecycle_rule_user_subject"
            ),
        ]
