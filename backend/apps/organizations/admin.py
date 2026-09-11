"""Organizations admin (Unfold)."""
from django.contrib import admin
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from unfold.admin import TabularInline as UnfoldTabularInline

from .models import (
    DelegatedAccess,
    Invitation,
    Membership,
    OrgRole,
    Organization,
    Workspace,
)


class WorkspaceInline(UnfoldTabularInline):
    model = Workspace
    extra = 0


class MembershipInline(UnfoldTabularInline):
    model = Membership
    extra = 0
    autocomplete_fields = ["user", "role", "workspace"]


@admin.register(Organization)
class OrganizationAdmin(UnfoldModelAdmin):
    list_display = ["name", "org_type", "country", "owner", "is_active", "created_at"]
    list_filter = ["org_type", "is_active"]
    search_fields = ["name", "legal_name", "uuid"]
    ordering = ["-created_at"]
    readonly_fields = ["uuid", "created_at", "updated_at"]
    inlines = [WorkspaceInline, MembershipInline]


@admin.register(Workspace)
class WorkspaceAdmin(UnfoldModelAdmin):
    list_display = ["name", "organization", "slug", "is_active", "created_at"]
    list_filter = ["is_active"]
    search_fields = ["name", "slug", "uuid"]
    ordering = ["-created_at"]
    readonly_fields = ["uuid", "created_at", "updated_at"]


@admin.register(OrgRole)
class OrgRoleAdmin(UnfoldModelAdmin):
    list_display = ["label", "key", "organization", "is_system"]
    list_filter = ["is_system"]
    search_fields = ["label", "key"]


@admin.register(Membership)
class MembershipAdmin(UnfoldModelAdmin):
    list_display = ["user", "organization", "workspace", "role", "status", "is_primary"]
    list_filter = ["status", "is_primary"]
    search_fields = ["user__email", "organization__name"]
    autocomplete_fields = ["user", "organization", "workspace", "role", "invited_by"]


@admin.register(Invitation)
class InvitationAdmin(UnfoldModelAdmin):
    list_display = ["email", "organization", "role", "status", "expires_at", "created_at"]
    list_filter = ["status"]
    search_fields = ["email", "organization__name"]
    readonly_fields = ["uuid", "token_hash", "created_at", "updated_at", "accepted_at"]


@admin.register(DelegatedAccess)
class DelegatedAccessAdmin(UnfoldModelAdmin):
    list_display = ["principal_user", "delegate_user", "organization", "expires_at", "revoked_at"]
    search_fields = ["principal_user__email", "delegate_user__email"]
    readonly_fields = ["uuid", "created_at", "updated_at"]
