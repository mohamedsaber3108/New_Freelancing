"""
Platform shared layer + freelancer growth/CRM (blueprint Domains 12, 13 + shared surfaces).

Persisted per-user state: notifications, notification/profile/privacy/AI-memory settings,
match preferences, support tickets, conversations, CRM leads/clients. Read surfaces
(calendar/documents/data-room/system-status/growth/learning/launchpad/overview/analytics)
are computed projections with empty-but-valid defaults when there is no data.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class PlatformNotification(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="platform_notifications"
    )
    category = models.CharField(max_length=16, default="system")
    title = models.CharField(max_length=255)
    body = models.CharField(max_length=1000, blank=True, default="")
    read = models.BooleanField(default=False)
    archived = models.BooleanField(default=False)
    important = models.BooleanField(default=False)
    # Spec 07: what happened and to what. `type` and `entity` drive de-duplication and the
    # email template; both stay blank on notifications created before the engine existed.
    type = models.CharField(max_length=64, blank=True, default="")
    entity = models.CharField(max_length=64, blank=True, default="")
    data = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "platform_notification"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "type", "entity", "created_at"])]


class NotificationDelivery(BaseModel):
    """One notification sent on one channel. Unique per (notification, channel), so a retried
    fan-out never sends twice. `email_digest` rows wait as `pending` until the digest runs."""

    notification = models.ForeignKey(
        PlatformNotification, on_delete=models.CASCADE, related_name="deliveries"
    )
    channel = models.CharField(max_length=16)  # in_app|push|email|email_digest|whatsapp
    status = models.CharField(max_length=12, default="pending")  # pending|sent|skipped|failed
    detail = models.CharField(max_length=300, blank=True, default="")
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "platform_notification_delivery"
        constraints = [
            models.UniqueConstraint(
                fields=["notification", "channel"], name="platform_delivery_once_per_channel"
            )
        ]
        indexes = [models.Index(fields=["channel", "status"])]


class EmailSuppression(BaseModel):
    """An address that bounced or complained. No email of any kind is sent to it."""

    email = models.EmailField(unique=True)
    reason = models.CharField(max_length=32)  # bounced|complained|unsubscribed_all
    detail = models.CharField(max_length=300, blank=True, default="")

    class Meta:
        db_table = "platform_email_suppression"


class NotificationPreference(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_preference"
    )
    channels = models.JSONField(default=list, blank=True)  # [NotificationChannelPrefs]
    digest = models.CharField(max_length=8, default="daily")  # off|daily|weekly
    quiet_hours = models.JSONField(default=dict, blank=True)
    # E.164 number for the WhatsApp channel. Used only when the user opted in per category.
    whatsapp_number = models.CharField(max_length=20, blank=True, default="")

    class Meta:
        db_table = "platform_notification_preference"


class ProfileSettings(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile_settings"
    )
    full_name = models.CharField(max_length=200, blank=True, default="")
    headline = models.CharField(max_length=255, blank=True, default="")
    bio = models.TextField(blank=True, default="")
    avatar_url = models.CharField(max_length=500, blank=True, default="")
    skills = models.JSONField(default=list, blank=True)
    languages = models.JSONField(default=list, blank=True)  # [{name,level}]
    location = models.CharField(max_length=160, blank=True, default="")
    timezone = models.CharField(max_length=64, default="UTC")
    pronouns = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        db_table = "platform_profile_settings"


class PrivacySettings(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="privacy_settings"
    )
    profile_visibility = models.CharField(max_length=16, default="public")
    search_indexing = models.BooleanField(default=True)
    show_earnings = models.BooleanField(default=False)
    data_permissions = models.JSONField(default=list, blank=True)
    portfolio_permissions = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "platform_privacy_settings"


class FreelancerPreferences(BaseModel):
    """Freelancer-only settings that no other model holds (rates floor, alert switches)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="freelancer_preferences"
    )
    minimum_project_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notify_new_matches = models.BooleanField(default=True)
    notify_proposal_updates = models.BooleanField(default=True)
    notify_payments = models.BooleanField(default=True)
    notify_weekly_digest = models.BooleanField(default=True)

    class Meta:
        db_table = "platform_freelancer_preferences"


class AIMemorySettings(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_memory_settings"
    )
    enabled = models.BooleanField(default=True)
    scopes = models.JSONField(default=list, blank=True)
    access = models.JSONField(default=list, blank=True)
    recent_memories = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "platform_ai_memory_settings"


class MatchPreferences(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="match_preferences"
    )
    min_budget = models.PositiveIntegerField(default=0)
    hours_per_week = models.PositiveIntegerField(default=20)
    engagement_types = models.JSONField(default=list, blank=True)
    industries = models.JSONField(default=list, blank=True)
    auto_match = models.BooleanField(default=True)

    class Meta:
        db_table = "platform_match_preferences"


class SupportTicket(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="support_tickets"
    )
    subject = models.CharField(max_length=255)
    category = models.CharField(max_length=64, default="general")
    priority = models.CharField(max_length=8, default="normal")  # low|normal|high|urgent
    status = models.CharField(max_length=16, default="open")
    resolution = models.CharField(max_length=1000, blank=True, default="")
    messages = models.JSONField(default=list, blank=True)
    # Support inbox (Spec 12). Due times are fixed when the ticket opens (see platform.support).
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tickets",
    )
    first_response_due_at = models.DateTimeField(null=True, blank=True, db_index=True)
    resolution_due_at = models.DateTimeField(null=True, blank=True, db_index=True)
    first_response_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "platform_support_ticket"
        ordering = ["-created_at"]


class Conversation(BaseModel):
    title = models.CharField(max_length=255)
    kind = models.CharField(max_length=12, default="client")
    participants = models.JSONField(default=list, blank=True)
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="conversations", blank=True
    )
    project = models.CharField(max_length=160, blank=True, default="")
    last_message = models.CharField(max_length=1000, blank=True, default="")
    last_at = models.DateTimeField(null=True, blank=True)
    archived = models.BooleanField(default=False)
    messages = models.JSONField(default=list, blank=True)  # [ChatMessage-ish]

    class Meta:
        db_table = "platform_conversation"
        ordering = ["-last_at", "-created_at"]


class Message(BaseModel):
    """One chat message (MS-01). Replaces the JSON list in Conversation.messages.

    Rows copied from the old JSON list keep the whole original dict in `legacy`, so the
    API can return them unchanged. The old JSON column stays until the owner cuts over.
    """

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="rows")
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="platform_messages",
    )
    author = models.CharField(max_length=255, blank=True, default="")
    author_role = models.CharField(max_length=64, blank=True, default="")
    body = models.TextField(blank=True, default="")
    read_at = models.DateTimeField(null=True, blank=True)
    flagged = models.BooleanField(default=False, db_index=True)
    legacy = models.JSONField(null=True, blank=True)  # original JSON item, if copied
    # Spec 07: structured cards, replies, edit/delete marks and a per-conversation sequence.
    kind = models.CharField(max_length=8, default="text")  # text|offer|system|file
    payload = models.JSONField(default=dict, blank=True)  # offer card data, file ids, mask info
    reply_to = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="replies"
    )
    edited_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    # 1, 2, 3 ... per conversation, assigned under the conversation row lock. Clients use it to
    # ask "what did I miss since seq N".
    seq = models.PositiveBigIntegerField(default=0)

    class Meta:
        db_table = "platform_message"
        ordering = ["id"]
        indexes = [
            models.Index(fields=["conversation", "id"]),
            models.Index(fields=["conversation", "seq"], name="platform_message_conv_seq"),
        ]


class Lead(BaseModel):
    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="crm_leads"
    )
    name = models.CharField(max_length=200)
    company = models.CharField(max_length=200, blank=True, default="")
    source = models.CharField(max_length=120, blank=True, default="")
    stage = models.CharField(
        max_length=16, default="new"
    )  # new|qualified|proposal|negotiation|won|lost
    value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    next_step = models.CharField(max_length=255, blank=True, default="")
    next_step_at = models.DateField(null=True, blank=True)
    notes = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "platform_lead"
        ordering = ["-created_at"]


class ClientRecord(BaseModel):
    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="crm_clients"
    )
    name = models.CharField(max_length=200)
    company = models.CharField(max_length=200, blank=True, default="")
    since = models.DateField(null=True, blank=True)
    projects = models.PositiveIntegerField(default=0)
    lifetime_value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    last_engagement = models.CharField(max_length=120, blank=True, default="")
    satisfaction = models.FloatField(default=0)
    risk = models.CharField(max_length=8, default="low")
    payment_status = models.CharField(max_length=8, default="current")
    notes = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "platform_client_record"
        ordering = ["-created_at"]


# ── Calendar / Documents / Data room (P6: real models behind M8 surfaces) ──────
class CalendarEvent(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="calendar_events"
    )
    title = models.CharField(max_length=255)
    kind = models.CharField(
        max_length=16, default="meeting"
    )  # meeting|deadline|milestone|booking|availability|event
    date = models.DateField()
    start = models.CharField(max_length=8, blank=True, default="")  # "09:00"
    end = models.CharField(max_length=8, blank=True, default="")
    project = models.CharField(max_length=160, blank=True, default="")
    attendees = models.JSONField(default=list, blank=True)
    location = models.CharField(max_length=200, blank=True, default="")
    note = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "platform_calendar_event"
        ordering = ["date", "start"]


class DocumentFolder(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="document_folders"
    )
    name = models.CharField(max_length=160)

    class Meta:
        db_table = "platform_document_folder"
        ordering = ["name"]


class Document(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="documents"
    )
    folder = models.ForeignKey(
        DocumentFolder, on_delete=models.SET_NULL, null=True, blank=True, related_name="documents"
    )
    name = models.CharField(max_length=255)
    doc_type = models.CharField(max_length=32, default="file")
    size = models.CharField(max_length=32, blank=True, default="")
    tags = models.JSONField(default=list, blank=True)
    owner_name = models.CharField(max_length=200, blank=True, default="")
    versions = models.JSONField(default=list, blank=True)
    permissions = models.JSONField(default=list, blank=True)
    activity = models.JSONField(default=list, blank=True)
    restricted = models.BooleanField(default=False)
    preview_text = models.CharField(max_length=1000, blank=True, default="")

    class Meta:
        db_table = "platform_document"
        ordering = ["-updated_at"]


class DataRoom(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="data_rooms"
    )
    project = models.CharField(max_length=200, blank=True, default="")
    status = models.CharField(max_length=12, default="active")  # active|expiring|closed
    expires_at = models.DateField(null=True, blank=True)
    download_control = models.CharField(
        max_length=12, default="watermarked"
    )  # blocked|watermarked|allowed
    files = models.JSONField(default=list, blank=True)  # [{id,name,classification,size}]
    roles = models.JSONField(default=list, blank=True)  # [{role,access,members}]
    access_log = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "platform_data_room"
        ordering = ["-created_at"]


# ── Freelancer growth OS (Spec 10) ──────────────────────────────────────────────
class SavedSearch(BaseModel):
    """A provider's saved opportunity search. `filters`: {query, minBudget, skills[]}."""

    ALERT_MODES = [("instant", "Instant"), ("digest", "Digest")]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_searches"
    )
    kind = models.CharField(max_length=16, default="request")
    name = models.CharField(max_length=120, blank=True, default="")
    filters = models.JSONField(default=dict, blank=True)
    alert_mode = models.CharField(max_length=8, choices=ALERT_MODES, default="digest")
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "platform_saved_search"
        ordering = ["-created_at"]


class SavedSearchHit(BaseModel):
    """A new request that matched a saved search. Digest hits wait here until the digest runs."""

    search = models.ForeignKey(SavedSearch, on_delete=models.CASCADE, related_name="hits")
    request_uuid = models.UUIDField(db_index=True)
    score = models.PositiveIntegerField(default=0)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "platform_saved_search_hit"
        constraints = [
            models.UniqueConstraint(fields=["search", "request_uuid"], name="uniq_search_hit")
        ]


class PriceStat(BaseModel):
    """Accepted-proposal price quartiles for one skill cluster, scope size and currency."""

    skill_cluster = models.CharField(max_length=80)
    scope_size = models.CharField(max_length=8)  # small|medium|large
    currency = models.CharField(max_length=3)
    p25 = models.DecimalField(max_digits=14, decimal_places=2)
    p50 = models.DecimalField(max_digits=14, decimal_places=2)
    p75 = models.DecimalField(max_digits=14, decimal_places=2)
    n = models.PositiveIntegerField()
    computed_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "platform_price_stat"
        constraints = [
            models.UniqueConstraint(
                fields=["skill_cluster", "scope_size", "currency"], name="uniq_price_stat"
            )
        ]


class FreelancerPlanPrice(BaseModel):
    """Price of a Freelancer Pro interval. The owner sets it. No row is seeded, so no price is
    shown or charged until the owner decides one."""

    plan = models.CharField(max_length=32, default="freelancer_pro")
    interval = models.CharField(max_length=8, default="monthly")  # monthly|annual
    amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="EGP")
    active = models.BooleanField(default=False)

    class Meta:
        db_table = "platform_freelancer_plan_price"
        constraints = [
            models.UniqueConstraint(fields=["plan", "interval"], name="uniq_plan_interval")
        ]


class ProposalReviewRequest(BaseModel):
    """A new freelancer asks an experienced one to read their first proposal (Spec 10 task 11).
    Optional and free. The reviewer sees only the cover letter, never the client or the price."""

    proposal = models.OneToOneField(
        "engagement.Proposal", on_delete=models.CASCADE, related_name="review_request"
    )
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="proposal_review_requests"
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="proposal_reviews_given",
    )
    status = models.CharField(max_length=10, default="open", db_index=True)  # open|done|cancelled
    comment = models.TextField(blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "platform_proposal_review_request"
        ordering = ["created_at"]
