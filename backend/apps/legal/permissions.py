"""
Authorization for the legal/privacy domain.

Follows the house rule: `is_admin`/`is_staff` is NOT a universal key to sensitive data. Each
privileged capability maps to an explicit permission string from the platform catalog
(apps.core.permissions_catalog). Ordinary users act only on their OWN records (enforced by
scoping querysets to request.user in the views, not by a blanket permission).

Capability → catalog permission used here:
  - legal policy admin        → "config.manage"
  - privacy / jurisdiction    → "compliance.manage"
  - privacy request operator  → "compliance.manage"
  - processor / transfer admin→ "compliance.manage"
  - breach admin              → "compliance.manage" (+ audit.read to view evidence)
  - finance policy admin      → "finance.manage"

These reuse existing catalog permissions rather than inventing a parallel scheme. If finer
separation is required later, add dedicated permission strings to the catalog — the gate below
reads a list, so widening/narrowing is a one-line change.
"""

from __future__ import annotations

from rest_framework.permissions import BasePermission

from apps.core.permissions_catalog import PLATFORM_ROLE_PERMISSIONS


def _user_permissions(user) -> set[str]:
    if not user or not getattr(user, "is_authenticated", False):
        return set()
    role = getattr(user, "role", None) or "guest"
    return set(PLATFORM_ROLE_PERMISSIONS.get(role, []))


class HasPlatformPermission(BasePermission):
    """Grants access when the user's platform role holds ANY of `required_permissions`.

    There is no wildcard: "admin.access" does not stand in for a required permission.
    An active staff account is also required by default (every subclass is a staff action).
    """

    required_permissions: tuple[str, ...] = ()
    require_staff: bool = True
    message = "You do not have permission to perform this action."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if self.require_staff and not (
            getattr(user, "is_active", False) and getattr(user, "is_staff", False)
        ):
            return False
        perms = _user_permissions(user)
        return any(p in perms for p in self.required_permissions)


class IsLegalPolicyAdmin(HasPlatformPermission):
    required_permissions = ("config.manage",)
    require_staff = True


class IsPrivacyAdmin(HasPlatformPermission):
    required_permissions = ("compliance.manage",)
    require_staff = True


class IsFinancePolicyAdmin(HasPlatformPermission):
    required_permissions = ("finance.manage",)
    require_staff = True
