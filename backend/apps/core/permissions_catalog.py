"""
Canonical permission catalog + system role → permission mappings for USAM.

Permissions are dot-notation strings (08_SECURITY_IAM_PLAN). The Policy Decision Engine
(apps.core.policy) is the authority; this catalog is the source of truth for what
permissions exist and which system roles hold them, used for seeding and RBAC checks.

This is the FULL production catalog across the 14 domains — not a subset. Domains whose
engines land in later milestones still have their permissions declared here so roles are
stable and forward-compatible (no migration churn when a domain is implemented).
"""
from __future__ import annotations

# ── Permission catalog (grouped by domain) ──────────────────────────────────
PERMISSIONS: dict[str, list[str]] = {
    "identity": [
        "user.read", "user.update", "user.delete",
        "security.read", "security.manage",
        "apikey.create", "apikey.revoke",
    ],
    "organization": [
        "organization.read", "organization.create", "organization.update", "organization.delete",
        "organization.members.read", "organization.members.manage",
        "organization.roles.manage", "organization.billing.manage",
        "organization.ownership.transfer",
        "workspace.read", "workspace.create", "workspace.update", "workspace.switch",
        "invitation.create", "invitation.revoke",
        "delegation.grant", "delegation.revoke",
    ],
    "provider": [
        "provider.profile.read", "provider.profile.update",
        "provider.services.manage", "provider.members.manage",
        "provider.availability.manage", "provider.finance.read",
    ],
    "talent": [
        "talent.search", "talent.invite", "talent.hire",
        "skill.manage", "verification.submit", "verification.review",
    ],
    "service_solution": [
        "service.read", "service.create", "service.update", "service.publish",
        "solution.read", "solution.create", "solution.update",
        "outcome.read", "outcome.verify",
    ],
    "discovery": [
        "discovery.run", "matching.request", "matching.feedback", "search.query",
    ],
    "commercial": [
        "engagement.read", "engagement.create", "engagement.accept", "engagement.fund",
        "engagement.cancel", "engagement.dispute",
        "quote.create", "quote.accept", "scope.change", "changeorder.approve",
        "contract.read", "contract.sign",
        "procurement.manage", "retainer.manage",
    ],
    "delivery": [
        "project.read", "project.create", "project.update", "project.cancel",
        "milestone.submit", "milestone.accept", "milestone.reject",
        "task.manage", "deliverable.submit", "deliverable.accept",
    ],
    "trust_quality": [
        "qa.run", "qa.review", "acceptance.decide",
        "dispute.create", "dispute.manage", "reputation.read", "proof.publish",
    ],
    "finance": [
        "finance.read", "finance.manage",
        "payment.create", "payment.authorize", "payment.release",
        "payout.read", "payout.manage", "refund.create",
        "invoice.read", "subscription.manage", "ledger.read",
    ],
    "enterprise": [
        "enterprise.workforce.manage", "vendor.manage", "compliance.manage",
        "talentpool.manage", "dataroom.access",
    ],
    "growth_crm": [
        "crm.read", "crm.manage", "recommendation.read",
    ],
    "ai_platform": [
        "ai.run", "ai.approve", "agent.execute", "agent.manage",
    ],
    "platform_ops": [
        "admin.access", "moderation.manage", "config.manage", "featureflag.manage",
        "audit.read", "support.manage", "notification.manage", "integration.manage",
    ],
}


def all_permissions() -> list[str]:
    perms: list[str] = []
    for group in PERMISSIONS.values():
        perms.extend(group)
    return sorted(set(perms))


# ── Platform-level roles (on the User) → coarse permission set ───────────────
# The authoritative, resource-scoped decision is still the Policy Engine; this is the
# baseline capability granted by a user's *primary platform role*.
PLATFORM_ROLE_PERMISSIONS: dict[str, list[str]] = {
    "guest": [],
    "individual_client": [
        "user.read", "user.update", "security.read", "security.manage",
        "talent.search", "talent.invite", "talent.hire",
        "service.read", "solution.read", "discovery.run", "matching.request",
        "search.query", "engagement.read", "engagement.create", "engagement.accept",
        "engagement.fund", "quote.accept", "contract.read", "contract.sign",
        "project.read", "milestone.accept", "deliverable.accept", "acceptance.decide",
        "dispute.create", "finance.read", "payment.create", "invoice.read",
        "reputation.read", "crm.read", "recommendation.read", "ai.run",
    ],
    "freelancer": [
        "user.read", "user.update", "security.read", "security.manage",
        "provider.profile.read", "provider.profile.update", "provider.services.manage",
        "provider.availability.manage", "provider.finance.read",
        "skill.manage", "verification.submit",
        "service.read", "service.create", "service.update", "service.publish",
        "solution.read", "search.query", "discovery.run",
        "engagement.read", "quote.create", "scope.change", "contract.read", "contract.sign",
        "project.read", "project.update", "milestone.submit", "task.manage",
        "deliverable.submit", "qa.run", "proof.publish",
        "finance.read", "payout.read", "invoice.read", "reputation.read",
        "crm.read", "crm.manage", "recommendation.read", "retainer.manage", "ai.run",
    ],
    "business_owner": [
        "user.read", "user.update", "security.read", "security.manage",
        "organization.read", "organization.create", "organization.update",
        "organization.members.read", "organization.members.manage",
        "organization.roles.manage", "organization.billing.manage",
        "organization.ownership.transfer",
        "workspace.read", "workspace.create", "workspace.update", "workspace.switch",
        "invitation.create", "invitation.revoke", "delegation.grant", "delegation.revoke",
        "talent.search", "talent.invite", "talent.hire", "service.read", "solution.read",
        "discovery.run", "matching.request", "search.query",
        "engagement.read", "engagement.create", "engagement.accept", "engagement.fund",
        "engagement.cancel", "quote.accept", "scope.change", "changeorder.approve",
        "contract.read", "contract.sign", "procurement.manage", "retainer.manage",
        "project.read", "project.create", "project.update", "project.cancel",
        "milestone.accept", "deliverable.accept", "acceptance.decide", "dispute.create",
        "dispute.manage", "finance.read", "finance.manage", "payment.create",
        "payment.authorize", "payment.release", "payout.read", "refund.create",
        "invoice.read", "subscription.manage", "reputation.read", "vendor.manage",
        "talentpool.manage", "crm.read", "crm.manage", "recommendation.read", "ai.run",
        "ai.approve",
    ],
    "business_member": [
        "user.read", "user.update", "security.read",
        "organization.read", "organization.members.read", "workspace.read",
        "workspace.switch", "talent.search", "talent.invite", "talent.hire",
        "service.read", "solution.read", "discovery.run", "matching.request",
        "search.query", "engagement.read", "engagement.create", "quote.accept",
        "contract.read", "project.read", "project.create", "project.update",
        "milestone.accept", "deliverable.accept", "acceptance.decide", "dispute.create",
        "finance.read", "reputation.read", "crm.read", "recommendation.read", "ai.run",
    ],
    "enterprise_admin": [
        # Business owner set + enterprise operations
        "user.read", "user.update", "security.read", "security.manage",
        "organization.read", "organization.create", "organization.update",
        "organization.members.read", "organization.members.manage",
        "organization.roles.manage", "organization.billing.manage",
        "organization.ownership.transfer",
        "workspace.read", "workspace.create", "workspace.update", "workspace.switch",
        "invitation.create", "invitation.revoke", "delegation.grant", "delegation.revoke",
        "talent.search", "talent.invite", "talent.hire", "service.read", "solution.read",
        "discovery.run", "matching.request", "search.query",
        "engagement.read", "engagement.create", "engagement.accept", "engagement.fund",
        "engagement.cancel", "quote.accept", "scope.change", "changeorder.approve",
        "contract.read", "contract.sign", "procurement.manage", "retainer.manage",
        "project.read", "project.create", "project.update", "project.cancel",
        "milestone.accept", "deliverable.accept", "acceptance.decide", "dispute.create",
        "dispute.manage", "finance.read", "finance.manage", "payment.create",
        "payment.authorize", "payment.release", "payout.read", "refund.create",
        "invoice.read", "subscription.manage", "ledger.read", "reputation.read",
        "enterprise.workforce.manage", "vendor.manage", "compliance.manage",
        "talentpool.manage", "dataroom.access", "crm.read", "crm.manage",
        "recommendation.read", "ai.run", "ai.approve", "integration.manage",
    ],
    "platform_admin": all_permissions() + ["admin.access"],
}


# ── Organization-scoped system roles → permission set (seeded per org) ───────
ORG_SYSTEM_ROLES: dict[str, tuple[str, list[str]]] = {
    "owner": ("Owner", PLATFORM_ROLE_PERMISSIONS["business_owner"]),
    "admin": ("Admin", [
        "organization.read", "organization.members.read", "organization.members.manage",
        "workspace.read", "workspace.create", "workspace.update", "invitation.create",
        "talent.search", "talent.hire", "project.read", "project.create", "project.update",
        "engagement.read", "engagement.create", "finance.read", "reputation.read",
        "crm.read", "crm.manage",
    ]),
    "hiring_manager": ("Hiring Manager", [
        "organization.read", "workspace.read", "talent.search", "talent.invite",
        "talent.hire", "service.read", "solution.read", "discovery.run",
        "matching.request", "engagement.read", "engagement.create", "quote.accept",
        "project.read", "project.create", "milestone.accept", "acceptance.decide",
    ]),
    "project_manager": ("Project Manager", [
        "organization.read", "workspace.read", "project.read", "project.create",
        "project.update", "task.manage", "milestone.accept", "deliverable.accept",
        "acceptance.decide", "changeorder.approve", "dispute.create", "qa.review",
    ]),
    "finance": ("Finance", [
        "organization.read", "workspace.read", "finance.read", "finance.manage",
        "payment.create", "payment.authorize", "payment.release", "refund.create",
        "invoice.read", "subscription.manage", "payout.read",
    ]),
    "procurement": ("Procurement", [
        "organization.read", "workspace.read", "procurement.manage", "vendor.manage",
        "talent.search", "engagement.read", "engagement.create", "contract.read",
    ]),
    "compliance": ("Compliance", [
        "organization.read", "workspace.read", "compliance.manage", "audit.read",
        "dataroom.access", "verification.review",
    ]),
    "member": ("Member", [
        "organization.read", "workspace.read", "project.read", "project.update",
        "task.manage", "engagement.read", "discovery.run", "search.query",
    ]),
    "viewer": ("Viewer", [
        "organization.read", "workspace.read", "project.read", "engagement.read",
        "finance.read", "reputation.read",
    ]),
}

# Actions that require step-up authentication (recent re-auth / MFA), regardless of role.
STEP_UP_ACTIONS: set[str] = {
    "payment.release", "payout.manage", "refund.create",
    "organization.ownership.transfer", "organization.billing.manage",
    "apikey.create", "user.delete", "security.manage",
}

# Actions an AI agent may never auto-execute (require human approval).
AGENT_APPROVAL_REQUIRED: set[str] = {
    "payment.create", "payment.authorize", "payment.release", "payout.manage",
    "refund.create", "contract.sign", "engagement.fund", "organization.ownership.transfer",
    "user.delete", "organization.billing.manage",
}
