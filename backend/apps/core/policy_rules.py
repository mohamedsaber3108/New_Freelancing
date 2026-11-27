"""
Concrete policy rules registered with the Policy Decision Engine (apps.core.policy).

Rule evaluation order (first decisive rule wins; None = fall through):
1. Anonymous → DENY (any action).
2. Step-up actions → REQUIRE_STEP_UP unless a recent step-up is present in context
   (before the admin allow, so admins and superusers also need it).
3. Platform admin / superuser → ALLOW.
4. Agent actors → high-impact actions REQUIRE_APPROVAL.
5. RBAC: action must be in the actor's effective permission set (platform role +
   org-membership role) → ALLOW, else DENY.

This module is imported by apps.core.apps.CoreConfig.ready() so rules register at startup.
"""

from __future__ import annotations

from .permissions_catalog import (
    AGENT_APPROVAL_REQUIRED,
    ORG_SYSTEM_ROLES,
    PLATFORM_ROLE_PERMISSIONS,
    STEP_UP_ACTIONS,
)
from .policy import Decision, PolicyRequest, register_rule


def _effective_permissions(actor) -> set[str]:
    """Platform-role permissions ∪ permissions from active org memberships."""
    perms: set[str] = set(PLATFORM_ROLE_PERMISSIONS.get(getattr(actor, "role", "guest"), []))
    memberships = getattr(actor, "memberships", None)
    if memberships is not None:
        try:
            for m in memberships.filter(status="active").select_related("role"):
                role_key = m.role.key
                # Prefer the role's own stored permissions; fall back to system defaults.
                perms.update(m.role.permissions or ORG_SYSTEM_ROLES.get(role_key, ("", []))[1])
        except Exception:  # noqa: BLE001 - never let authz crash on a query edge case
            pass
    return perms


@register_rule
def rule_anonymous_denied(req: PolicyRequest):
    actor = req.actor
    if actor is None or not getattr(actor, "is_authenticated", False):
        return Decision.DENY
    return None


@register_rule
def rule_step_up_actions(req: PolicyRequest):
    """Runs BEFORE the platform-admin allow: step-up applies "regardless of role" (T5)."""
    if req.action in STEP_UP_ACTIONS:
        ctx = req.context or {}
        if not ctx.get("step_up_verified"):
            return Decision.REQUIRE_STEP_UP
    return None


@register_rule
def rule_platform_admin_allow(req: PolicyRequest):
    actor = req.actor
    if getattr(actor, "is_superuser", False) or getattr(actor, "role", None) == "platform_admin":
        return Decision.ALLOW
    return None


@register_rule
def rule_agent_high_impact_requires_approval(req: PolicyRequest):
    tenant = req.tenant
    actor_type = getattr(tenant, "actor_type", "user") if tenant else "user"
    if actor_type == "agent" and req.action in AGENT_APPROVAL_REQUIRED:
        return Decision.REQUIRE_APPROVAL
    return None


@register_rule
def rule_rbac(req: PolicyRequest):
    if req.action in _effective_permissions(req.actor):
        return Decision.ALLOW
    return Decision.DENY
