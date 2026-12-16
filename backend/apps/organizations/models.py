"""
Organization / Workspace / Membership / Role / Permission — the tenancy + RBAC
foundation (08_SECURITY_IAM_PLAN). A User can belong to many organizations/workspaces
without duplicate accounts. Tenant-scoped data elsewhere references organization/workspace.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone
from django_fsm import FSMField, FSMModelMixin, transition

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
    org_type = models.CharField(
        max_length=16,
        choices=OrganizationType.choices,
        default=OrganizationType.COMPANY,
        db_index=True,
    )
    country = models.CharField(max_length=64, blank=True, default="")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_organizations"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "org_organization"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name


class Workspace(BaseModel):
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="workspaces"
    )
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
    key = models.CharField(
        max_length=64
    )  # e.g. owner/admin/hiring_manager/pm/finance/member/viewer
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
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships"
    )
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="memberships"
    )
    workspace = models.ForeignKey(
        Workspace, on_delete=models.SET_NULL, null=True, blank=True, related_name="memberships"
    )
    role = models.ForeignKey(OrgRole, on_delete=models.PROTECT, related_name="memberships")
    status = models.CharField(
        max_length=16,
        choices=MembershipStatus.choices,
        default=MembershipStatus.ACTIVE,
        db_index=True,
    )
    is_primary = models.BooleanField(default=False)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_invitations",
    )

    class Meta:
        db_table = "org_membership"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "organization", "workspace"],
                name="uq_membership_user_org_workspace",
            ),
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
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="invitations"
    )
    workspace = models.ForeignKey(
        Workspace, on_delete=models.SET_NULL, null=True, blank=True, related_name="invitations"
    )
    email = models.EmailField()
    role = models.ForeignKey(OrgRole, on_delete=models.PROTECT, related_name="invitations")
    status = models.CharField(
        max_length=16,
        choices=InvitationStatus.choices,
        default=InvitationStatus.PENDING,
        db_index=True,
    )
    token_hash = models.CharField(max_length=64, db_index=True)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="org_invitations",
    )
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "org_invitation"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"invite {self.email} → {self.organization.name}"


class DelegatedAccess(BaseModel):
    """Acting-on-behalf-of grant (scoped, expiring, audited) — foundation."""

    principal_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="delegations_granted"
    )
    delegate_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="delegations_received"
    )
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="delegations"
    )
    scopes = models.JSONField(default=list)  # subset of permissions
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "org_delegated_access"


# ── Business OS (Spec 11 req 4) ──────────────────────────────────────────────
class ApprovalPolicy(BaseModel):
    """Funding above `threshold` in this organization needs approval by one of `approver_roles`."""

    ACTION_FUNDING = "funding"

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="approval_policies"
    )
    action = models.CharField(max_length=32, default=ACTION_FUNDING)
    threshold = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="EGP")
    approver_roles = models.JSONField(default=list)  # OrgRole.key values, e.g. ["finance", "owner"]
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "org_approval_policy"
        ordering = ["threshold"]


class ApprovalStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    CANCELLED = "cancelled", "Cancelled"


class ApprovalRequest(FSMModelMixin, BaseModel):
    """One request to spend. `reference` ties it to the thing being funded (a milestone uuid)."""

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="approval_requests"
    )
    policy = models.ForeignKey(
        ApprovalPolicy, on_delete=models.SET_NULL, null=True, related_name="requests"
    )
    action = models.CharField(max_length=32, default=ApprovalPolicy.ACTION_FUNDING)
    reference = models.CharField(max_length=64, db_index=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.CharField(max_length=500, blank=True, default="")
    consumed_at = models.DateTimeField(null=True, blank=True)  # the approval was used to fund
    status = FSMField(
        max_length=12,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        protected=True,
        db_index=True,
    )

    class Meta:
        db_table = "org_approval_request"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "action", "reference"],
                condition=models.Q(status="pending"),
                name="uq_one_pending_approval_per_reference",
            )
        ]

    @transition(field=status, source=ApprovalStatus.PENDING, target=ApprovalStatus.APPROVED)
    def approve(self, by, note=""):
        self.decided_by, self.decided_at, self.decision_note = by, timezone.now(), note[:500]

    @transition(field=status, source=ApprovalStatus.PENDING, target=ApprovalStatus.REJECTED)
    def reject(self, by, note=""):
        self.decided_by, self.decided_at, self.decision_note = by, timezone.now(), note[:500]

    @transition(field=status, source=ApprovalStatus.PENDING, target=ApprovalStatus.CANCELLED)
    def cancel(self):
        self.decided_at = timezone.now()


class BudgetScope(models.TextChoices):
    ORGANIZATION = "organization", "Whole organization"
    PROJECT = "project", "One project"


class BudgetPeriod(models.TextChoices):
    MONTHLY = "monthly", "Monthly"
    QUARTERLY = "quarterly", "Quarterly"
    TOTAL = "total", "Whole lifetime"


class Budget(BaseModel):
    """A spending cap. Spent = funded milestones (the ones the ledger posted escrow for)."""

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="budgets")
    scope = models.CharField(max_length=16, choices=BudgetScope.choices)
    project = models.ForeignKey(
        "engagement.Project", on_delete=models.CASCADE, null=True, blank=True, related_name="+"
    )
    name = models.CharField(max_length=160)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="EGP")
    period = models.CharField(max_length=12, choices=BudgetPeriod.choices, default="monthly")
    alert_pct = models.PositiveIntegerField(default=80)
    hard_stop = models.BooleanField(default=True)
    hard_stop_pct = models.PositiveIntegerField(default=100)
    last_alert_period = models.CharField(max_length=16, blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "org_budget"
        ordering = ["name"]


class PrivatePoolEntry(BaseModel):
    """A provider an organization prefers. Search lists these first."""

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="private_pool"
    )
    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, related_name="in_private_pools"
    )
    tags = models.JSONField(default=list, blank=True)
    note = models.CharField(max_length=500, blank=True, default="")
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )

    class Meta:
        db_table = "org_private_pool_entry"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "provider"], name="uq_pool_org_provider"
            )
        ]
