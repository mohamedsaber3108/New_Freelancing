"""
Authorization & Policy Decision Engine (foundation).

Central entry point for authorization: every write in USAM routes through `authorize()`,
which returns ALLOW / DENY / REQUIRE_APPROVAL / REQUIRE_STEP_UP (08_SECURITY_IAM_PLAN).

M0 provides the engine contract + RBAC/ABAC hook points + a default policy. Concrete
role/permission tables and resource-ownership rules are populated as domains land
(M1+), by registering policies. The engine — not scattered `if role == ...` — is the
single decision authority.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable

from .context import TenantContext


class Decision(str, Enum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"
    REQUIRE_STEP_UP = "REQUIRE_STEP_UP"


@dataclass(frozen=True)
class PolicyRequest:
    actor: object  # the User (or agent identity) performing the action
    action: str  # dot-notation permission, e.g. "payment.release"
    resource: object | None = None
    tenant: TenantContext | None = None
    context: dict | None = None


# Registry of policy rules. A rule takes a PolicyRequest and returns a Decision or None
# (None = "no opinion", fall through to the next rule / default).
PolicyRule = Callable[[PolicyRequest], "Decision | None"]
_RULES: list[PolicyRule] = []


def register_rule(rule: PolicyRule) -> PolicyRule:
    _RULES.append(rule)
    return rule


def authorize(request: PolicyRequest) -> Decision:
    """Evaluate all registered rules; first decisive rule wins; default DENY for writes."""
    for rule in _RULES:
        decision = rule(request)
        if decision is not None:
            return decision
    return _default_decision(request)


def _default_decision(request: PolicyRequest) -> Decision:
    actor = request.actor
    # Unauthenticated actors are denied by default.
    if actor is None or not getattr(actor, "is_authenticated", False):
        return Decision.DENY
    # Superuser/platform admin bypass (still audited elsewhere).
    if getattr(actor, "is_superuser", False):
        return Decision.ALLOW
    role = getattr(actor, "role", None)
    if role == "platform_admin":
        return Decision.ALLOW
    # Safe default: deny unknown writes until a domain registers an explicit rule.
    return Decision.DENY


def is_allowed(
    actor,
    action: str,
    resource=None,
    tenant: TenantContext | None = None,
    context: dict | None = None,
) -> bool:
    return authorize(PolicyRequest(actor, action, resource, tenant, context)) is Decision.ALLOW
