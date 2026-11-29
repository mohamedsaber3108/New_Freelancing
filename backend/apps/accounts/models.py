"""
Identity domain — custom User (AUTH_USER_MODEL).

A User is one authenticated human, independent of business roles/organizations
(08_SECURITY_IAM_PLAN). Organization/Workspace/Membership live in apps.organizations.
The `role` here is the user's *primary* platform role, matching the frontend `Role`
union; fine-grained authorization is decided by the Policy Engine + memberships, not by
this single field.

Public identifier = UUID. Soft delete supported (never hard-delete users by default).
Email is the login identifier.
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models

from apps.core.models import BaseModel, TimeStampedModel


class Role(models.TextChoices):
    GUEST = "guest", "Guest"
    INDIVIDUAL_CLIENT = "individual_client", "Individual client"
    FREELANCER = "freelancer", "Freelancer"
    BUSINESS_OWNER = "business_owner", "Business owner"
    BUSINESS_MEMBER = "business_member", "Business member"
    ENTERPRISE_ADMIN = "enterprise_admin", "Enterprise admin"
    PLATFORM_ADMIN = "platform_admin", "Platform admin"


class AccountStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    PENDING = "pending", "Pending"
    SUSPENDED = "suspended", "Suspended"
    DEACTIVATED = "deactivated", "Deactivated"
    DELETED = "deleted", "Deleted"


class UserManager(BaseUserManager):
    """Email-based manager (no username)."""

    use_in_migrations = True

    def _create_user(self, email: str, password: str | None, **extra):
        if not email:
            raise ValueError("Users must have an email address")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("role", Role.PLATFORM_ADMIN)
        extra.setdefault("status", AccountStatus.ACTIVE)
        if extra.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra)


class User(AbstractUser, TimeStampedModel):
    # Drop username; email is the identifier.
    username = None
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)

    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    email = models.EmailField(unique=True, db_index=True)

    # Bilingual display name (frontend User has name + nameAr).
    name_ar = models.CharField(max_length=255, blank=True, default="")

    avatar = models.ImageField(upload_to="avatars/", null=True, blank=True)

    role = models.CharField(max_length=32, choices=Role.choices, default=Role.GUEST, db_index=True)
    status = models.CharField(
        max_length=16, choices=AccountStatus.choices, default=AccountStatus.PENDING, db_index=True
    )

    locale = models.CharField(max_length=8, default="en")  # "en" | "ar"
    timezone = models.CharField(max_length=64, default="UTC")

    email_verified = models.BooleanField(default=False)
    onboarding_complete = models.BooleanField(default=False)

    # Soft delete
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    objects = UserManager()

    class Meta:
        db_table = "accounts_user"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.email

    # ── Frontend contract helpers ──────────────────────────────────────────
    @property
    def name(self) -> str:
        full = f"{self.first_name} {self.last_name}".strip()
        return full or self.email.split("@")[0]

    @property
    def organization_id(self):
        """Primary organization UUID (from the primary active membership), or None."""
        membership = (
            self.memberships.filter(status="active").select_related("organization").first()
            if hasattr(self, "memberships")
            else None
        )
        return str(membership.organization.uuid) if membership else None

    @property
    def permissions_list(self) -> list[str]:
        """Coarse permission set for the frontend `Permission` union.

        The frontend `User.permissions` (auth-store `hasPermission`) uses a small coarse
        vocabulary. The authoritative, fine-grained, resource-scoped decision is made by
        apps.core.policy against the full permission catalog. This maps the user's full
        effective permissions down to the frontend's coarse union.
        """
        from apps.core.permissions_catalog import PLATFORM_ROLE_PERMISSIONS

        full = set(PLATFORM_ROLE_PERMISSIONS.get(self.role, []))
        coarse: list[str] = []
        if {"project.read", "project.create", "engagement.read"} & full:
            coarse.append("project.view")
        if {"project.update", "project.create", "task.manage", "milestone.submit"} & full:
            coarse.append("project.manage")
        if "contract.sign" in full:
            coarse.append("contract.sign")
        if "finance.read" in full:
            coarse.append("finance.view")
        if {"payment.create", "payment.release", "finance.manage"} & full:
            coarse.append("finance.pay")
        if {"organization.members.manage", "provider.members.manage"} & full:
            coarse.append("team.manage")
        if {"organization.update", "organization.create"} & full:
            coarse.append("org.manage")
        if "talent.hire" in full:
            coarse.append("talent.hire")
        if "admin.access" in full and self.is_staff and self.is_active:
            coarse.append("admin.access")
        # Staff console sections (FRL-ADM-02): shown only to is_staff users. This only decides
        # which menu entries the SPA draws; the staff API re-checks every request.
        if self.is_staff and self.is_active:
            for name in (
                "support.manage",
                "moderation.manage",
                "compliance.manage",
                "dispute.manage",
                "audit.read",
                "verification.review",
                "verification.decide",
                "user.suspend",
            ):
                if name in full:
                    coarse.append(name)
        return coarse

    def soft_delete(self):
        from django.utils import timezone

        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.status = AccountStatus.DELETED
        self.is_active = False
        self.save(update_fields=["is_deleted", "deleted_at", "status", "is_active", "updated_at"])


class ProfileVisibility(models.TextChoices):
    PUBLIC = "public", "Public"
    MARKETPLACE = "marketplace", "Marketplace"
    PRIVATE = "private", "Private"
    MATCHING_ONLY = "matching_only", "Matching only"


class UserSession(BaseModel):
    """Tracked device/session for the security center (list/revoke)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sessions"
    )
    device = models.CharField(max_length=255, blank=True, default="")
    browser = models.CharField(max_length=255, blank=True, default="")
    ip = models.GenericIPAddressField(null=True, blank=True)
    location = models.CharField(max_length=255, blank=True, default="")
    # Link to the SimpleJWT refresh token family (jti) so revoke can blacklist it.
    refresh_jti = models.CharField(max_length=255, blank=True, default="", db_index=True)
    last_active = models.DateTimeField(auto_now=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_user_session"
        ordering = ["-last_active"]

    @property
    def is_active_session(self) -> bool:
        return self.revoked_at is None


class LoginEvent(BaseModel):
    """Login history row for the security center."""

    RESULTS = [("success", "Success"), ("failed", "Failed"), ("blocked", "Blocked")]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="login_events",
        null=True,
        blank=True,
    )
    email = models.EmailField(blank=True, default="")
    result = models.CharField(max_length=16, choices=RESULTS, default="success")
    device = models.CharField(max_length=255, blank=True, default="")
    ip = models.GenericIPAddressField(null=True, blank=True)
    location = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "accounts_login_event"
        ordering = ["-created_at"]


class AccountSettings(BaseModel):
    """Per-user account settings: visibility, deletion request state."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="account_settings"
    )
    visibility = models.CharField(
        max_length=16, choices=ProfileVisibility.choices, default=ProfileVisibility.MARKETPLACE
    )
    two_factor_enabled = models.BooleanField(default=False)
    password_updated_at = models.DateTimeField(null=True, blank=True)
    deletion_requested_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_settings"


class VerificationTier(models.TextChoices):
    BASIC = "basic", "Basic"
    IDENTITY = "identity", "Identity"
    PROFESSIONAL = "professional", "Professional"
    SKILL = "skill", "Skill"
    ADVANCED = "advanced", "Advanced"


class VerificationStatus(models.TextChoices):
    NOT_STARTED = "not_started", "Not started"
    PENDING = "pending", "Pending"
    VERIFIED = "verified", "Verified"
    REJECTED = "rejected", "Rejected"
    NEEDS_ACTION = "needs_action", "Needs action"


class VerificationCase(BaseModel):
    """A user's verification progress per tier (frontend VerificationItem)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="verification_cases"
    )
    tier = models.CharField(max_length=16, choices=VerificationTier.choices)
    status = models.CharField(
        max_length=16, choices=VerificationStatus.choices, default=VerificationStatus.NOT_STARTED
    )
    note = models.CharField(max_length=512, blank=True, default="")

    class Meta:
        db_table = "accounts_verification_case"
        constraints = [
            models.UniqueConstraint(fields=["user", "tier"], name="uq_verification_user_tier"),
        ]


class MfaDevice(BaseModel):
    """TOTP device for staff (T5b). The secret is Fernet-encrypted (see `mfa.py`)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mfa_device"
    )
    secret_enc = models.TextField()
    confirmed_at = models.DateTimeField(null=True, blank=True)
    # Last accepted 30 s time step; a code is refused unless its step is greater (no replay).
    last_used_step = models.BigIntegerField(default=0)

    class Meta:
        db_table = "accounts_mfa_device"


class MfaEnrolmentCode(BaseModel):
    """One-time code a superuser issues out of band; first MFA enrolment needs it (hashed)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mfa_enrolment_codes"
    )
    code_hash = models.CharField(max_length=64, db_index=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_mfa_enrolment_code"


class MfaRecoveryCode(BaseModel):
    """One-time recovery code, stored as a keyed hash only."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mfa_recovery_codes"
    )
    code_hash = models.CharField(max_length=64, db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_mfa_recovery_code"
