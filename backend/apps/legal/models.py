"""
Legal / Privacy / Consent / Data-governance models (spec 10 §7–8, §18–25, §40).

Design principles enforced here:
  - Policy versions are IMMUTABLE once published (content_hash + lifecycle); never edited in place.
  - Terms acceptance, privacy-notice acknowledgement, cookie consent and marketing consent are
    SEPARATE records — never one generic `accepted=true`.
  - The BACKEND is the source of truth; the frontend consent store is a cache/UX layer.
  - Jurisdiction-specific legal VALUES (deadlines, bases, retention periods) are configuration,
    not code, and default to review-pending so nothing fabricates a legal fact.

All models use the house BaseModel (public UUID + timestamps).
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


# ── Jurisdiction rules (spec §3, §7, §47) ───────────────────────────────────
class Jurisdiction(BaseModel):
    """A legal jurisdiction USAM operates in or plans to (EG, SA, …)."""

    code = models.CharField(max_length=8, unique=True, db_index=True)  # ISO 3166-1 alpha-2
    name = models.CharField(max_length=120)
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "legal_jurisdiction"
        ordering = ["code"]

    def __str__(self) -> str:
        return self.code


class JurisdictionRuleSet(BaseModel):
    """
    Versioned, configurable rule pack for a jurisdiction. VALUES must be confirmed by counsel;
    unset/zero values mean "requires legal review" and MUST NOT be treated as final.
    """

    jurisdiction = models.ForeignKey(
        Jurisdiction, on_delete=models.CASCADE, related_name="rule_sets"
    )
    rule_version = models.CharField(max_length=32)  # e.g. "2026.09"
    # Marketing / consent
    marketing_prior_consent_required = models.BooleanField(default=True)
    marketing_easy_withdrawal_required = models.BooleanField(default=True)
    cookie_optional_requires_consent = models.BooleanField(default=True)
    # Deadlines (DAYS/HOURS). 0 = unconfigured → requires legal review.
    privacy_request_deadline_days = models.PositiveIntegerField(default=0)
    breach_authority_notification_hours = models.PositiveIntegerField(default=0)
    breach_subject_notification_days = models.PositiveIntegerField(default=0)
    minimum_age = models.PositiveIntegerField(default=18)
    cross_border_permit_review_required = models.BooleanField(default=True)
    # Free-form notes capturing the "REQUIRES LEGAL REVIEW" caveats.
    review_notes = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "legal_jurisdiction_rule_set"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["jurisdiction", "rule_version"], name="uq_jurisdiction_rule_version"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.jurisdiction.code}@{self.rule_version}"


# ── Policy documents + versions (spec §8) ───────────────────────────────────
class PolicyType(models.TextChoices):
    TERMS_OF_SERVICE = "terms_of_service", "Terms of Service"
    PRIVACY_POLICY = "privacy_policy", "Privacy Policy"
    COOKIE_POLICY = "cookie_policy", "Cookie Policy"
    ACCEPTABLE_USE = "acceptable_use", "Acceptable Use"
    AI_DATA_USE = "ai_data_use", "AI & Data Use"
    PAYMENT_TERMS = "payment_terms", "Payment Terms"
    REFUND_CANCELLATION = "refund_cancellation", "Refund & Cancellation"
    PAYMENT_SECURITY = "payment_security", "Payment Security"
    PROVIDER_TERMS = "provider_terms", "Provider Terms"
    BUSINESS_TERMS = "business_terms", "Business Terms"
    CANDIDATE_PRIVACY = "candidate_privacy", "Candidate Privacy"
    DATA_RIGHTS = "data_rights", "Data Rights"
    SECURITY = "security", "Security"
    SUBPROCESSORS = "subprocessors", "Subprocessors"
    INTERNATIONAL_TRANSFERS = "international_transfers", "International Transfers"


class PolicyLifecycle(models.TextChoices):
    DRAFT = "draft", "Draft"
    LEGAL_REVIEW = "legal_review", "Legal review"
    APPROVED = "approved", "Approved"
    SCHEDULED = "scheduled", "Scheduled"
    PUBLISHED = "published", "Published"
    SUPERSEDED = "superseded", "Superseded"
    ARCHIVED = "archived", "Archived"


class PolicyDocument(BaseModel):
    """A policy by type. Holds many immutable versions over time."""

    policy_type = models.CharField(
        max_length=40, choices=PolicyType.choices, unique=True, db_index=True
    )
    # The frontend `legalDocuments` docKey this maps to (e.g. "payments-refunds").
    frontend_key = models.CharField(max_length=64, blank=True, default="")
    requires_legal_review = models.BooleanField(default=True)

    class Meta:
        db_table = "legal_policy_document"
        ordering = ["policy_type"]

    def __str__(self) -> str:
        return self.policy_type

    def current_version(self):
        published = getattr(self, "published_versions", None)  # set by a Prefetch(to_attr=...)
        if published is not None:
            return published[0] if published else None
        return (
            self.versions.filter(status=PolicyLifecycle.PUBLISHED).order_by("-published_at").first()
        )


class PolicyVersion(BaseModel):
    """
    An immutable published version of a policy. Once `status == published` the content fields
    must not change (enforced in the service layer; `content_hash` is the integrity anchor).
    """

    document = models.ForeignKey(PolicyDocument, on_delete=models.CASCADE, related_name="versions")
    semantic_version = models.CharField(max_length=32)  # e.g. "2026.06.01"
    jurisdiction = models.CharField(max_length=8, blank=True, default="")  # "" = global
    audience = models.CharField(max_length=32, blank=True, default="all")
    locale = models.CharField(max_length=8, default="en")
    status = models.CharField(
        max_length=16, choices=PolicyLifecycle.choices, default=PolicyLifecycle.DRAFT, db_index=True
    )
    title = models.CharField(max_length=200, blank=True, default="")
    title_ar = models.CharField(max_length=200, blank=True, default="")
    body = models.TextField(blank=True, default="")  # plain-text/intro fallback
    body_ar = models.TextField(blank=True, default="")
    # Structured, ordered sections: [{"heading": str, "body": str, "headingAr"?, "bodyAr"?}, ...]
    sections = models.JSONField(default=list, blank=True)
    updated_label = models.CharField(max_length=32, blank=True, default="")  # e.g. "2026-06-01"
    change_summary = models.TextField(blank=True, default="")
    material_change = models.BooleanField(default=False)
    reacceptance_required = models.BooleanField(default=False)
    content_hash = models.CharField(max_length=64, blank=True, default="", db_index=True)
    effective_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    supersedes = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="superseded_by"
    )
    approved_by = models.CharField(max_length=120, blank=True, default="")
    legal_review_reference = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        db_table = "legal_policy_version"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["document", "semantic_version", "jurisdiction", "locale"],
                name="uq_policy_version",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.document.policy_type} v{self.semantic_version} [{self.status}]"


class PolicyAcceptance(BaseModel):
    """
    Authoritative record that a user accepted a specific policy version. Replaces the
    frontend-only localStorage evidence. One row per (user, version).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="policy_acceptances"
    )
    version = models.ForeignKey(PolicyVersion, on_delete=models.PROTECT, related_name="acceptances")
    acceptance_type = models.CharField(max_length=32, default="accept")  # accept|acknowledge
    jurisdiction = models.CharField(max_length=8, blank=True, default="")
    locale = models.CharField(max_length=8, default="en")
    method = models.CharField(max_length=32, default="signup")  # signup|settings|interstitial|api
    accepted_at = models.DateTimeField(auto_now_add=True, db_index=True)
    evidence_ref = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        db_table = "legal_policy_acceptance"
        ordering = ["-accepted_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "version"], name="uq_policy_acceptance"),
        ]


# ── Consent engine (spec §6–7) ───────────────────────────────────────────────
class ConsentPurpose(models.TextChoices):
    TERMS = "terms", "Terms acceptance"
    PRIVACY_NOTICE = "privacy_notice", "Privacy notice acknowledgement"
    COOKIE_FUNCTIONAL = "cookie_functional", "Functional cookies"
    COOKIE_ANALYTICS = "cookie_analytics", "Analytics cookies"
    COOKIE_MARKETING = "cookie_marketing", "Marketing cookies"
    MARKETING_EMAIL = "marketing_email", "Marketing email"
    MARKETING_SMS = "marketing_sms", "Marketing SMS"
    MARKETING_PUSH = "marketing_push", "Marketing push"
    MARKETING_WHATSAPP = "marketing_whatsapp", "Marketing WhatsApp"
    AI_PROCESSING = "ai_processing", "AI processing"


class ConsentStatus(models.TextChoices):
    GRANTED = "granted", "Granted"
    DENIED = "denied", "Denied"
    WITHDRAWN = "withdrawn", "Withdrawn"
    EXPIRED = "expired", "Expired"


class ConsentRecord(BaseModel):
    """
    A single consent decision for a single purpose. Separate purposes = separate records.
    Never collapse multiple purposes into one `accepted=true`.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="consent_records"
    )
    purpose = models.CharField(max_length=40, choices=ConsentPurpose.choices, db_index=True)
    status = models.CharField(
        max_length=16, choices=ConsentStatus.choices, default=ConsentStatus.DENIED, db_index=True
    )
    jurisdiction = models.CharField(max_length=8, blank=True, default="")
    jurisdiction_rule_version = models.CharField(max_length=32, blank=True, default="")
    consent_version = models.CharField(max_length=32, blank=True, default="")
    method = models.CharField(max_length=32, default="settings")  # signup|settings|banner|api
    ui_surface = models.CharField(max_length=64, blank=True, default="")
    locale = models.CharField(max_length=8, default="en")
    policy_version = models.ForeignKey(
        PolicyVersion, null=True, blank=True, on_delete=models.SET_NULL, related_name="consents"
    )
    granted_at = models.DateTimeField(null=True, blank=True)
    denied_at = models.DateTimeField(null=True, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "legal_consent_record"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "purpose"], name="uq_consent_user_purpose"),
        ]

    def __str__(self) -> str:
        return f"{self.user_id}:{self.purpose}={self.status}"


# ── Cookie + marketing preferences (spec §4, §6) ─────────────────────────────
class CookiePreference(BaseModel):
    """
    Authenticated-user cookie preferences. The anonymous/local store syncs here on sign-in.
    Optional categories default OFF; `necessary` is always on.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cookie_preference"
    )
    functional = models.BooleanField(default=False)
    analytics = models.BooleanField(default=False)
    marketing = models.BooleanField(default=False)
    consent_version = models.CharField(max_length=32, blank=True, default="")
    jurisdiction_rule_version = models.CharField(max_length=32, blank=True, default="")
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "legal_cookie_preference"

    def __str__(self) -> str:
        return f"cookies:{self.user_id}"


class MarketingPreference(BaseModel):
    """
    Marketing channel opt-ins + a suppression flag so a later contact import cannot silently
    re-enable marketing after withdrawal (spec §6, §32).
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="marketing_preference"
    )
    email = models.BooleanField(default=False)
    sms = models.BooleanField(default=False)
    push = models.BooleanField(default=False)
    partner = models.BooleanField(default=False)
    # Marketing messages on WhatsApp (spec 15 req 5). Separate from the per-category WhatsApp flag
    # for account alerts in the notification preferences: this one covers lifecycle messages only.
    whatsapp = models.BooleanField(default=False)
    # Hard suppression: once set, channels stay off until the user explicitly re-opts in.
    suppressed = models.BooleanField(default=False, db_index=True)
    suppressed_at = models.DateTimeField(null=True, blank=True)
    updated_source = models.CharField(max_length=32, default="settings")

    class Meta:
        db_table = "legal_marketing_preference"

    def __str__(self) -> str:
        return f"marketing:{self.user_id}"


# ── Privacy requests + export + deletion (spec §18–20) ───────────────────────
class PrivacyRequestType(models.TextChoices):
    ACCESS = "access", "Access"
    RECTIFICATION = "rectification", "Rectification"
    DELETION = "deletion", "Deletion"
    RESTRICTION = "restriction", "Restriction"
    OBJECTION = "objection", "Objection"
    WITHDRAW_CONSENT = "withdraw_consent", "Withdraw consent"
    PORTABILITY_EXPORT = "portability_export", "Portability / export"
    MARKETING_OPT_OUT = "marketing_opt_out", "Marketing opt-out"
    AI_DECISION_REVIEW = "ai_decision_review", "AI decision review"
    OTHER = "other", "Other"


class PrivacyRequestStatus(models.TextChoices):
    SUBMITTED = "submitted", "Submitted"
    IDENTITY_CHECK = "identity_check", "Identity check"
    IN_REVIEW = "in_review", "In review"
    DATA_DISCOVERY = "data_discovery", "Data discovery"
    LEGAL_REVIEW = "legal_review", "Legal review"
    FULFILLMENT = "fulfillment", "Fulfillment"
    COMPLETED = "completed", "Completed"
    PARTIALLY_FULFILLED = "partially_fulfilled", "Partially fulfilled"
    DENIED_WITH_REASON = "denied_with_reason", "Denied with reason"
    CANCELLED = "cancelled", "Cancelled"


class PrivacyRequest(BaseModel):
    """A data-subject rights request. Deadline is derived from the jurisdiction rule set."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="privacy_requests"
    )
    request_type = models.CharField(max_length=32, choices=PrivacyRequestType.choices)
    status = models.CharField(
        max_length=24,
        choices=PrivacyRequestStatus.choices,
        default=PrivacyRequestStatus.SUBMITTED,
        db_index=True,
    )
    jurisdiction = models.CharField(max_length=8, blank=True, default="")
    detail = models.TextField(blank=True, default="")
    identity_verified = models.BooleanField(default=False)
    due_at = models.DateTimeField(null=True, blank=True)
    denial_reason = models.CharField(max_length=255, blank=True, default="")
    legal_hold_applied = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    assigned_to = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        db_table = "legal_privacy_request"
        ordering = ["-created_at"]


class DataExportRequest(BaseModel):
    """Secure async data export job (spec §19). Download links are short-lived."""

    STATUS = [
        ("requested", "Requested"),
        ("verifying_identity", "Verifying identity"),
        ("preparing", "Preparing"),
        ("ready", "Ready"),
        ("downloaded", "Downloaded"),
        ("expired", "Expired"),
        ("failed", "Failed"),
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="data_exports"
    )
    status = models.CharField(max_length=24, choices=STATUS, default="requested", db_index=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    file_ref = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "legal_data_export_request"
        ordering = ["-created_at"]


class ExportArtifact(BaseModel):
    """
    The generated export package for a DataExportRequest (spec §19, prompt §2). Holds a storage
    reference + integrity checksum + expiry. `payload` holds the serialized data when no external
    object store is configured; a real object store swaps it for a key in `storage_reference`.
    """

    STATUS = [
        ("queued", "Queued"),
        ("generating", "Generating"),
        ("ready", "Ready"),
        ("downloaded", "Downloaded"),
        ("expired", "Expired"),
        ("failed", "Failed"),
    ]
    request = models.ForeignKey(
        DataExportRequest, on_delete=models.CASCADE, related_name="artifacts"
    )
    storage_reference = models.CharField(max_length=255, blank=True, default="")
    content_type = models.CharField(max_length=64, default="application/json")
    size = models.PositiveIntegerField(default=0)
    checksum = models.CharField(max_length=64, blank=True, default="")
    # Inline payload used when no external object store is configured (never contains secrets).
    payload = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=16, choices=STATUS, default="queued", db_index=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    downloaded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "legal_export_artifact"
        ordering = ["-created_at"]


class AccountDeletionRequest(BaseModel):
    """
    Account deletion as a WORKFLOW record (spec §20) — never a blind row delete. The actual
    domain-aware erasure/anonymization is executed by a background job (BLOCKED until the
    cross-domain data-discovery is implemented — see gap report).
    """

    STATUS = [
        ("requested", "Requested"),
        ("reauth_required", "Re-authentication required"),
        ("checking_obligations", "Checking obligations"),
        ("blocked_by_hold", "Blocked by legal hold"),
        ("grace_period", "Grace period"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="deletion_requests"
    )
    status = models.CharField(max_length=24, choices=STATUS, default="requested", db_index=True)
    reason = models.TextField(blank=True, default="")
    grace_period_days = models.PositiveIntegerField(default=14)
    scheduled_purge_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "legal_account_deletion_request"
        ordering = ["-created_at"]


# ── Retention + legal hold (spec §21–22) ─────────────────────────────────────
class RetentionRule(BaseModel):
    """Configurable retention rule. Durations default to 0 = requires legal review."""

    ACTIONS = [
        ("delete", "Delete"),
        ("anonymize", "Anonymize"),
        ("pseudonymize", "Pseudonymize"),
        ("archive_restricted", "Archive restricted"),
        ("legal_hold", "Legal hold"),
    ]
    code = models.CharField(max_length=64, unique=True)
    jurisdiction = models.CharField(max_length=8, blank=True, default="")
    data_category = models.CharField(max_length=64)
    trigger = models.CharField(max_length=64)  # creation|account_closure|dispute_closure|...
    duration_days = models.PositiveIntegerField(default=0)
    action = models.CharField(max_length=24, choices=ACTIONS, default="anonymize")
    legal_basis = models.CharField(max_length=120, blank=True, default="")
    review_required = models.BooleanField(default=True)
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "legal_retention_rule"
        ordering = ["code"]


class RetentionExecution(BaseModel):
    """
    Record of a retention-rule execution run (spec §21/§39). Idempotent + resumable: each run
    records what it evaluated/affected/skipped so a re-run does not double-apply.
    """

    rule = models.ForeignKey("RetentionRule", on_delete=models.CASCADE, related_name="executions")
    status = models.CharField(max_length=16, default="completed")  # completed|failed|skipped
    evaluated = models.PositiveIntegerField(default=0)
    affected = models.PositiveIntegerField(default=0)
    skipped_hold = models.PositiveIntegerField(default=0)
    failures = models.PositiveIntegerField(default=0)
    note = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "legal_retention_execution"
        ordering = ["-created_at"]


class RetentionException(BaseModel):
    """An explicit exception that exempts a scope from a retention rule."""

    rule = models.ForeignKey("RetentionRule", on_delete=models.CASCADE, related_name="exceptions")
    scope_type = models.CharField(max_length=32)
    scope_id = models.CharField(max_length=64, db_index=True)
    reason = models.TextField(blank=True, default="")
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "legal_retention_exception"
        ordering = ["-created_at"]


class LegalHold(BaseModel):
    """A legal hold that blocks deletion/retention for an in-scope subject (spec §22)."""

    STATUS = [("active", "Active"), ("released", "Released")]
    scope_type = models.CharField(max_length=32)  # user|organization|project|...
    scope_id = models.CharField(max_length=64, db_index=True)
    reason = models.TextField()
    created_by = models.CharField(max_length=120, blank=True, default="")
    approved_by = models.CharField(max_length=120, blank=True, default="")
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=STATUS, default="active", db_index=True)

    class Meta:
        db_table = "legal_hold"
        ordering = ["-created_at"]


# ── Processor + transfer + authorization registries (spec §23–25, §48) ───────
class Processor(BaseModel):
    """Third-party data processor registry (spec §24). Activation is gated by review states."""

    STATUS = [
        ("proposed", "Proposed"),
        ("security_review", "Security review"),
        ("privacy_review", "Privacy review"),
        ("transfer_review", "Transfer review"),
        ("contract_review", "Contract review"),
        ("approved", "Approved"),
        ("active", "Active"),
        ("suspended", "Suspended"),
        ("terminated", "Terminated"),
    ]
    legal_name = models.CharField(max_length=200)
    service_name = models.CharField(max_length=120)
    category = models.CharField(max_length=48)  # hosting|payments|ai|analytics|email|kyc|...
    purpose = models.TextField(blank=True, default="")
    data_categories = models.JSONField(default=list, blank=True)
    processing_countries = models.JSONField(default=list, blank=True)
    storage_countries = models.JSONField(default=list, blank=True)
    role = models.CharField(max_length=24, default="processor")  # processor|controller
    dpa_status = models.CharField(max_length=24, default="pending")
    security_review_status = models.CharField(max_length=24, default="pending")
    privacy_review_status = models.CharField(max_length=24, default="pending")
    transfer_review_status = models.CharField(max_length=24, default="pending")
    contract_reference = models.CharField(max_length=120, blank=True, default="")
    status = models.CharField(max_length=24, choices=STATUS, default="proposed", db_index=True)
    public_disclosure = models.BooleanField(default=False)

    class Meta:
        db_table = "legal_processor"
        ordering = ["legal_name"]


class TransferAssessment(BaseModel):
    """Risk assessment attached to a DataTransfer (spec §23). Approval gates activation."""

    STATUS = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    transfer = models.ForeignKey(
        "DataTransfer", on_delete=models.CASCADE, related_name="assessments"
    )
    status = models.CharField(max_length=16, choices=STATUS, default="draft", db_index=True)
    safeguard_type = models.CharField(max_length=64, blank=True, default="")
    risk_notes = models.TextField(blank=True, default="")
    reviewed_by = models.CharField(max_length=120, blank=True, default="")
    decision_reason = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "legal_transfer_assessment"
        ordering = ["-created_at"]


class DataTransfer(BaseModel):
    """International data transfer register entry (spec §23)."""

    STATUS = [("proposed", "Proposed"), ("approved", "Approved"), ("blocked", "Blocked")]
    processor = models.ForeignKey(
        Processor, null=True, blank=True, on_delete=models.SET_NULL, related_name="transfers"
    )
    origin_country = models.CharField(max_length=8)
    destination_country = models.CharField(max_length=8)
    data_categories = models.JSONField(default=list, blank=True)
    purpose = models.TextField(blank=True, default="")
    sensitive_data = models.BooleanField(default=False)
    safeguard_type = models.CharField(max_length=64, blank=True, default="")
    assessment_reference = models.CharField(max_length=120, blank=True, default="")
    status = models.CharField(max_length=16, choices=STATUS, default="proposed", db_index=True)

    class Meta:
        db_table = "legal_data_transfer"
        ordering = ["-created_at"]


class RegulatoryAuthorization(BaseModel):
    """Licence/permit/registration tracking (spec §48). References must not be fabricated."""

    jurisdiction = models.CharField(max_length=8)
    authority = models.CharField(max_length=120, blank=True, default="")
    authorization_type = models.CharField(max_length=64)
    reference = models.CharField(max_length=120, blank=True, default="")
    scope = models.TextField(blank=True, default="")
    issued_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    renewal_due_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=24, default="not_configured", db_index=True)

    class Meta:
        db_table = "legal_regulatory_authorization"
        ordering = ["jurisdiction", "authorization_type"]


# ── Breach / incident (spec §33) ─────────────────────────────────────────────
class BreachIncident(BaseModel):
    """Privacy/security breach workflow (spec §33). Clocks come from JurisdictionRuleSet."""

    STATUS = [
        ("detected", "Detected"),
        ("triage", "Triage"),
        ("containment", "Containment"),
        ("assessment", "Assessment"),
        ("jurisdiction_impact", "Jurisdiction impact"),
        ("regulator_decision", "Regulator decision"),
        ("subject_decision", "Subject decision"),
        ("notification", "Notification"),
        ("remediation", "Remediation"),
        ("postmortem", "Postmortem"),
        ("closed", "Closed"),
    ]
    detected_at = models.DateTimeField(null=True, blank=True)
    awareness_at = models.DateTimeField(null=True, blank=True)
    data_categories = models.JSONField(default=list, blank=True)
    affected_subjects_estimate = models.PositiveIntegerField(default=0)
    jurisdictions = models.JSONField(default=list, blank=True)
    risk = models.CharField(max_length=16, default="unknown")
    regulator_notification_due_at = models.DateTimeField(null=True, blank=True)
    subject_notification_due_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=STATUS, default="detected", db_index=True)
    owner = models.CharField(max_length=120, blank=True, default="")
    regulator_notified_at = models.DateTimeField(null=True, blank=True)
    subject_notified_at = models.DateTimeField(null=True, blank=True)
    regulator_decision = models.CharField(max_length=32, blank=True, default="")
    subject_decision = models.CharField(max_length=32, blank=True, default="")
    deadline_review_required = models.BooleanField(default=False)

    class Meta:
        db_table = "legal_breach_incident"
        ordering = ["-created_at"]


class BreachEvent(BaseModel):
    """Audit trail of breach-incident state transitions + decisions (spec §33)."""

    incident = models.ForeignKey(BreachIncident, on_delete=models.CASCADE, related_name="events")
    from_status = models.CharField(max_length=24, blank=True, default="")
    to_status = models.CharField(max_length=24)
    note = models.CharField(max_length=255, blank=True, default="")
    actor = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        db_table = "legal_breach_event"
        ordering = ["created_at"]


# ── Legal entity configuration (spec 10B §43, Phase 9) ───────────────────────
class LegalEntityConfig(BaseModel):
    """
    Single authoritative source for the real legal/company identity facts that policies and
    legal pages depend on (entity name, site URL, addresses, contacts, DPO, governing law).

    Enforced as a singleton (`pk`/row guard in the service layer). Every field defaults to
    EMPTY and is treated as UNSET — a value is NEVER fabricated. `is_published` may only be set
    true once `missing_required_fields()` is empty, so a policy publication gate can refuse to
    present content as final while mandatory legal identity is missing.
    """

    # Identity
    legal_entity_name = models.CharField(max_length=200, blank=True, default="")
    trade_name = models.CharField(max_length=200, blank=True, default="")
    site_name = models.CharField(max_length=120, blank=True, default="")
    site_url = models.URLField(blank=True, default="")
    registered_address = models.TextField(blank=True, default="")
    registration_number = models.CharField(max_length=120, blank=True, default="")
    tax_vat_id = models.CharField(max_length=120, blank=True, default="")
    # Contacts
    legal_contact_email = models.EmailField(blank=True, default="")
    privacy_contact_email = models.EmailField(blank=True, default="")
    support_contact_email = models.EmailField(blank=True, default="")
    dpo_applicable = models.BooleanField(default=False)
    dpo_name = models.CharField(max_length=200, blank=True, default="")
    dpo_email = models.EmailField(blank=True, default="")
    # Jurisdiction
    governing_law = models.CharField(max_length=120, blank=True, default="")
    primary_jurisdiction = models.CharField(max_length=8, blank=True, default="")  # ISO alpha-2
    regulator_name = models.CharField(max_length=200, blank=True, default="")
    regulator_reference = models.CharField(max_length=200, blank=True, default="")
    # Publication guard
    is_published = models.BooleanField(default=False, db_index=True)
    review_notes = models.TextField(blank=True, default="")

    # Fields that MUST be set before legal content can be presented as final.
    REQUIRED_FIELDS_FOR_PUBLICATION = (
        "legal_entity_name",
        "site_name",
        "site_url",
        "registered_address",
        "legal_contact_email",
        "privacy_contact_email",
        "governing_law",
        "primary_jurisdiction",
    )

    class Meta:
        db_table = "legal_entity_config"
        verbose_name = "Legal entity configuration"
        verbose_name_plural = "Legal entity configuration"

    def __str__(self) -> str:
        return self.legal_entity_name or "(unconfigured legal entity)"

    def missing_required_fields(self) -> list[str]:
        """Required-for-publication fields that are still unset (empty)."""
        missing = []
        for f in self.REQUIRED_FIELDS_FOR_PUBLICATION:
            value = getattr(self, f, "")
            if value is None or (isinstance(value, str) and value.strip() == ""):
                missing.append(f)
        # If a DPO is applicable, its name + email are also required.
        if self.dpo_applicable:
            if not (self.dpo_name or "").strip():
                missing.append("dpo_name")
            if not (self.dpo_email or "").strip():
                missing.append("dpo_email")
        return missing

    def is_config_complete(self) -> bool:
        return not self.missing_required_fields()


# ── Per-domain deletion execution (spec §20, Phase 13) ───────────────────────
class DeletionDomainExecution(BaseModel):
    """
    Audit record of a single domain's treatment during an account-deletion run. One row per
    (deletion_request, domain). Makes the per-domain consumer layer idempotent (re-running a
    deletion skips domains already `done`) and fully auditable (what action ran, how many rows).
    """

    STATUS = [
        ("pending", "Pending"),
        ("done", "Done"),
        ("blocked", "Blocked"),
        ("skipped", "Skipped"),
        ("error", "Error"),
    ]
    request = models.ForeignKey(
        AccountDeletionRequest, on_delete=models.CASCADE, related_name="domain_executions"
    )
    domain = models.CharField(max_length=64, db_index=True)
    action = models.CharField(max_length=32)  # matches DELETION_MATRIX action
    status = models.CharField(max_length=16, choices=STATUS, default="pending", db_index=True)
    affected_count = models.PositiveIntegerField(default=0)
    detail = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "legal_deletion_domain_execution"
        ordering = ["domain"]
        constraints = [
            models.UniqueConstraint(
                fields=["request", "domain"], name="uq_deletion_domain_execution"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.domain}:{self.action}={self.status}"
