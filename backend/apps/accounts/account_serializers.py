"""Serializers for security center, account settings, onboarding, verification —
output shapes match the frontend types in src/types/auth.ts."""

from __future__ import annotations

from rest_framework import serializers

from .models import LoginEvent, UserSession, VerificationCase

# Static verification tier catalog (labels/bodies) merged with per-user case status.
VERIFICATION_CATALOG = [
    ("basic", "Basic verification", "Email and phone confirmation."),
    ("identity", "Identity verification", "Government-issued ID check."),
    ("professional", "Professional verification", "Work history and credentials."),
    ("skill", "Skill verification", "Assessments and evidence review."),
    ("advanced", "Advanced / Trusted tier", "Outcome-verified track record."),
]


class ActiveSessionSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    lastActive = serializers.DateTimeField(source="last_active", read_only=True)
    current = serializers.SerializerMethodField()

    class Meta:
        model = UserSession
        fields = ["id", "device", "browser", "location", "ip", "lastActive", "current"]

    def get_current(self, obj) -> bool:
        return obj.uuid == self.context.get("current_session_uuid")


class LoginEventSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    at = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = LoginEvent
        fields = ["id", "at", "location", "device", "result"]


class VerificationItemSerializer(serializers.Serializer):
    id = serializers.CharField()
    label = serializers.CharField()
    body = serializers.CharField()
    status = serializers.CharField()
    note = serializers.CharField(allow_null=True)
    updatedAt = serializers.CharField()

    @staticmethod
    def from_cases(user) -> list[dict]:
        cases = {c.tier: c for c in VerificationCase.objects.filter(user=user)}
        out = []
        for tier, label, body in VERIFICATION_CATALOG:
            case = cases.get(tier)
            out.append(
                {
                    "id": tier,
                    "label": label,
                    "body": body,
                    "status": case.status if case else "not_started",
                    "note": (case.note or None) if case else None,
                    "updatedAt": case.updated_at.isoformat() if case else "",
                }
            )
        return out
