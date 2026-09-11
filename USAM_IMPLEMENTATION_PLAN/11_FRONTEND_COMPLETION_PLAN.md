# 11 — Frontend Completion Plan

**Do not rebuild the frontend.** It is a strong, USAM-branded, spec-aligned asset. This is a
gap-fill, real-data-wiring, and cleanup plan. It treats `Front notes` as the acceptance spec
for what already exists.

## A. Cleanup (low risk, do early)

1. Replace stale `README.md` ("Outcome Engine") with a USAM README.
2. Neutralize Lovable residue: `src/lib/lovable-error-reporting.ts` and its use in
   `src/routes/__root.tsx`; `@Lovable` twitter meta and `.lovable.app` URLs in
   `components/marketing/page-kit.tsx` and `public/robots.txt` → replace with USAM values or a
   generic telemetry adapter. (Connection to Lovable itself is already removed.)
3. Optionally rename legacy `--violet`/`--cyan` token aliases to `--sage`/`--mist` at call sites
   (cosmetic; the palette is already correct).

## B. Real-API wiring (the core connection step)

The whole swap lives at one function — `resolveRequest` in `src/services/api-client.ts`.

1. Introduce env config: `VITE_API_URL`; `API_BASE_URL = \`${VITE_API_URL}/api/v1\``.
2. Add a real transport: `fetch`-based, attaches JWT access token, handles 401 → refresh-token
   rotation → retry, maps backend error envelope → `ApiError`, forwards `Idempotency-Key` for
   mutations, propagates `X-Request-ID`.
3. `resolveRequest` chooses transport by env flag: `USE_MOCKS` (default in dev/test/Storybook) →
   mock adapter; otherwise → real transport. Mocks stay for offline/dev/test only.
4. Reconcile the handful of path/shape mismatches from `06` (`/session`↔`/me`, `/engagement/*`
   façade). Backend provides the façade so the FE service layer does **not** change.
5. Because envelope, pagination, and domain types already match, **no component changes** are
   required for the transport flip — only the transport module + env.

## C. Auth & session hardening (frontend side)

- Token storage strategy (httpOnly cookie preferred; else memory + refresh), refresh rotation,
  reuse detection handling, workspace/role switching wired to real `/me` + membership, protected
  route guards backed by real permissions, `session-expired`/`forbidden`/`rate-limit` pages
  wired to real 401/403/429.

## D. Surface deepening (breadth is done; add depth + real edge states)

For each surface, ensure all 8 data states (loading/empty/error/success/partial/permission-
denied/not-found/offline) are real against the backend, and forms support client+server
validation, field errors, submit states, and recovery. Priority surfaces to deepen:

- **Engagement journey** (`features/engagement/*`): analyze→route→blueprint→matches→interview→
  proposal→quote→contract→checkout→fund — wire to real discovery/matching/quote/engagement APIs;
  show real match explanations, scope, acceptance criteria.
- **Project workspace** (`features/org/project-workspace.tsx`): milestones/tasks/deliverables/
  files/messages/activity/approvals/change-requests/acceptance/risks/payments — real data + state
  machines.
- **Finance surfaces** (`routes/finance.*`, `features/platform/finance.tsx`): show only
  backend-calculated fees/taxes/earnings/balances; never compute money in FE.
- **Disputes / procurement / data room / private talent pools / managed outcomes / team
  recomposition / continuation** — confirm real data shapes + permissions.
- **Dalel** (`routes/dalel.tsx`, `components/dalel/*`): structured responses (UNDERSTANDING/
  RECOMMENDATION/OPTIONS/WHY/NEXT), context-awareness, permission-bounded actions; runs on
  deterministic backend responses until real AI is wired.
- **Admin control tower**: the specs require a full admin surface. Confirm coverage
  (users/providers/orgs/marketplace/finance/disputes/verification/fraud/moderation/ranking/
  feature-flags/config/AI/agents/audit/system-health) — add missing admin routes/pages.

## E. Testing (frontend)

- Vitest + React Testing Library for components/hooks; contract tests asserting FE service calls
  match the backend OpenAPI; Playwright for critical journeys (register→onboard, discovery→hire,
  freelancer service publish, checkout→fund, project→milestone→acceptance). Accessibility checks
  (keyboard, focus, ARIA, contrast) and RTL snapshot checks.

## F. Guardrails (keep the good architecture)

- UI never calls `fetch`/`axios` directly — only services. Enforce with lint rule.
- No hardcoded money/fees/business rules in components — display backend values only.
- Keep design tokens as the only source of colors/spacing/radius/shadow/motion.
- Preserve loading/empty/error/success discipline everywhere.

## What NOT to do

- No rewrite, no new UI library, no new icon set, no purple/neon, no duplicate components, no
  breaking of existing routes or the service-layer contract.
