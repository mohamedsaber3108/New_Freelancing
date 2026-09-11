"""
Organization / Workspace / Membership / Role / Permission — the tenancy + RBAC
foundation (08_SECURITY_IAM_PLAN). A User can belong to many organizations/workspaces
without duplicate accounts. Tenant-scoped data elsewhere references organization/workspace.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class OrganizationType(models.TextChoices):
    PERSONAL = "personal", "Personal"
    AGENCY = "agency", "Agency"
    COMPANY = "company", "Company"
    ENTERPRISE = "enterprise", "Enterprise"
    VENDOR = "vendor", "Vendor"


class Organization(BaseModel):
    name = models.CharField(max_length=255)
    legal_name = models.CharField(max_length=255, blank=True, default="")
    org_type = models.CharField(max_length=16, choices=OrganizationType.choices,
                                default=OrganizationType.COMPANY, db_index=True)
    country = models.CharField(max_length=64, blank=True, default="")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                              related_name="owned_organizations")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "org_organization"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name


class Workspace(BaseModel):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE,
                                     related_name="workspaces")
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "org_workspace"
        constraints = [
            models.UniqueConstraint(fields=["organization", "slug"], name="uq_workspace_org_slug"),
        ]

    def __str__(self) -> str:
        return f"{self.organization.name} / {self.name}"


class OrgRole(BaseModel):
    """Custom roles scoped to an organization (system roles seeded per org)."""

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="roles")
    key = models.CharField(max_length=64)  # e.g. owner/admin/hiring_manager/pm/finance/member/viewer
    label = models.CharField(max_length=128)
    permissions = models.JSONField(default=list)  # list of dot-notation permission strings
    is_system = models.BooleanField(default=False)

    class Meta:
        db_table = "org_role"
        constraints = [
            models.UniqueConstraint(fields=["organization", "key"], name="uq_role_org_key"),
        ]

    def __str__(self) -> str:
        return f"{self.label} @ {self.organization.name}"


class MembershipStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    INVITED = "invited", "Invited"
    SUSPENDED = "suspended", "Suspended"
    REMOVED = "removed", "Removed"


class Membership(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="memberships")
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE,
                                     related_name="memberships")
    workspace = models.ForeignKey(Workspace, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name="memberships")
    role = models.ForeignKey(OrgRole, on_delete=models.PROTECT, related_name="memberships")
    status = models.CharField(max_length=16, choices=MembershipStatus.choices,
                              default=MembershipStatus.ACTIVE, db_index=True)
    is_primary = models.BooleanField(default=False)
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name="sent_invitations")

    class Meta:
        db_table = "org_membership"
        constraints = [
            models.UniqueConstraint(fields=["user", "organization", "workspace"],
                                    name="uq_membership_user_org_workspace"),
        ]
        indexes = [models.Index(fields=["user", "status"])]

    def __str__(self) -> str:
        return f"{self.user.email} in {self.organization.name} ({self.role.key})"


class InvitationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    ACCEPTED = "accepted", "Accepted"
    REVOKED = "revoked", "Revoked"
    EXPIRED = "expired", "Expired"


class Invitation(BaseModel):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE,
                                     related_name="invitations")
    workspace = models.ForeignKey(Workspace, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name="invitations")
    email = models.EmailField()
    role = models.ForeignKey(OrgRole, on_delete=models.PROTECT, related_name="invitations")
    status = models.CharField(max_length=16, choices=InvitationStatus.choices,
                              default=InvitationStatus.PENDING, db_index=True)
    token_hash = models.CharField(max_length=64, db_index=True)
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name="org_invitations")
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "org_invitation"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"invite {self.email} → {self.organization.name}"


class DelegatedAccess(BaseModel):
    """Acting-on-behalf-of grant (scoped, expiring, audited) — foundation."""

    principal_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                       related_name="delegations_granted")
    delegate_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                      related_name="delegations_received")
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE,
                                     related_name="delegations")
    scopes = models.JSONField(default=list)  # subset of permissions
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "org_delegated_access"
