# 01 — Reconciliation & Canonical Decisions

This document records every conflict, inconsistency, outdated decision, or ambiguity found
across the 18 source documents and the actual codebase, together with the resolved decision
and its rationale. Per the brief: *"Do not blindly implement everything exactly as written."*

Legend: **D** = Decision, **R** = Rationale, **A** = Action.

---

## C-1 — Product name: "Outcome Engine" / "Freelancer Talent Platform" vs "USAM"

- **Sources:** cloned `README.md` says *Outcome Engine*; the blueprint file is titled
  *Freelancer Talent Platform ... v4*; every backend prompt and `Front notes` say **USAM**;
  the actual frontend ships `usam-logo.tsx` and USAM copy.
- **D:** Canonical product name is **USAM**.
- **R:** The newest and most numerous sources (all backend prompts + frontend master + the
  actual committed code) agree on USAM. README is the oldest artifact.
- **A:** Replace `README.md`; audit for any remaining "Outcome Engine"/old strings; keep the
  blueprint doc as a historical reference only.

## C-2 — Brand palette: purple/violet (#635BFF) vs Deep Teal (#0A3836)

- **Sources:** old README design tokens list purple `#635BFF` / violet `#8B5CF6` / cyan
  `#22D3EE`. `Front notes` mandates Deep Teal `#0A3836` + Soft Sage `#BECFCF` and explicitly
  forbids purple/violet/neon. The actual `src/styles.css` **already implements Deep Teal** and
  aliases legacy `--violet`/`--cyan` onto the teal system.
- **D:** Deep Teal is canonical. **This conflict is already resolved in code.**
- **R:** The frontend evolved past the README; the mandated palette is live.
- **A:** No re-skin. Only: remove the stale palette description from README; optionally rename
  the legacy `--violet`/`--cyan` aliases to `--sage`/`--mist` call sites over time (cosmetic,
  low priority).

## C-3 — Backend stack: Django REST vs Node/BullMQ ambiguity

- **Sources:** old README says backend target = Django REST. `back1` OSS list mentions BullMQ
  (Node) *and* Valkey/RabbitMQ. Phases 11–14 explicitly reference **Django, DRF, Celery,
  pytest-django, Django system checks, Django settings, `DEBUG=True`**.
- **D:** Backend = **Django + DRF + Celery + Redis + PostgreSQL**.
- **R:** The dominant, most specific, most recent signal (phases 09–14) is unambiguously
  Django. BullMQ was listed as a generic OSS *candidate*, not a chosen stack; it is a Node
  library and is **rejected** for this platform. Celery is the job/queue engine.
- **A:** Ignore BullMQ. Use Celery + Redis. Frontend `api-client.ts` already anticipates
  "the real Django REST API".

## C-4 — Microservices vs modular monolith

- **Sources:** Blueprint §59.2 "Capability ≠ Microservice"; `01` and `back1` both say do NOT
  create 50–100 microservices; start modular monolith / few services.
- **D:** **Modular monolith** — one Django project, many bounded-context apps. Split out a
  service only when a concrete operational reason appears.
- **R:** Consistent across all sources; matches team-scale reality.
- **A:** Domain = Django app(s) with `models / services / repositories / policies / api /
  events / tasks / tests`. See `02` and `04`.

## C-5 — Internal phase numbering is inconsistent across files

- **Sources:** `PHASE 09` = Finance. `PROMPT 10` = Subscriptions/Retainers. Two files titled
  observability both say "PHASE 10" internally (filenames say 11 & 12). `prompt 13` (testing)
  says "PHASE 11" internally. `Phase 14` file says "PHASE 12" internally.
- **D:** Discard the conflicting internal numbers. Adopt one **canonical roadmap M0–M9**
  (see `14_MASTER_EXECUTION_ROADMAP.md`) that sequences all content by dependency.
- **R:** The numbers are editing artifacts; dependency order is what matters.
- **A:** Map each source file to a canonical milestone in `17_DELIVERABLES_INDEX.md`.

## C-6 — Two near-duplicate Observability specs

- **Sources:** `PHASE 11— OBSERVABILITY...` and `Phase 12— Observability...` cover the same
  ground (logging, tracing, metrics, health, backups, CI/CD, deploy) with the second being
  more Django-specific (`/api/v1/health/live|ready`, Celery Beat, PostgreSQL).
- **D:** Treat them as **one** Observability/SRE workstream; where they differ, prefer the
  more Django-specific `Phase 12` details.
- **A:** Consolidated in `12_OBSERVABILITY_SRE_DEVOPS_PLAN.md`. No duplicate infra.

## C-7 — "Escrow" terminology vs licensing reality

- **Sources:** `PHASE 09` and `PROMPT 10` warn: do not call held funds "escrow" unless the
  legal/payment architecture actually supports it.
- **D:** Use neutral terms: **funds protection / payment hold / platform-held funds**, behind
  a `FundsProtectionMode` abstraction implemented via licensed partners where required.
- **R:** Legal/compliance safety.
- **A:** Naming enforced in `09_FINANCE_PLAN.md`. Escrow-as-a-word only if a licensed provider
  is contracted.

## C-8 — Payment provider readiness (Egypt/MENA)

- **Sources:** `back1` Arabic note: Stripe Connect is marketplace-oriented but Egypt/MENA
  availability + legal entity + KYC/payout must be verified before assuming; Paymob/Fawry are
  regional candidates.
- **D:** Build `PaymentProviderInterface` + adapters **now**; do **not** hard-select a provider
  in code. Provider choice is a deployment/compliance decision, flagged as an external
  dependency, not a code blocker.
- **A:** `09_FINANCE_PLAN.md` §Payment abstraction. Ledger is the source of truth regardless.

## C-9 — AI timing

- **Sources:** `back1` + `08`: AI provider **interfaces/registries** = now; AI provider **API
  calls** = later; core platform must not block on AI.
- **D:** Build the AI Control Plane, Model/Agent/Tool/Prompt registries, structured-output
  schemas, permissions, and Dalel *orchestration shell* now; wire real LLM calls after core.
  Frontend Dalel/AI surfaces run on deterministic mock responses until then.
- **A:** `10_DISCOVERY_MATCHING_AI_PLAN.md`.

## C-10 — Frontend "must be rebuilt" (Front notes) vs frontend "already good"

- **Sources:** `Front notes` reads as a from-scratch redesign command; the actual repo already
  implements most of it (USAM brand, mega nav, Dalel, work-graph, onboarding, RTL, full route
  matrix, mock-driven services).
- **D:** **Do not rebuild the frontend.** Treat `Front notes` as the *acceptance spec* for the
  existing frontend, and only fill genuine gaps (deepen thin surfaces, wire real data, remove
  stale Lovable/branding remnants).
- **R:** The frontend already satisfies the bulk of `Front notes`; a rewrite would destroy
  working, spec-aligned work. The brief forbids breaking existing functionality.
- **A:** `11_FRONTEND_COMPLETION_PLAN.md` is a gap/deepening plan, not a rebuild.

## C-11 — Mock data vs "no fake production data"

- **Sources:** Every backend prompt forbids fake/placeholder production logic. The frontend is
  100% mock-adapter driven today.
- **D:** Mocks are **legitimate and valuable** as the frontend's development contract and for
  exercising loading/empty/error states. They live only in `src/services/mocks/` behind the
  `resolveRequest` swap point. They must **never** be the source of truth in production.
- **A:** Wire real API at `resolveRequest` (one function). Keep mocks for tests/Storybook/offline
  dev behind an explicit env flag. See `06` and `11`.

## C-12 — Domain count / naming drift across engine lists

- **Sources:** Blueprint lists 90+ engines and later 14 domains (§59). `02` lists ~120
  engines. Names occasionally differ (e.g., "Notification & Workflow Engine" later split into
  two).
- **D:** Adopt the Blueprint §59 **14-domain grouping** as the canonical organization, and the
  `02` engine inventory as the canonical capability checklist within those domains. Where a
  later section splits/renames an engine (Workflow≠Notification, surfaces≠engines §78), the
  later refinement wins.
- **A:** `04_DOMAIN_AND_ENGINE_MAP.md`.

## C-13 — Frontend `Money.currency` union vs "currencies must be configurable"

- **Sources:** `src/types/index.ts` hardcodes `currency: "USD"|"EGP"|"SAR"|"AED"`. `PHASE 09`
  says currencies must be admin-configurable, not hardcoded.
- **D:** Backend currency set is **configuration-driven**. Frontend type will widen to `string`
  (ISO-4217) fed by a `/config/currencies` endpoint; the current union is an acceptable
  interim default for the mock era.
- **A:** Tracked in `06` (contract) and `09` (currency engine).

## C-15 — `promt-backend (3).md` says "MVP" while everything else says "NOT an MVP"

- **Sources:** `promt-backend (3).md` is a **generic reusable Django MVP scaffolding prompt**
  ("I will provide you with a Frontend", "Project Admin" placeholders). It repeatedly says
  *"This is an MVP. Build only what is necessary. No over-engineering."* Every other spec + the
  user's own instructions say *"This is NOT an MVP ... complete, production-ready final product."*
- **D:** This prompt is adopted **only as the M0/M1 bootstrap recipe** for the Django project
  skeleton + auth + admin + deploy baseline. Its **MVP framing is rejected** for the platform as
  a whole. It is reframed into a production bootstrap (see new file `18_BACKEND_BOOTSTRAP_PROMPT.md`).
- **R:** Its *technical primitives* (Django 5, DRF, SimpleJWT, PostgreSQL, drf-spectacular, the
  exact `{success,data,message,errors}` envelope, pagination, pytest-django, factory_boy) are
  correct and match this plan. Its *scope philosophy* (single feature app, "add tables only when
  needed", "no Celery/S3 until later") contradicts the 14-domain production architecture and must
  not drive the build.
- **A:** Use it to generate `backend/config/*`, `apps/accounts`, `apps/core`, deploy files, tests
  harness — then **immediately** layer the 14 domains, multi-tenancy, policy engine, ledger,
  events/outbox, Celery, and search from `02`/`04`/`05`. Never let "MVP / skip it" language
  suppress a required USAM engine.

## C-16 — Concrete tooling the backend prompt pins down (adopt these)

- **Sources:** `promt-backend (3).md` names specific libraries my earlier plan left generic.
- **D — adopt:**
  - **`django-allauth`** for registration/email-verification/password-reset + **Google OAuth**
    (concrete choice on top of the SimpleJWT decision in `02`; allauth issues, SimpleJWT carries).
  - **`django-unfold`** as the Django Admin theme (INSTALLED_APPS: `unfold` before
    `django.contrib.admin`; register models with Unfold `ModelAdmin`).
  - **`django-filter` + DRF `OrderingFilter`** on list endpoints.
  - **Custom DRF JSON renderer** (envelope) + **custom exception handler** (matches FE contract).
  - **`TimeStampedModel`** abstract base + **public `UUIDField`** on every model.
  - **`django-cors-headers`**, **WhiteNoise** (static), **python-decouple** (env), **Gunicorn**.
  - **Settings split** `base/development/production/test`; **requirements/** split; `pytest.ini`;
    `setup.cfg` (flake8/isort); `.env.example`.
- **R:** These are sensible, mainstream Django choices consistent with the rest of the plan.
- **A:** Recorded in `02_TARGET_ARCHITECTURE.md` (stack table updated) and the bootstrap file `18`.

## C-17 — Unfold admin sample uses PURPLE brand colors

- **Sources:** `promt-backend (3).md` `UNFOLD["COLORS"]["primary"]` = purple (`168 85 247` etc.).
- **D:** Override with **USAM Deep Teal** (`#0A3836` family) so the admin matches brand (`Front
  notes` + `01` C-2).
- **A:** Bootstrap file `18` sets teal RGB triplets; no purple anywhere.

## C-18 — Backend prompt DEFERS things USAM needs early (Celery, S3, multi-app, tenancy)

- **Sources:** the prompt says local-disk media, console/SMTP email, "add Celery when needed",
  "sqlite ok" in dev, single `[feature_app]`, "keep schema minimal".
- **D:** Keep the *swap-ready structure* idea, but **Celery + Redis + transactional outbox +
  events**, **multi-tenancy**, **RBAC/ABAC policy engine**, and the **14-domain app layout** are
  required from M0/M1 — not deferred. Object storage may start local but must be S3-abstracted
  from day one (`django-storages` interface). Email may start SMTP but behind an interface.
- **R:** The product loop (engagement→payment→outcome→reputation) is event-driven and financial;
  deferring events/tenancy/authz would force a costly rewrite and violate the specs.
- **A:** Roadmap `14` M0 already includes Celery/outbox/tenancy; bootstrap file `18` reflects this.

## C-19 — "Fully live on AWS (t2.micro, Postgres on same EC2)" as the deployment

- **Sources:** the prompt mandates a single `t2.micro` EC2 with Postgres co-located, local media,
  Nginx + Gunicorn + Certbot, live deploy.
- **D:** Accept this **EC2/Nginx/Gunicorn/systemd/Certbot** recipe as the **staging / first-deploy**
  target (it is simple and real). For **production**, follow `12_OBSERVABILITY_SRE_DEVOPS_PLAN.md`:
  **managed PostgreSQL (RDS)**, **managed/replicated Redis**, **S3 object storage**, separate
  `web`/`worker`/`beat` processes, backups + PITR + restore testing, observability, CI/CD gates,
  zero-downtime deploy.
- **R:** Co-located Postgres on a t2.micro is fine to *demo/stage* but is a single point of
  failure and unfit for real money/data at scale — which the specs explicitly warn against.
- **A:** Deploy files from the prompt live under `deploy/` for staging; production infra is `12`.

## C-14 — Where deliverable docs should live

- **Sources:** Specs ask for many doc trees: `USAM_IMPLEMENTATION_STATUS/`, `/docs/api/`,
  `/docs/database/`, `/docs/testing/`, `/docs/infrastructure/`, `/docs/audit/`,
  `/docs/subscriptions/`, plus `EVENT_REGISTRY.md`, `WORKFLOW_CATALOG.md`, etc.
- **D:** This plan folder (`USAM_IMPLEMENTATION_PLAN/`) is the **strategic** plan. The
  spec-mandated operational docs will be generated **inside the backend repo** under `/docs/*`
  when the backend is created, and cross-referenced here.
- **A:** Mapping in `17_DELIVERABLES_INDEX.md`.

---

## Non-conflicts worth stating (things that agree cleanly)

- API envelope `{success, data, message, errors}` + pagination `{count, next, previous, results}`
  — agreed by README, `04`, `PHASE 09`, `Phase 14`, and **already implemented** in the frontend.
- Provider abstraction (7 types) and Engagement abstraction (9 types) — identical across
  blueprint, `01`, and the frontend `types/index.ts`.
- Immutable double-entry ledger, decimal money, no floats — agreed by `03`, `PHASE 09`, `Phase 14`.
- Identity ≠ Account ≠ Organization ≠ Workspace ≠ Provider ≠ Agent — agreed by blueprint §30/60,
  `01`, `06`, `03`.
- Event-driven with transactional outbox + idempotent consumers — agreed by `04`, `05`, `03`.
