"""
Django admin registration for the legal/privacy domain.

Read-mostly, audit-friendly admin so legal/privacy operators manage configuration through the UI
rather than direct DB edits. Published policy versions are protected from in-place edits.
"""

from django.contrib import admin

from .models import (
    AccountDeletionRequest,
    BreachEvent,
    BreachIncident,
    ConsentRecord,
    CookiePreference,
    DataExportRequest,
    DataTransfer,
    DeletionDomainExecution,
    ExportArtifact,
    Jurisdiction,
    JurisdictionRuleSet,
    LegalEntityConfig,
    LegalHold,
    MarketingPreference,
    PolicyAcceptance,
    PolicyDocument,
    PolicyVersion,
    PrivacyRequest,
    Processor,
    RegulatoryAuthorization,
    RetentionException,
    RetentionExecution,
    RetentionRule,
    TransferAssessment,
)


@admin.register(LegalEntityConfig)
class LegalEntityConfigAdmin(admin.ModelAdmin):
    """Operator-managed legal identity. Values must be the real verified facts, never guessed."""

    list_display = ("legal_entity_name", "site_name", "primary_jurisdiction", "is_published")
    readonly_fields = ("content_complete_display",)

    @admin.display(description="Config complete?")
    def content_complete_display(self, obj):
        missing = obj.missing_required_fields() if obj else ["(unsaved)"]
        return "YES" if not missing else "MISSING: " + ", ".join(missing)


@admin.register(PolicyDocument)
class PolicyDocumentAdmin(admin.ModelAdmin):
    list_display = ("policy_type", "frontend_key", "requires_legal_review")
    search_fields = ("policy_type", "frontend_key")


@admin.register(PolicyVersion)
class PolicyVersionAdmin(admin.ModelAdmin):
    list_display = (
        "document",
        "semantic_version",
        "jurisdiction",
        "locale",
        "status",
        "published_at",
    )
    list_filter = ("status", "jurisdiction", "locale")
    search_fields = ("semantic_version", "title")

    def get_readonly_fields(self, request, obj=None):
        # A published version is immutable in the admin too.
        if obj and obj.status in ("published", "superseded"):
            return [f.name for f in obj._meta.fields]
        return ["content_hash", "published_at"]


@admin.register(PolicyAcceptance)
class PolicyAcceptanceAdmin(admin.ModelAdmin):
    list_display = ("user", "version", "acceptance_type", "accepted_at", "method")
    list_filter = ("acceptance_type", "method")
    raw_id_fields = ("user", "version")


@admin.register(ConsentRecord)
class ConsentRecordAdmin(admin.ModelAdmin):
    list_display = ("user", "purpose", "status", "method", "created_at")
    list_filter = ("purpose", "status")
    raw_id_fields = ("user",)


@admin.register(CookiePreference)
class CookiePreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "functional", "analytics", "marketing", "decided_at")
    raw_id_fields = ("user",)


@admin.register(MarketingPreference)
class MarketingPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "email", "sms", "push", "whatsapp", "suppressed")
    raw_id_fields = ("user",)


@admin.register(Jurisdiction)
class JurisdictionAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "active")


@admin.register(JurisdictionRuleSet)
class JurisdictionRuleSetAdmin(admin.ModelAdmin):
    list_display = ("jurisdiction", "rule_version", "is_active", "privacy_request_deadline_days")
    list_filter = ("is_active",)


@admin.register(PrivacyRequest)
class PrivacyRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "request_type", "status", "jurisdiction", "due_at", "created_at")
    list_filter = ("request_type", "status")
    raw_id_fields = ("user",)


@admin.register(DataExportRequest)
class DataExportRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "status", "expires_at", "created_at")
    list_filter = ("status",)
    raw_id_fields = ("user",)


@admin.register(AccountDeletionRequest)
class AccountDeletionRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "status", "scheduled_purge_at", "created_at")
    list_filter = ("status",)
    raw_id_fields = ("user",)


@admin.register(DeletionDomainExecution)
class DeletionDomainExecutionAdmin(admin.ModelAdmin):
    list_display = ("request", "domain", "action", "status", "affected_count")
    list_filter = ("status", "action")
    search_fields = ("domain",)
    raw_id_fields = ("request",)


@admin.register(RetentionRule)
class RetentionRuleAdmin(admin.ModelAdmin):
    list_display = ("code", "data_category", "trigger", "action", "duration_days", "active")
    list_filter = ("action", "active")


@admin.register(LegalHold)
class LegalHoldAdmin(admin.ModelAdmin):
    list_display = ("scope_type", "scope_id", "status", "created_at")
    list_filter = ("status", "scope_type")


@admin.register(Processor)
class ProcessorAdmin(admin.ModelAdmin):
    list_display = ("legal_name", "service_name", "category", "status", "public_disclosure")
    list_filter = ("status", "category")


@admin.register(DataTransfer)
class DataTransferAdmin(admin.ModelAdmin):
    list_display = ("processor", "origin_country", "destination_country", "status")
    list_filter = ("status",)


@admin.register(RegulatoryAuthorization)
class RegulatoryAuthorizationAdmin(admin.ModelAdmin):
    list_display = ("jurisdiction", "authorization_type", "status", "expires_at")
    list_filter = ("jurisdiction", "status")


@admin.register(BreachIncident)
class BreachIncidentAdmin(admin.ModelAdmin):
    list_display = (
        "uuid",
        "status",
        "risk",
        "detected_at",
        "deadline_review_required",
        "created_at",
    )
    list_filter = ("status", "risk", "deadline_review_required")


@admin.register(BreachEvent)
class BreachEventAdmin(admin.ModelAdmin):
    list_display = ("incident", "from_status", "to_status", "actor", "created_at")


@admin.register(ExportArtifact)
class ExportArtifactAdmin(admin.ModelAdmin):
    list_display = ("uuid", "request", "status", "size", "expires_at", "downloaded_at")
    list_filter = ("status",)
    readonly_fields = ("checksum", "payload", "storage_reference")


@admin.register(RetentionExecution)
class RetentionExecutionAdmin(admin.ModelAdmin):
    list_display = ("rule", "status", "evaluated", "affected", "skipped_hold", "created_at")
    list_filter = ("status",)


@admin.register(RetentionException)
class RetentionExceptionAdmin(admin.ModelAdmin):
    list_display = ("rule", "scope_type", "scope_id", "active")
    list_filter = ("active",)


@admin.register(TransferAssessment)
class TransferAssessmentAdmin(admin.ModelAdmin):
    list_display = ("transfer", "status", "safeguard_type", "reviewed_by", "created_at")
    list_filter = ("status",)
