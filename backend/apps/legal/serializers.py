"""DRF serializers for the legal/privacy API. Camel-case keys match the frontend contract."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import (
    AccountDeletionRequest,
    ConsentRecord,
    CookiePreference,
    DataExportRequest,
    MarketingPreference,
    PolicyDocument,
    PolicyVersion,
    PrivacyRequest,
)


class PolicyVersionSerializer(serializers.ModelSerializer):
    policyType = serializers.CharField(source="document.policy_type", read_only=True)
    semanticVersion = serializers.CharField(source="semantic_version")
    materialChange = serializers.BooleanField(source="material_change")
    reacceptanceRequired = serializers.BooleanField(source="reacceptance_required")
    contentHash = serializers.CharField(source="content_hash")
    effectiveAt = serializers.DateTimeField(source="effective_at")
    publishedAt = serializers.DateTimeField(source="published_at")
    titleAr = serializers.CharField(source="title_ar")
    bodyAr = serializers.CharField(source="body_ar")
    updatedLabel = serializers.CharField(source="updated_label")

    class Meta:
        model = PolicyVersion
        fields = [
            "uuid",
            "policyType",
            "semanticVersion",
            "jurisdiction",
            "audience",
            "locale",
            "status",
            "title",
            "titleAr",
            "body",
            "bodyAr",
            "sections",
            "updatedLabel",
            "changeSummary",
            "materialChange",
            "reacceptanceRequired",
            "contentHash",
            "effectiveAt",
            "publishedAt",
        ]
        extra_kwargs = {"changeSummary": {"source": "change_summary"}}


class PolicyDocumentSerializer(serializers.ModelSerializer):
    policyType = serializers.CharField(source="policy_type")
    frontendKey = serializers.CharField(source="frontend_key")
    requiresLegalReview = serializers.BooleanField(source="requires_legal_review")
    currentVersion = serializers.SerializerMethodField()

    class Meta:
        model = PolicyDocument
        fields = ["uuid", "policyType", "frontendKey", "requiresLegalReview", "currentVersion"]

    def get_currentVersion(self, obj):
        v = obj.current_version()
        return PolicyVersionSerializer(v).data if v else None


class ConsentRecordSerializer(serializers.ModelSerializer):
    grantedAt = serializers.DateTimeField(source="granted_at")
    withdrawnAt = serializers.DateTimeField(source="withdrawn_at")

    class Meta:
        model = ConsentRecord
        fields = ["uuid", "purpose", "status", "jurisdiction", "method", "grantedAt", "withdrawnAt"]


class CookiePreferenceSerializer(serializers.ModelSerializer):
    consentVersion = serializers.CharField(source="consent_version")
    decidedAt = serializers.DateTimeField(source="decided_at")

    class Meta:
        model = CookiePreference
        fields = ["functional", "analytics", "marketing", "consentVersion", "decidedAt"]


class MarketingPreferenceSerializer(serializers.ModelSerializer):
    # Read only. The screen hides the WhatsApp switch while this is False (spec 15 task 7).
    whatsappEnabled = serializers.SerializerMethodField()

    class Meta:
        model = MarketingPreference
        fields = ["email", "sms", "push", "partner", "whatsapp", "suppressed", "whatsappEnabled"]
        read_only_fields = ["whatsappEnabled"]

    @extend_schema_field(serializers.BooleanField())
    def get_whatsappEnabled(self, obj) -> bool:  # noqa: N802 - the JSON name is camelCase
        from django.conf import settings

        return bool(settings.WHATSAPP_ENABLED and settings.LIFECYCLE_WHATSAPP_ENABLED)


class PrivacyRequestSerializer(serializers.ModelSerializer):
    requestType = serializers.CharField(source="request_type")
    dueAt = serializers.DateTimeField(source="due_at")
    identityVerified = serializers.BooleanField(source="identity_verified")
    legalHoldApplied = serializers.BooleanField(source="legal_hold_applied")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = PrivacyRequest
        fields = [
            "uuid",
            "requestType",
            "status",
            "jurisdiction",
            "dueAt",
            "identityVerified",
            "legalHoldApplied",
            "createdAt",
        ]


class DataExportRequestSerializer(serializers.ModelSerializer):
    expiresAt = serializers.DateTimeField(source="expires_at")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = DataExportRequest
        fields = ["uuid", "status", "expiresAt", "createdAt"]


class AccountDeletionRequestSerializer(serializers.ModelSerializer):
    scheduledPurgeAt = serializers.DateTimeField(source="scheduled_purge_at")
    gracePeriodDays = serializers.IntegerField(source="grace_period_days")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = AccountDeletionRequest
        fields = ["uuid", "status", "reason", "gracePeriodDays", "scheduledPurgeAt", "createdAt"]
