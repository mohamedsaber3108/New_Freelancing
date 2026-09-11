# 02 — Target Architecture (Canonical)

One architecture. Everything else in this plan conforms to it.

## The five layers (Blueprint §51)

```
1. GRAPHS / DATA        — Talent, Skill, Evidence, Service, Solution, Outcome, Project,
                          Team-Compatibility, Client-Preference, Provider-Performance,
                          Reputation, Reliability, Availability/Capacity, Demand/Supply,
                          Pricing, Knowledge, Execution-Event graphs. Source of truth = PostgreSQL.
2. DETERMINISTIC ENGINES— Finance, Contracts, Scheduling, Payments, Workflow, SLA, Compliance,
                          Engagement state machine. Rule-bound, auditable.
3. AI ENGINES           — Matching, Pricing intelligence, Recommendation, Discovery,
                          Solution design. Probabilistic, continuously learning.
4. AI AGENTS            — Dalel + Discovery/Matching/Client/Freelancer/Business/Enterprise/
                          Project/QA/Risk agents. Goal-directed *users* of engines, never
                          replacements for them. Split into AI Control Plane + Knowledge Plane.
5. USER SURFACES        — Public marketplace, Freelancer OS, Client OS, Business OS,
                          Enterprise Workforce OS, Admin Control Tower.
```

Hard boundary: **an agent decides; an engine executes.** The LLM is never the authorization
mechanism, never the source of financial truth, never the source of business state.

## Foundational layers (sit above everything — Blueprint §60–65)

```
IDENTITY & ORGANIZATION → TENANT / WORKSPACE / MEMBERSHIP / PERMISSIONS → GRAPHS + ENGINES + AI
```

- **Identity & Organization** (entry layer, not a peer engine).
- **Multi-tenancy** (Tenant → Workspace → Members/Projects/Providers/Finance/Docs/AI-context).
- **Authorization & Policy Decision Engine** (RBAC + ABAC → ALLOW / DENY / REQUIRE_APPROVAL /
  REQUIRE_STEP_UP). Every write routes through it, human or agent.
- **Agent Delegated Permissions** (agent scope ⊆ owner scope, versioned, evaluated per action).
- **Secrets & Credentials Management** (vault; never plaintext in DB/logs/events).
- **Environment & Sandbox model** (prod/staging/preview/sandbox; agents restricted from prod).

## The 14 domains (canonical grouping — Blueprint §59)

1. **Identity & Organization** — identity, accounts, orgs, workspaces, memberships, roles,
   policy decision engine, delegated access, multi-tenancy, SSO/SCIM.
2. **Marketplace** — catalog/CMS, liquidity, supply-acquisition & demand-generation, cold
   start, ranking governance & anti-gaming.
3. **Talent** — talent graph, provider model & operating model, skill ontology/evidence/
   recency, verification levels.
4. **Service & Solution** — service/solution graphs, solution marketplace, solution
   optimization, packages.
5. **Discovery & Matching** — problem/demand, discovery, solution router, matching & ranking,
   feedback, explainability, search indexing, personalization.
6. **Commercial** — engagement engine + state machine, quote/checkout, order lifecycle, scope
   & change orders, procurement, package architecture, retainer operations.
7. **Delivery** — project ops, capacity & resource planning, workforce scheduling, deliverable
   management, dependencies, collaboration, project knowledge & memory.
8. **Trust & Quality** — QA/human QA, SLA, incident & escalation, risk (delivery/provider/
   client), responsibility & dependency, acceptance, outcome measurement/verification/
   benchmarking, reputation (decomposed + contextual).
9. **Finance** — finance & payment, internal ledger, marketplace accounting, refund/credit/
   compensation policy, tax & invoicing, provider/client economic intelligence.
10. **Knowledge & Intelligence** — all graphs, industry & technology graph, data lineage/
    provenance, marketplace intelligence & control tower, analytics.
11. **AI Platform** — AI Work Brain, control/knowledge planes, model registry, agent registry,
    AI data provenance, agent evaluation & observability, RAG governance.
12. **Enterprise** — enterprise workforce OS, vendor intelligence, procurement, secure data
    room, SSO/SCIM.
13. **Growth & CRM** — onboarding, personalization, recommendation, lifecycle/CRM, customer
    success, experimentation, demand generation.
14. **Platform Operations** — policy/admin, moderation, compliance/KYC, audit & case
    management, config/feature flags, localization, secrets, environment/sandbox, operating model.

## Physical stack

```
                         ┌───────────────────────────────────────────────┐
  Browser (USAM app) ──► │  Frontend: TanStack Start + React 19 (existing) │
                         └───────────────────────────────────────────────┘
                                        │  HTTPS  /api/v1/*
                                        ▼
                         ┌───────────────────────────────────────────────┐
                         │  Reverse proxy / TLS / WAF / CDN                │
                         └───────────────────────────────────────────────┘
                                        ▼
   ┌──────────────────────────── Django modular monolith ───────────────────────────┐
   │  DRF API layer → auth → policy → validation → application services → domain      │
   │  logic → repositories → PostgreSQL                                              │
   │            │ transactional outbox                                               │
   │            ▼                                                                     │
   │  Celery workers (web / worker / beat scheduler)  ── Redis (broker + cache + locks)│
   └──────────────────────────────────────────────────────────────────────────────────┘
        │                 │                 │                 │                 │
        ▼                 ▼                 ▼                 ▼                 ▼
   PostgreSQL         OpenSearch        S3-compatible     Payment/AI/Email    Observability
   (source of        (lexical+vector    object storage    external providers  OTel+Prometheus
    truth, ledger)    search index)     (files/data room) (adapters, later)   +Grafana+Sentry
```

### Stack decisions (see `01` for rationale)

| Concern | Choice | Notes |
|--------|--------|-------|
| API framework | Django + DRF | Modular monolith |
| DB | PostgreSQL | Source of truth; decimal money; multi-tenant via `tenant_id`/`organization_id`/`workspace_id` |
| Async / jobs / schedule | Celery + Celery Beat | Redis broker |
| Cache / locks / rate-limit | Redis | Never source of truth |
| Search + vector | OpenSearch | Derived, rebuildable from DB |
| Object storage | S3-compatible | Signed URLs, private by default |
| Observability | OpenTelemetry + Prometheus + Grafana + Sentry | Structured JSON logs, request IDs |
| Identity | Django auth + **django-allauth** (register/verify/reset/Google OAuth) + **DRF SimpleJWT** (access 15m / refresh 7d) | Keycloak **not** adopted |
| AuthZ | App-layer policy engine (RBAC+ABAC) | OpenFGA only if relationship-graph authz needed later |
| Admin UI | **django-unfold** (teal-themed, not purple) | register models with Unfold `ModelAdmin`; `ADMIN_URL` via env |
| API docs | **drf-spectacular** (`/api/docs/` Swagger, `/api/redoc/`) | generated from real impl |
| List ergonomics | **django-filter** + DRF `OrderingFilter` + `PageNumberPagination` | on all list endpoints |
| Envelope | custom DRF **renderer** + custom **exception handler** | `{success,data,message,errors}` |
| Base model | `TimeStampedModel` + public **UUIDField** everywhere | + `is_deleted/deleted_at` where soft delete applies |
| CORS / static / env | **django-cors-headers** / **WhiteNoise** / **python-decouple** | CORS whitelist via env |
| Durable workflows | Celery first | Temporal only if durability needs exceed Celery |
| Payments | `PaymentProviderInterface` + adapters | Provider selected at deploy time |
| AI | Model Gateway + adapters (OpenAI/Bedrock/Anthropic) | Wired after core |
| Settings/deps/tests | settings split base/dev/prod/test · `requirements/` split · `pytest.ini` · `setup.cfg` (flake8/isort/black) · `.env.example` | from bootstrap file `18` |
| First deploy | EC2 + Nginx + Gunicorn + systemd + Certbot (staging) | production = RDS + managed Redis + S3 + scaled workers (`12`) |

## Cross-cutting invariants (apply to every domain)

- Multi-tenant isolation enforced server-side (never trust client tenant IDs).
- Event-driven: state changes emit domain events via transactional outbox; consumers idempotent.
- Financial: immutable double-entry ledger; decimal/minor units; no floats; idempotent money ops.
- Versioning: services, packages, solutions, scopes, contracts, deliverables, team compositions,
  rankings, AI models/agents/prompts, pricing, outcome definitions — historical facts immutable.
- Auditability: every sensitive action (auth, financial, contract, admin, AI) → append-only audit.
- Definition of Done: domain + persistence + authz + validation + API + events + audit + tests +
  observability + frontend wiring + admin control + security + failure handling.
