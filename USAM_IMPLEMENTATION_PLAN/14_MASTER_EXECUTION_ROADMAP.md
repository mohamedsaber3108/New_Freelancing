# 14 — Master Execution Roadmap (Canonical)

One dependency-ordered roadmap that supersedes the inconsistent internal phase numbers across
the source files (see `01` C-5). Each milestone has a clear **exit criterion**. Nothing is an
MVP shortcut; each milestone is production-grade for its scope.

Legend: DoD = Definition of Done (domain + persistence + authz + validation + API + events +
audit + tests + observability + frontend wiring + admin control + security + failure handling).

---

## M0 — Foundations & scaffolding
- Create the Django modular monolith repo (`backend/`) alongside the existing frontend, using the
  **corrected bootstrap prompt in `18_BACKEND_BOOTSTRAP_PROMPT.md`** (Django 5 + DRF + SimpleJWT +
  allauth + Unfold(teal) + drf-spectacular + django-filter + custom envelope renderer/exception
  handler + TimeStampedModel/UUID + settings/requirements split + pytest-django/factory_boy +
  deploy files). Reject the source prompt's MVP scope; keep its tooling.
- Base infra: PostgreSQL, Redis, Celery (web/worker/beat), OpenSearch, S3-compatible storage,
  Docker compose for local, env config + validation, structured logging + request IDs, health
  checks, CI skeleton with quality gates.
- Cross-cutting kernel: API envelope, error catalog, DTO/serializer conventions, tenant context
  middleware, outbox/inbox tables, audit table, idempotency-key table, event bus abstraction.
- **Exit:** `/api/v1/health/*` green; empty CI passes; frontend can point `VITE_API_URL` at it.

## M1 — Identity, Organization, Multi-tenancy, Authorization  (Domain 1) — **gating**
- Users/accounts/orgs/workspaces/memberships/roles/permissions; RBAC+ABAC Policy Decision
  Engine; JWT + refresh rotation; sessions; OAuth; API keys; agent identity + delegated perms
  scaffolding; multi-tenant isolation + tests (Tenant A ↛ Tenant B).
- Wire frontend auth/onboarding/account/security to real endpoints; flip those flows off mocks.
- **Exit:** register→verify→login→workspace-switch works end-to-end against real backend;
  tenant isolation + IDOR tests pass; audit logging live.

## M2 — Talent, Providers, Skills, Verification, Availability  (Domain 3)
- Provider (7 types) + operating model; talent profile/portfolio/proof; skill ontology/evidence/
  recency; verification levels; availability/capacity states.
- Wire talent/provider/skills/verification frontend surfaces.
- **Exit:** provider onboarding + profile + skills + verification real; capacity states enforced.

## M3 — Service, Solution, Outcome + Marketplace catalog  (Domains 4, 2)
- Service (+packages/add-ons/versioning), Solution (templates/components/roles), Outcome model;
  marketplace catalog/CMS, categories/skills taxonomy.
- Wire services/solutions/teams/experts public + freelancer surfaces.
- **Exit:** create/publish/version a service and a solution; catalog browseable with real data.

## M4 — Discovery, Matching, Search, Graphs  (Domains 5, 10-partial)
- Problem/demand intake; discovery pipeline; solution router; OpenSearch hybrid search + indexing
  pipeline (event-driven); knowledge graphs; matching (explainable, score/confidence/risk);
  no-match resolution; feedback loop; recommendations.
- Wire explore/search/discovery/matching frontend + engagement journey (analyze/route/matches).
- **Exit:** problem → routed recommendation → ranked, explainable matches, security-trimmed.

## M5 — Finance core (ledger-first)  (Domain 9, part 1)  — build **now**, in parallel from M3
- Money/currency/FX; immutable double-entry ledger; pricing/fee/quote/checkout engines;
  engagement financial state machine; PaymentProviderInterface + adapters (no live provider yet);
  funds-protection abstraction; invoice/tax engines.
- Wire finance read surfaces (backend-calculated values only).
- **Exit:** quote→accept→(simulated) fund posts correct immutable ledger entries; invariants tested.

## M6 — Commercial + Delivery  (Domains 6, 7)
- Engagement engine + state machine; scope/change orders; contracts (versioned, signed
  immutable); procurement; retainer operations; continuation. Projects/milestones/tasks/
  deliverables (versioned)/capacity/scheduling/collaboration/project memory.
- Wire full engagement journey (proposal→contract→checkout→fund) + project workspace.
- **Exit:** end-to-end hire→contract→fund→project→milestone submit works against real backend.

## M7 — Trust & Quality  (Domain 8)
- QA/human QA; SLA; incident/escalation; risk scores; responsibility attribution; acceptance;
  outcome measurement/verification/confidence/benchmarking; reputation (decomposed+contextual);
  proof-of-work; disputes; fraud/integrity.
- Wire QA/acceptance/outcome/reputation/proof/disputes surfaces.
- **Exit:** milestone→QA→acceptance→outcome-verified→proof-created→reputation-updated as events.

## M8 — Finance completion + Enterprise + Growth/CRM  (Domains 9 part 2, 12, 13)
- Provider earnings/payout engine; refund/credit/coupon/compensation; subscriptions; retainers
  billing (Celery + dunning); managed-outcome model; enterprise billing; reconciliation/
  settlement; economic intelligence. Enterprise workforce OS/vendors/procurement/data room/
  compliance/SSO/SCIM/assignments. Growth: personalization/recommendation/CRM/customer success/
  experimentation/referrals.
- **Live payment provider integration** happens here (deploy/compliance dependent).
- Wire enterprise + business + freelancer growth surfaces + subscription/retainer UIs.
- **Exit:** subscriptions + retainers bill correctly; payouts eligible/processed; enterprise
  procurement→PO→engagement flow works; reconciliation clean.

## M9 — AI Platform + Intelligence + Platform Ops hardening  (Domains 11, 10, 14)
- AI Control/Knowledge Planes; Model Gateway + registries; structured outputs; AI usage ledger +
  cost governance; agent runtime + tools + approval gates; RAG + memory; Dalel grounded; eval +
  release gates + AI observability. **Wire real LLM provider calls here.** Marketplace control
  tower + analytics + data provenance. Full admin control tower; moderation; compliance/KYC;
  config/feature flags; localization; notifications/workflow/events hardening; integration
  framework.
- **Exit:** Dalel answers with grounded structured responses via real models within cost/permission
  guards; admin can run the business without DB edits; observability/DR/CI complete.

---

## Continuous workstreams (run across all milestones)
- **Security** (`08`), **Events/Workflows** (`07`), **Observability/SRE** (`12`), **Testing/QA**
  (`13`), **Frontend wiring** (`11`) advance milestone-by-milestone — never left to the end.
- After each milestone: run the final-pass audit (`Phase 14`) scoped to what shipped; update
  `15_FEATURE_MATRIX.md` and `16_GAP_REPORT_AND_BLOCKERS.md` with evidence.

## Scope guarantee (phasing sequences work — it never drops it)
Milestones M0–M9 and priorities P0–P3 define **order of implementation only**. **Every** engine
in `04_DOMAIN_AND_ENGINE_MAP.md` and **every** feature in `15_FEATURE_MATRIX.md` is in scope for
the final product. Nothing labeled P2/P3 or "later milestone" is optional — it is required and
scheduled. The product is not "done" until all 14 domains reach the Definition of Done. No
feature, engine, graph, agent, or surface may be removed to hit a milestone.

## External dependencies (flagged, not code blockers)
- Payment provider selection + legal entity + KYC/payout (Egypt/MENA) → gates M8 go-live only.
- AI provider account/keys → gates M9 real-model wiring only.
- Official USAM logo asset → cosmetic; frontend already has a logo component.

## Definition of "fully connected, no gaps" (the user's core requirement)
Achieved when: every frontend service call resolves to a real backend endpoint (mocks off in
prod); every engine in `04` is at DoD; the product loop runs end-to-end with real data across
all four OS surfaces + admin; finance/security/events/observability/tests are green; and the
final-pass audit returns `PASS`.
