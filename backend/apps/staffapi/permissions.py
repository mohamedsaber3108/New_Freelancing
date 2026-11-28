"""
Access rules for the read-only staff API.

House rule (same as apps.legal.permissions): is_staff / is_superuser is NOT a universal key.
A caller must be `is_staff` AND their platform role must hold the endpoint's named permission
from the catalog (apps.core.permissions_catalog). A superuser with an ordinary role is refused.
When STAFF_MFA_REQUIRED is on, the staff user must also have a confirmed MFA device.

shortcut: the JWT carries no "mfa passed" claim, so the check is "MFA is enrolled" (the login
gate already demands the code before a token is issued). Upgrade when tokens get an amr claim.
"""

from __future__ import annotations

from rest_framework.permissions import BasePermission

from apps.accounts import mfa
from apps.core.permissions_catalog import PLATFORM_ROLE_PERMISSIONS


class IsStaffWithPermission(BasePermission):
    """View sets `required_permission = "dot.notation"`; no value means deny."""

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if not user.is_staff or not user.is_active:
            return False
        needed = getattr(view, "required_permission", None)
        if needed is None:
            return False
        if needed not in PLATFORM_ROLE_PERMISSIONS.get(getattr(user, "role", "guest"), []):
            return False
        if mfa.applies_to(user) and not mfa.has_confirmed_device(user):
            self.message = "Staff MFA enrolment is required."
            return False
        return True
