"""Organization/workspace/membership read serializers (M0 foundation)."""

from rest_framework import serializers

from .models import Membership, Organization, Workspace


class OrganizationSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    type = serializers.CharField(source="org_type", read_only=True)

    class Meta:
        model = Organization
        fields = ["id", "name", "legal_name", "type", "country", "is_active"]
        read_only_fields = fields


class WorkspaceSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    organizationId = serializers.UUIDField(source="organization.uuid", read_only=True)

    class Meta:
        model = Workspace
        fields = ["id", "name", "slug", "organizationId", "is_active"]
        read_only_fields = fields


class MembershipSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    organization = OrganizationSerializer(read_only=True)
    workspace = WorkspaceSerializer(read_only=True)
    role = serializers.CharField(source="role.key", read_only=True)
    userEmail = serializers.EmailField(source="user.email", read_only=True)
    userName = serializers.CharField(source="user.name", read_only=True)

    class Meta:
        model = Membership
        fields = [
            "id",
            "organization",
            "workspace",
            "role",
            "status",
            "is_primary",
            "userEmail",
            "userName",
        ]
        read_only_fields = fields


class CreateOrganizationSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    type = serializers.ChoiceField(
        choices=["personal", "agency", "company", "enterprise", "vendor"], default="company"
    )
    country = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")


class InviteMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.CharField(default="member")
    workspaceId = serializers.UUIDField(required=False, allow_null=True)


class AcceptInvitationSerializer(serializers.Serializer):
    token = serializers.CharField()


class CreateWorkspaceSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    slug = serializers.SlugField(max_length=255, required=False)
