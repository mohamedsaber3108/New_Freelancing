"""Explicit field lists only: no password, MFA, token or IP fields are ever exposed."""

from __future__ import annotations

from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.core.models import AuditLog
from apps.engagement.models import ClientRequest, ContractRecord, Dispute

User = get_user_model()


class StaffUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "uuid",
            "email",
            "first_name",
            "last_name",
            "role",
            "status",
            "is_active",
            "is_staff",
            "email_verified",
            "is_deleted",
            "date_joined",
            "last_login",
        ]
        read_only_fields = fields


class _OwnerMixin(serializers.ModelSerializer):
    owner_user = serializers.SlugRelatedField(slug_field="uuid", read_only=True)


class StaffBriefListSerializer(_OwnerMixin):
    organization = serializers.SlugRelatedField(slug_field="uuid", read_only=True)

    class Meta:
        model = ClientRequest
        fields = [
            "uuid",
            "reference",
            "title",
            "status",
            "budget",
            "timeline",
            "organization",
            "owner_user",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class StaffBriefDetailSerializer(StaffBriefListSerializer):
    class Meta(StaffBriefListSerializer.Meta):
        fields = StaffBriefListSerializer.Meta.fields + ["problem", "approval"]
        read_only_fields = fields


class StaffContractListSerializer(_OwnerMixin):
    organization = serializers.SlugRelatedField(slug_field="uuid", read_only=True)

    class Meta:
        model = ContractRecord
        fields = [
            "uuid",
            "reference",
            "title",
            "status",
            "contract_type",
            "counterparty",
            "value_amount",
            "currency",
            "starts_at",
            "ends_at",
            "version",
            "is_signed",
            "organization",
            "owner_user",
            "created_at",
        ]
        read_only_fields = fields


class StaffContractDetailSerializer(StaffContractListSerializer):
    class Meta(StaffContractListSerializer.Meta):
        fields = StaffContractListSerializer.Meta.fields + ["scope", "milestones", "terms"]
        read_only_fields = fields


class StaffDisputeListSerializer(serializers.ModelSerializer):
    project = serializers.SlugRelatedField(slug_field="uuid", read_only=True)
    opened_by = serializers.SlugRelatedField(slug_field="uuid", read_only=True)

    class Meta:
        model = Dispute
        fields = [
            "uuid",
            "project",
            "project_label",
            "opened_by",
            "status",
            "amount",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class StaffDisputeDetailSerializer(StaffDisputeListSerializer):
    class Meta(StaffDisputeListSerializer.Meta):
        fields = StaffDisputeListSerializer.Meta.fields + [
            "reason",
            "evidence",
            "deliverables",
            "messages",
            "timeline",
            "resolution",
        ]
        read_only_fields = fields


class StaffAuditSerializer(serializers.ModelSerializer):
    # shortcut: before/after/ip are left out (they can hold personal data); add behind a
    # separate permission when the audit page needs diffs.
    class Meta:
        model = AuditLog
        fields = [
            "uuid",
            "actor_id",
            "actor_type",
            "action",
            "resource_type",
            "resource_id",
            "organization_id",
            "reason",
            "request_id",
            "created_at",
        ]
        read_only_fields = fields
