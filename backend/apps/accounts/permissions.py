"""Account permissions — thin bridge to the central Policy Decision Engine."""

from __future__ import annotations

from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

from apps.core.context import get_tenant_context
from apps.core.policy import Decision, PolicyRequest, authorize, is_allowed

from . import step_up


class PolicyPermission(BasePermission):
    """Route an action through the central policy engine.

    Set `required_action = "dot.notation"` on the view to enforce a specific permission.
    """

    def has_permission(self, request, view):
        action = getattr(view, "required_action", None)
        if action is None:
            return True  # view relies on IsAuthenticated / other guards
        return is_allowed(request.user, action, tenant=get_tenant_context())


class StepUpRequired(PermissionDenied):
    default_code = "STEP_UP_REQUIRED"  # upper case: the error envelope passes it through as `code`
    default_detail = "Please confirm your password again to continue."


class StepUpPermission(BasePermission):
    """Run the view's `step_up_action` through the policy engine with the step-up proof.

    REQUIRE_STEP_UP -> 403 `step_up_required` (client shows the re-auth prompt, then retries);
    any other non-ALLOW decision -> plain 403.
    """

    def has_permission(self, request, view):
        action = getattr(view, "step_up_action", None)
        if action is None:
            return True
        verified = step_up.is_verified(request.user, request.META.get(step_up.HEADER))
        decision = authorize(
            PolicyRequest(
                request.user,
                action,
                tenant=get_tenant_context(),
                context={"step_up_verified": verified},
            )
        )
        if decision is Decision.REQUIRE_STEP_UP:
            raise StepUpRequired()
        return decision is Decision.ALLOW
