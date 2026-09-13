"""Account permissions — thin bridge to the central Policy Decision Engine."""

from __future__ import annotations

from rest_framework.permissions import BasePermission

from apps.core.context import get_tenant_context
from apps.core.policy import is_allowed


class PolicyPermission(BasePermission):
    """Route an action through the central policy engine.

    Set `required_action = "dot.notation"` on the view to enforce a specific permission.
    """

    def has_permission(self, request, view):
        action = getattr(view, "required_action", None)
        if action is None:
            return True  # view relies on IsAuthenticated / other guards
        return is_allowed(request.user, action, tenant=get_tenant_context())
