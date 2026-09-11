# 08 — Security, IAM, Authorization & Multi-Tenancy Plan

Foundational layer. Nothing ships without it; every other domain depends on it.

## Identity model (keep concepts separate)

`User` (one human) ≠ `Account` ≠ `Organization` ≠ `Workspace` ≠ `Membership` ≠ `Provider` ≠
`Team` ≠ `Agent` ≠ `ServiceAccount`. One person can be a freelancer, an agency member, a
company founder, a client buyer, and an enterprise admin simultaneously — without duplicate
accounts. The frontend already models `Role`, `Permission`, `organizationId` on `User`.

## Authentication

- Django auth + DRF SimpleJWT: access (short-lived) + refresh (rotating, family-tracked,
  reuse-detected → family revoke). Email/password, email verification, password reset (no
  account enumeration), Google OAuth (validate issuer/audience/email-verified, safe linking),
  logout/session revocation. MFA-ready (TOTP/WebAuthn/recovery codes). Step-up auth for
  high-risk actions (email/password change, large payment, payout destination, ownership
  transfer, security policy, high-priv API key). Passwords hashed (Argon2/bcrypt); never logged
  or put in events.

## Authorization — central Policy Decision Engine

```
authorize(actor, action, resource, context) → ALLOW | DENY | REQUIRE_APPROVAL | REQUIRE_STEP_UP
```

- **RBAC:** roles per surface — platform (super_admin/platform_admin/moderator/support/finance/
  security), business (owner/admin/hiring_manager/pm/finance/member/viewer), enterprise
  (org_admin/workspace_admin/workforce_manager/procurement/compliance/finance/pm/analyst/
  viewer), provider (owner/admin/member/finance/pm).
- **ABAC:** actor + role + org + workspace + resource + owner + state + action + environment +
  risk + approval-state + sensitivity + time + device.
- Granular permissions in dot notation (`payment.release`, `milestone.accept`,
  `organization.members.manage`, `agent.execute`, `ai.approve`).
- **No** `if user.role == "admin"` scattered in code — one centralized layer. Every **write**
  (human or agent) routes through it.
- **IDOR protection:** `findAuthorizedX(actorContext, id)`, never `findX(id)` for protected
  resources. Object-level authz, not just endpoint-level.

## Multi-tenancy

- Tenant context established at request boundary; flows HTTP→service→domain→repo→events→jobs.
- Tenant-aware query layer prevents cross-tenant access. Public vs private data classified
  explicitly (PUBLIC/AUTHENTICATED/ORGANIZATION/WORKSPACE/PRIVATE/SENSITIVE/HIGHLY_SENSITIVE).
- Cross-tenant access (platform support, enterprise managed service, public discovery) is
  explicitly modeled and audited — never implicit unrestricted DB access.

## Agent security (ties to domain 11)

- Agent identity ≠ user. Delegated permissions ⊆ owner's, versioned, evaluated per action by
  the same Policy Decision Engine.
- Tool authorization happens **outside the model**: `Agent → tool policy → actor/agent authz →
  input validation → risk eval → approval if needed → execute → audit → result`.
- Tool risk levels LOW/MEDIUM/HIGH/CRITICAL determine approval requirements. CRITICAL (payment,
  contract, financial change, account deletion, privileged access) always requires human approval.
- Prompt-injection defense: treat portfolios/documents/messages/web/search results as untrusted;
  never let retrieved content redefine permissions.

## API & infrastructure security

- Rate limiting layered (IP/user/org/workspace/API-key/endpoint/agent), stricter on auth, reset,
  OTP, AI, webhooks. Brute-force/credential-stuffing protection with progressive delays.
- Input validation everywhere (body/query/params/headers/webhooks/file metadata/agent inputs).
  Output never leaks secrets/cross-tenant fields/stack traces.
- SQL/ORM safe (parameterized), SSRF protection (integrations/URL imports), file upload security
  (MIME+signature+size+sanitized names+malware scan+signed URLs+expiry).
- Secrets in vault/env, never in code/DB/logs/events/frontend bundles. Webhook signature +
  timestamp + replay protection.
- Security headers (CSP/HSTS/X-Content-Type-Options/Referrer-Policy/Permissions-Policy), secure
  cookies, explicit CORS (no `*` with credentials), CSRF where cookie auth applies.

## RAG / search security

- Authorization happens **before** data reaches the model. Tenant-aware vector indexes and
  security-trimmed search indexes. No cross-tenant retrieval; revoked/deleted docs excluded.

## Enterprise

- SSO (SAML/OIDC) + SCIM provisioning ready (frontend already has `enterprise.sso`/`.scim`
  routes). Domain verification, role mapping, IP restrictions, session/MFA policies, data
  retention/export restrictions — all audited.

## Audit

Append-only audit for auth, permission/role/membership/ownership changes, financial actions,
contract actions, admin actions, AI actions, data export/deletion, security events, impersonation.
Record actor, action, resource, before/after (safe), reason, timestamp, request/correlation id,
IP/device where legal.

## Deliverables (backend repo)

`SECURITY_THREAT_MODEL.md`, `PERMISSION_MATRIX.md`, `TENANT_ISOLATION_MATRIX.md`,
`SECURITY_EVENT_MATRIX.md`, `AGENT_PERMISSION_MATRIX.md`, `security-readiness.md`.
