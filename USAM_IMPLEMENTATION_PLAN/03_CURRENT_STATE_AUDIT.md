# 03 — Current-State Audit (Evidence-Based)

What actually exists today, verified by reading the repository. Status legend:
✅ complete · 🟢 production-ready · 🟡 partial · ⚠️ frontend-only (no backend) · ❌ missing ·
🔗 integration required · 🗑️ remove.

## Repository facts

- Workspace root = the **frontend** app (cloned from `genius-weave-hub`, now USAM-branded).
- `freelancing/` = the **spec/prompt** documents (this analysis' inputs).
- There is **no backend** in the workspace. The Django platform is **greenfield**.

## Frontend — what exists (verified)

| Area | Evidence | Status |
|------|----------|--------|
| Stack | `package.json`: TanStack Start/Router 1.x, React 19, Tailwind v4, Radix/shadcn, TanStack Query, Zustand, RHF, Zod, Recharts, R3F; Bun | 🟢 |
| USAM brand | `src/components/brand/usam-logo.tsx`, `dalel-mark.tsx`; Deep Teal in `src/styles.css` (`--teal-900:#0a3836`, `--sage`, `--mist`) | 🟢 |
| Design system | `src/design-system/tokens.ts` + `primitives.tsx`; full token scale; 70+ `components/ui/*` | 🟢 |
| API contract | `src/types/index.ts` `ApiEnvelope`/`Paginated`; matches spec exactly | 🟢 |
| Domain types | `ProviderType` (7), `EngagementType` (9), `Role`, `Permission`, `VerificationLevel`, `Money` | 🟢 |
| Transport abstraction | `src/services/api-client.ts`: UI→hooks→services→client→`resolveRequest`→mock. Envelope unwrap centralized. `API_BASE_URL="/api"` | 🟢 |
| Service layer | `src/services/index.ts`: session/talent/catalog/project/notification/ai/opportunity/auth/onboarding/identity/security/account/offering/consultation/discovery/engagement/freelancer/org/platform | 🟢 |
| Mock adapter | `src/services/mocks/*` (latency, envelope, pagination, error codes) | 🟢 (dev only) |
| Route matrix | ~180 routes across public/auth/freelancer/client/business/enterprise/shared/finance/discover/checkout/errors | 🟢 breadth |
| State stores | `src/stores/*`: auth, discovery, engagement, guidance, preferences, project-execution, project-memory | 🟢 |
| i18n / RTL | `src/i18n/*` (en/ar) | 🟢 |
| Onboarding | `src/features/onboarding/*`, `components/onboarding/*` (tours, checklists, hints) | 🟢 |
| Engagement journey | `src/features/engagement/*` (discovery-flow, matching, interview, deal, contract-checkout, funded panel) | 🟡 (mock-deep) |
| Freelancer/Client/Business/Enterprise OS | `src/features/freelancer|org|platform/*` + routes | 🟡 (breadth done, depth varies) |
| Dalel surfaces | `routes/dalel.tsx`, `components/dalel/*` | 🟡 (mock) |

### Frontend gaps / cleanup (see `11`)
- ⚠️ Everything is **mock-driven**; no real backend wiring yet.
- 🗑️ `src/lib/lovable-error-reporting.ts` + `@Lovable` twitter meta + `.lovable.app` URLs in
  `page-kit.tsx`/`robots.txt` (Lovable residue; harmless but should be neutralized).
- 🗑️ `README.md` stale ("Outcome Engine").
- 🟡 Some deep surfaces (project workspace, disputes, procurement, data room, financial
  breakdowns) are likely presentational shells needing real data shapes + edge states.
- ❌ No env-based API base URL / auth token attachment / refresh-rotation client logic yet.
- ❌ No frontend test suite wired to the contract.

## Backend — what exists

**Nothing.** Everything in domains 1–14 is ❌ **greenfield to implement**. This is the bulk of
the remaining work and the gating dependency for "fully connected, no gaps".

## Frontend ↔ Backend contract alignment

Because the frontend already speaks the exact envelope, pagination, provider/engagement
vocabularies, and domain-oriented service methods the backend specs require, the contract is
**already ~80% pre-negotiated**. The backend must implement endpoints that satisfy the existing
`src/services/index.ts` signatures. Divergences are tracked in `06` and `15`.

## Headline conclusion

- The **frontend is not the risk** — it is a strong, spec-aligned asset. Do not rebuild it.
- The **backend is the entire critical path.** "Fully connected, complete, integrated across
  frontend, backend, APIs, database, engines, workflows" is achieved by building the Django
  platform to the existing contract and flipping `resolveRequest` from mock → real.
