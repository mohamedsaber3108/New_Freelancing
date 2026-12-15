"""Explicit field lists only: no password, MFA, token or IP fields are ever exposed."""

# shortcut: org members/roles are shown as names only; add a members page if staff need more.

from __future__ import annotations

from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.accounts.models import VerificationCase
from apps.core.models import AuditLog
from apps.engagement.models import ClientRequest, ContractRecord, Dispute
from apps.engine.models import EngineRun
from apps.organizations.models import Organization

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


class StaffUserDetailSerializer(StaffUserSerializer):
    """List fields plus the organisations the user belongs to (name, role key, status only)."""

    organisations = serializers.SerializerMethodField()
    risk_signals = serializers.SerializerMethodField()
    sessions = serializers.SerializerMethodField()

    class Meta(StaffUserSerializer.Meta):
        fields = StaffUserSerializer.Meta.fields + ["organisations", "risk_signals", "sessions"]
        read_only_fields = fields

    def get_risk_signals(self, obj):
        """Open fraud signals about this user, newest 20. Detail text is internal and short."""
        from apps.trust.models import FraudSignal

        rows = FraudSignal.objects.filter(subject_type="user", subject_id=str(obj.uuid))
        return [
            {
                "uuid": str(s.uuid),
                "signal": s.signal,
                "severity": s.severity,
                "detail": s.detail,
                "resolved": s.resolved,
                "created_at": s.created_at,
            }
            for s in rows.order_by("-created_at")[:20]
        ]

    def get_sessions(self, obj):
        """Device and browser only. IP address and location are left out (personal data)."""
        return [
            {
                "uuid": str(s.uuid),
                "device": s.device,
                "browser": s.browser,
                "last_active": s.last_active,
                "revoked": s.revoked_at is not None,
            }
            for s in obj.sessions.order_by("-last_active")[:10]
        ]

    def get_organisations(self, obj):
        rows = obj.memberships.select_related("organization", "role").order_by("created_at")
        return [
            {
                "uuid": str(m.organization.uuid),
                "name": m.organization.name,
                "role": m.role.key,
                "status": m.status,
                "is_owner": m.organization.owner_id == obj.pk,
            }
            for m in rows
        ]


class StaffOrganizationSerializer(serializers.ModelSerializer):
    owner = serializers.SlugRelatedField(slug_field="uuid", read_only=True)
    member_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Organization
        fields = [
            "uuid",
            "name",
            "legal_name",
            "org_type",
            "country",
            "is_active",
            "owner",
            "member_count",
            "created_at",
        ]
        read_only_fields = fields


class StaffVerificationSerializer(serializers.ModelSerializer):
    """Queue row. The submitted note (the evidence) is NOT here: it has its own audited read."""

    user = serializers.SlugRelatedField(slug_field="uuid", read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = VerificationCase
        fields = ["uuid", "user", "user_email", "tier", "status", "created_at", "updated_at"]
        read_only_fields = fields


class StaffVerificationEvidenceSerializer(StaffVerificationSerializer):
    class Meta(StaffVerificationSerializer.Meta):
        fields = StaffVerificationSerializer.Meta.fields + ["note"]
        read_only_fields = fields


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, trim_whitespace=True)


class VerificationDecisionSerializer(ReasonSerializer):
    decision = serializers.ChoiceField(choices=["approve", "reject"])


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
    milestone = serializers.SlugRelatedField(slug_field="uuid", read_only=True)
    sla = serializers.SerializerMethodField()

    class Meta:
        model = Dispute
        fields = [
            "uuid",
            "project",
            "project_label",
            "opened_by",
            "status",
            "amount",
            "milestone",
            "reason_code",
            "stage_due_at",
            "sla",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_sla(self, d) -> dict:
        from apps.trust.disputes import sla

        return sla(d)


class StaffDisputeDetailSerializer(StaffDisputeListSerializer):
    class Meta(StaffDisputeListSerializer.Meta):
        fields = StaffDisputeListSerializer.Meta.fields + [
            "reason",
            "evidence",
            "deliverables",
            "messages",
            "timeline",
            "resolution",
            "evidence_items",
            "proposals",
            "decisions",
        ]
        read_only_fields = fields

    evidence_items = serializers.SerializerMethodField()
    proposals = serializers.SerializerMethodField()
    decisions = serializers.SerializerMethodField()

    def get_evidence_items(self, d) -> list:
        return [
            {
                "uuid": str(e.uuid),
                "side": e.side,
                "kind": e.kind,
                "text": e.text,
                "file_ref": e.file_ref,
                "message_ref": e.message_ref,
                "created_at": e.created_at.isoformat(),
            }
            for e in d.evidence_items.all()
        ]

    def get_proposals(self, d) -> list:
        return [
            {
                "uuid": str(p.uuid),
                "amount_to_client": str(p.amount_to_client),
                "amount_to_provider": str(p.amount_to_provider),
                "status": p.status,
                "note": p.note,
            }
            for p in d.proposals.all()
        ]

    def get_decisions(self, d) -> list:
        return [
            {
                "uuid": str(x.uuid),
                "source": x.source,
                "refund_amount": str(x.refund_amount),
                "status": x.status,
                "rationale": x.rationale,
                "decided_by": str(x.decided_by.uuid) if x.decided_by_id else None,
                "approved_by": str(x.approved_by.uuid) if x.approved_by_id else None,
            }
            for x in d.decisions.all()
        ]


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


class StaffEngineRunSerializer(serializers.ModelSerializer):
    error = serializers.SerializerMethodField()

    class Meta:
        model = EngineRun
        fields = [
            "uuid",
            "engine",
            "status",
            "attempts",
            "idem_key",
            "error",
            "duration_ms",
            "cost_usd",
            "tokens_in",
            "tokens_out",
            "created_at",
            "started_at",
            "finished_at",
        ]
        read_only_fields = fields

    def get_error(self, obj) -> str:
        return obj.error[:500]
