# M1 — Completion Report

**Status: COMPLETE and verified.** Identity / Organization / Authorization / Tenancy deepened
to production DoD, and the existing frontend is now connectable to the real backend without
breaking anything (default remains mock; real API is opt-in via env). 35 backend tests pass;
OpenAPI schema clean; frontend `src/` changed in exactly two intended files.

---

## 1. Files created / modified

**Backend — created**
- `apps/core/permissions_catalog.py` — 111-permission catalog across 14 domains; platform-role
  and org-system-role → permission maps; `STEP_UP_ACTIONS`; `AGENT_APPROVAL_REQUIRED`.
- `apps/core/policy_rules.py` — concrete rules registered with the Policy Decision Engine.
- `apps/accounts/tokens.py` — hashed, single-use, expiring `AuthToken` (email verify + reset).
- `apps/accounts/account_serializers.py`, `apps/accounts/account_views.py` — security/account/
  onboarding/verification.
- `apps/organizations/management_views.py` — org create, invite/accept, members, workspace
  create/switch.
- `apps/accounts/migrations/0002_*`, `apps/organizations/migrations/0002_*`.
- `docs/PERMISSION_MATRIX.md`.
- `tests/integration/test_m1_auth_flows.py`, `tests/integration/test_m1_organizations.py`.

**Backend — modified**
- `apps/core/apps.py` (register policy rules in `ready()`).
- `apps/accounts/models.py` (custom-User permission mapping; UserSession, LoginEvent,
  AccountSettings, VerificationCase, ProfileVisibility; imports).
- `apps/accounts/views.py` (register issues verify token; login records session+event; Google
  id_token verify; forgot/reset/verify/resend endpoints; helpers).
- `apps/accounts/urls.py`, `apps/accounts/admin.py`.
- `apps/organizations/models.py` (Invitation, DelegatedAccess), `urls.py`, `admin.py`.
- `apps/core/management/commands/seed_dev.py` (seed all 8 org system roles from catalog).

**Frontend — modified (exactly two files + one root env sample; verified via git)**
- `src/services/api-client.ts` — added the `USE_REAL_API` env switch and made `resolveRequest`
  choose mock (default) or real transport. **All public exports preserved unchanged.**
- `src/services/http-transport.ts` — **new**: the real HTTP transport.
- `.env.example` (repo root) — **new**: documents `VITE_API_URL` / `VITE_USE_REAL_API`.
- `git status --short src/` shows only `M api-client.ts` and `?? http-transport.ts`. No
  component/route/hook/store/service-definition file was touched.

## 2. Dependencies added and why
**None.** M1 reused the M0 stack (SimpleJWT, allauth, DRF, drf-spectacular). Google id_token
verification uses `PyJWKClient` from the already-installed `PyJWT`. No new frontend deps.

## 3. Database models / migrations
- **accounts 0002:** `AccountSettings`, `LoginEvent`, `UserSession`, `AuthToken`,
  `VerificationCase`.
- **organizations 0002:** `Invitation`, `DelegatedAccess`.
- Applied cleanly; `makemigrations --check` → none; `check` → 0 issues.

## 4. APIs implemented (all `/api/v1/`, enveloped, in Swagger; match the frontend services)
- **Auth:** `/auth/forgot-password`, `/auth/reset-password`, `/auth/verify-email` (→`{state}`),
  `/auth/resend-verification`, `/auth/google` (real id_token verify; 501 if unconfigured).
  Register now issues an email-verification token; login records a session + login event.
- **Security center (`securityService`):** `/security`, `/security/password`, `/security/revoke`,
  `/security/revoke-all` (blacklists refresh jti).
- **Account (`accountService`):** `/account/visibility` (GET/POST), `/account/deletion` (GET/POST).
- **Onboarding (`onboardingService`):** `/onboarding`, `/profile-completeness`.
- **Verification (`identityService`):** `/verifications`, `/verifications/submit`.
- **Organizations (`orgService`):** `/organizations/create`, `/organizations/{uuid}/members`,
  `/organizations/{uuid}/invitations`, `/organizations/{uuid}/workspaces`, `/invitations/accept`,
  `/workspaces/{uuid}/switch`.

## 5. Foundations implemented
- **Authorization (RBAC+ABAC):** central Policy Decision Engine now backed by a full permission
  catalog and concrete rules — anonymous→DENY, platform-admin→ALLOW, agent high-impact→
  REQUIRE_APPROVAL, step-up actions→REQUIRE_STEP_UP, otherwise RBAC over the actor's effective
  permissions (platform role ∪ active org-membership roles). Every org write routes through it.
- **Auth completion:** email verification + resend, password reset/confirm (single-use hashed
  tokens, anti-enumeration), real Google OAuth id_token verification issuing a JWT session.
- **Sessions/security:** device/session tracking tied to refresh jti; list + revoke + revoke-all
  (blacklists tokens); login history; connected accounts from allauth; step-up action set.
- **Account:** profile visibility, soft account-deletion request state.
- **Organization/tenancy:** create org (seeds roles + default workspace + owner membership),
  invitations (create/accept, expiring hashed token, email-bound), members listing (membership-
  scoped — non-members 403), workspace create + switch, DelegatedAccess model (acting-as
  foundation). Domain events emitted via outbox on org/member lifecycle.
- **Frontend transport:** real fetch behind `resolveRequest`; JWT attach; transparent 401→
  refresh-rotation→retry; `Idempotency-Key` on mutations; `X-Request-ID`; backend error envelope
  mapped to the exact `ApiError` shape/codes. Opt-in via env; mock remains the default.

## 6. Tests — results
`pytest` → **35 passed** (14 M0 + 21 new/updated M1), ~2s. New M1 coverage:
- Email verification flow (+ bad token → `failed`).
- Forgot-password anti-enumeration; password reset single-use.
- Security overview shape; visibility roundtrip + invalid value → 400; deletion state.
- Onboarding + completeness; verifications list (5 tiers) + submit → pending.
- Org create; invitation → accept; members list requires membership (403 for outsiders);
  workspace switch; **RBAC: individual_client cannot create org (403)**.

## 7. Frontend contract compatibility — verified
- Only `resolveRequest` internals changed; `apiRequest`/`apiList`/`toApiError`/`isApiError`/
  `buildEnvelope`/`buildPage`/`API_BASE_URL`/`RequestOptions` all preserved → **no UI/hook/
  service change required**.
- Backend endpoint paths match the frontend service methods exactly (auth/session/users/
  security/account/onboarding/verifications/organizations).
- `ApiError.code` union confirmed and mapped (`unauthorized|forbidden|not_found|offline|server|
  validation|rate_limit|conflict`).
- HTTP-verified live: register(business)→org.create→invite→security→verifications; RBAC 403;
  unauth→`AUTHENTICATION_REQUIRED`; `/api/docs/` 200.

## 8. Remaining gaps / blockers / external deps
- **Not blockers (later milestones):** SMTP/SES real email delivery (console backend in dev),
  Google client credentials (endpoint returns 501 until set — by design), API-key management UI
  (integration framework milestone), full delegated-access acting-as request flow.
- **Progressive integration note:** with the real API enabled, only M1 surfaces (auth/identity/
  org) are live; other frontend services (`/engagement/*`, `/org/*` deep, `/platform/*`) still
  expect their domains, which land in M2–M8. The env flag makes this opt-in, so the app keeps
  working on mocks by default.
- **External:** none new. (Payment provider = M8; AI provider = M9.)

## 9. Decisions made
- **Coarse↔fine permissions bridge:** `User.permissions_list` maps the full dot-notation
  catalog down to the frontend's coarse `Permission` union (so `hasPermission` keeps working)
  while the Policy Engine uses the full catalog internally.
- **Google via id_token (not redirect):** the frontend obtains the id_token (Google Identity
  Services) and posts it; the backend verifies against Google JWKS. Cleaner for a SPA than a
  server redirect flow; allauth remains installed for future providers.
- **Workspace switch scoped to org membership:** switching targets any workspace in an org the
  user actively belongs to (not only a workspace with an existing membership row) — matches
  real product behavior.
- **Transport opt-in, not forced:** flipping to the real API is env-gated so the frontend is
  never broken during progressive backend rollout.

## 10. M1 Definition-of-Done checklist
- [x] Full RBAC/ABAC permission catalog + system roles seeded + concrete policy rules wired
- [x] Auth completion (verify/resend/forgot/reset + Google id_token) matching frontend
- [x] Sessions/devices + revoke/revoke-all + login history + security events + step-up set
- [x] Account visibility + deletion state
- [x] Org create + invitations (create/accept) + members + workspace create/switch + delegated
      access model
- [x] Onboarding submit + completeness; verification tiers list/submit
- [x] Frontend real transport (JWT + refresh rotation + idempotency + request-id + error mapping)
      behind `resolveRequest`, env-gated, drop-in
- [x] Tenant isolation enforced on org writes (non-member 403) + tested
- [x] Domain events emitted (outbox) on org/member lifecycle
- [x] Audit records on all sensitive M1 actions
- [x] Tests (35 pass) + system check + migration check + clean OpenAPI + live HTTP smoke

## 11. Confirmation: nothing lost or broken
Frontend `src/` changed in exactly two intended files (transport only); default behavior is
identical (mocks). Backend M0 endpoints and all M0 tests remain green. No feature removed, no
contract broken.

---

**M1 is verified and complete. Ready to proceed to M2 (Talent / Providers / Skills / Verification).**
