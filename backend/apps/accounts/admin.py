"""Accounts admin (Unfold)."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from unfold.admin import ModelAdmin as UnfoldModelAdmin

from apps.core import audit

from . import mfa
from .admin_forms import MfaAdminAuthenticationForm
from .models import AccountSettings, LoginEvent, MfaDevice, User, UserSession, VerificationCase
from .tokens import AuthToken

# Staff second factor on the admin entrance (T5b); template adds the `otp` field.
admin.site.login_form = MfaAdminAuthenticationForm
admin.site.login_template = "admin/login_mfa.html"


@admin.register(MfaDevice)
class MfaDeviceAdmin(UnfoldModelAdmin):
    """Reset path: delete a staff member's device so they can enrol again. Secret never shown."""

    list_display = ["user", "confirmed_at", "created_at"]
    fields = ["user", "confirmed_at", "created_at"]
    readonly_fields = ["user", "confirmed_at", "created_at"]

    def has_add_permission(self, request):
        return False


@admin.register(User)
class UserAdmin(DjangoUserAdmin, UnfoldModelAdmin):
    actions = ["issue_mfa_enrol_code"]
    ordering = ["-created_at"]
    list_display = ["email", "name", "role", "status", "email_verified", "is_active", "created_at"]
    list_filter = ["role", "status", "email_verified", "is_active", "is_staff"]
    search_fields = ["email", "first_name", "last_name", "name_ar", "uuid"]
    readonly_fields = ["uuid", "created_at", "updated_at", "last_login", "date_joined"]

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Identity",
            {"fields": ("first_name", "last_name", "name_ar", "avatar", "locale", "timezone")},
        ),
        ("Platform", {"fields": ("role", "status", "email_verified", "onboarding_complete")}),
        (
            "Permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Soft delete", {"fields": ("is_deleted", "deleted_at")}),
        ("Audit", {"fields": ("uuid", "last_login", "date_joined", "created_at", "updated_at")}),
    )

    @admin.action(description="Issue one-time MFA enrolment code (superuser only)")
    def issue_mfa_enrol_code(self, request, queryset):
        if not request.user.is_superuser:
            self.message_user(request, "Only a superuser can issue enrolment codes.", "error")
            return
        for user in queryset.filter(is_active=True):
            if not mfa.is_staff_user(user) or mfa.has_confirmed_device(user):
                self.message_user(
                    request, f"{user.email}: not staff or already enrolled.", "warning"
                )
                continue
            code = mfa.issue_enrolment_code(user)
            audit.record(
                "auth.mfa.enrol_code_issued", resource_type="user", resource_id=str(user.uuid)
            )
            # Shown once to the issuing superuser; hand it to the staff member out of band.
            self.message_user(request, f"{user.email}: {code} (one use, expires soon)", "warning")

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2", "role", "is_staff", "is_superuser"),
            },
        ),
    )


@admin.register(UserSession)
class UserSessionAdmin(UnfoldModelAdmin):
    list_display = ["user", "device", "ip", "last_active", "revoked_at"]
    list_filter = ["revoked_at"]
    search_fields = ["user__email", "ip", "refresh_jti"]
    readonly_fields = ["uuid", "created_at", "updated_at", "last_active"]


@admin.register(LoginEvent)
class LoginEventAdmin(UnfoldModelAdmin):
    list_display = ["email", "result", "ip", "created_at"]
    list_filter = ["result", "created_at"]
    search_fields = ["email", "ip"]
    readonly_fields = ["uuid", "created_at", "updated_at"]


@admin.register(AccountSettings)
class AccountSettingsAdmin(UnfoldModelAdmin):
    list_display = ["user", "visibility", "two_factor_enabled", "deletion_requested_at"]
    list_filter = ["visibility", "two_factor_enabled"]
    search_fields = ["user__email"]


@admin.register(VerificationCase)
class VerificationCaseAdmin(UnfoldModelAdmin):
    list_display = ["user", "tier", "status", "updated_at"]
    list_filter = ["tier", "status"]
    search_fields = ["user__email"]


@admin.register(AuthToken)
class AuthTokenAdmin(UnfoldModelAdmin):
    list_display = ["user", "purpose", "expires_at", "used_at", "created_at"]
    list_filter = ["purpose"]
    search_fields = ["user__email"]
    readonly_fields = ["uuid", "token_hash", "created_at", "updated_at"]
