# 16 — Gap Report & Production Blockers

Prioritized. P0 = must exist for a safe, correct, connected platform; P1 = core product
completeness; P2 = depth/optimization; P3 = future/moat.

## The single biggest gap
**There is no backend.** The frontend is a strong mock-driven USAM app; the Django platform is
greenfield. Every "fully connected / no gaps" requirement depends on building it (M0–M9) and
flipping the frontend transport from mock → real. This is the critical path.

## P0 — Blockers (correctness, security, money, integrity)
- **B1** Identity/Org/Multi-tenancy/Authorization foundation (Domain 1). Everything depends on it.
- **B2** Tenant isolation enforced server-side + tests (Tenant A ↛ Tenant B). IDOR/BOLA protection.
- **B3** Immutable double-entry ledger + Money(decimal)/currency + idempotency. No floats. Build
  before any money movement. Financial invariants tested.
- **B4** PaymentProviderInterface + webhook verification/idempotency (even before a live provider).
- **B5** Engagement + financial state machines (no arbitrary status mutation; command endpoints).
- **B6** Event bus: transactional outbox + idempotent consumers + DLQ (prevents lost/duplicated
  business+financial events).
- **B7** AuthN: JWT + refresh rotation + reuse detection; secrets in vault; `DEBUG=False` in prod.
- **B8** Audit logging (append-only) for auth/financial/contract/admin/AI actions.
- **B9** Frontend real transport with token attach + refresh + idempotency headers (the wiring
  that makes it "connected"), mocks disabled in production.

## P1 — Core product completeness
- Provider/talent/skills/verification/availability (Domain 3).
- Service/solution/outcome + marketplace catalog (Domains 4, 2).
- Discovery/router/search(OpenSearch)/matching(explainable)/graphs/no-match (Domain 5, 10-part).
- Commercial: quote/checkout/scope/change-orders/contracts/procurement/retainer/continuation (6).
- Delivery: projects/milestones/tasks/deliverables/capacity/scheduling/collaboration/memory (7).
- Trust & Quality: QA/SLA/incident/risk/acceptance/outcome-verification/reputation/proof/
  disputes/fraud (8).
- Finance completion: earnings/payout/refund/credit/invoice/tax/subscriptions/retainers/managed-
  outcome/enterprise-billing/reconciliation (9).
- Platform Ops: notifications/messaging/documents+storage/calendar/support/config+flags/
  moderation/localization backend/integration framework/admin control tower (14).
- Observability/SRE/CI-CD/backups/DR (12) and the test architecture (13) — as continuous P1.

## P2 — Depth & optimization
- Enterprise (workforce OS/vendors/procurement depth/data room/SSO/SCIM/assignments) (12).
- Growth & CRM (personalization/recommendation/lifecycle/customer success/experimentation) (13).
- Economic intelligence, marketplace control tower, analytics depth (9, 10).
- Frontend surface deepening + full test suite (11).
- Performance tuning (N+1, indexes, caching), search relevance tuning.

> **Priorities are sequencing, not scope.** P1/P2/P3 are all **required** for the final USAM
> product. Priority means "build in this order for lowest risk," never "may be skipped." A P3
> item is as mandatory to the final product as a P0 item — it is simply built later.

## P3 — AI infrastructure & moat
- AI Control/Knowledge Planes, Model Gateway + registries, agent runtime, RAG + memory, Dalel
  real-model wiring, eval + release gates + AI observability (11 in blueprint = M9).
- Personal AI Twin, outcome prediction, public API/white-label, workforce forecasting.
  (Interfaces built earlier; live intelligence here.)

## External dependencies (not code blockers — flag to stakeholders)
- **E1** Payment provider selection + legal entity + KYC/payout for Egypt/MENA (gates M8 go-live).
  Verify Stripe Connect availability vs Paymob/Fawry before committing.
- **E2** AI provider account + keys + budget (gates M9 real-model wiring).
- **E3** Official USAM logo asset (cosmetic; FE has a logo component already).
- **E4** Legal/tax/KYC/AML review per jurisdiction before financial go-live.
- **E5** Domain/TLS/CDN/cloud infra provisioning for staging + production.

## Risks & watch-items
- Scope is very large; enforce the DoD per engine to avoid "looks done" illusions. Use the
  post-milestone final-pass audit (`Phase 14` model) with evidence, not assertions.
- Do not let the frontend drift ahead of the backend contract — keep OpenAPI + contract tests as
  the single source of truth once M0 lands.
- Keep the "capability ≠ microservice" discipline; resist premature service extraction.
- Finance and authorization are where bugs are most expensive — over-invest in their tests.
