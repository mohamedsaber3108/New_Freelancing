# 17 — Deliverables Index (Spec → Where It Lives)

Maps each source document and the operational deliverables it requests to (a) the strategic plan
file here and (b) the operational doc/code artifact to be produced inside the backend repo.

## Source file → canonical milestone → plan file

| Source file (freelancing/) | Topic | Canonical milestone | Plan file |
|---|---|---|---|
| `Freelancer_..._Blueprint_v4.docx` | Master product blueprint | all | `00`,`02`,`04` |
| `01_BACKEND_DOMAIN_ARCHITECTURE.md` | Domains & service boundaries | M0–M1 | `02`,`04` |
| `02_ALL_ENGINES_AND_FEATURES.md` | Engine inventory | all | `04`,`15` |
| `03 — DATA MODEL & DATABASE...` | Data model | M0→ | `05` |
| `04 — API Architecture & Contracts` | API | M0→ | `06` |
| `05_EVENT_BUS_ASYNC_WORKFLOW...` | Events/workflows | M0→ | `07` |
| `06.md` | Security/IAM/authz/tenancy | M1 | `08` |
| `07.md` | Search/discovery/matching/graphs | M4 | `10` |
| `08.md` | AI infra/agents/Dalel/RAG | M9 | `10` |
| `Front notes.md` | Frontend/UX/onboarding | continuous | `11` |
| `PHASE 09.md` | Finance/ledger/payments | M5, M8 | `09` |
| `PROMPT 10 — SUBSCRIPTIONS...` | Subscriptions/retainers | M8 | `09` |
| `PHASE 11— OBSERVABILITY...` | Observability/SRE/DevOps | continuous | `12` |
| `Phase 12— Observability...` | Observability (Django-specific) | continuous | `12` |
| `prompt 13 — TESTING QA...` | Testing/QA/resilience | continuous | `13` |
| `Phase 14, the last pass...` | Final backend impl + gap audit | after each M | `13`,`16` |
| `back1 .md` | Master audit + OSS + admin + status legend | all | `01`,`02`,`04`,`16` |
| `promt-backend (3).md` | Reusable Django MVP scaffold (tooling good, MVP scope rejected) | M0–M1 | `01` C-15..C-19, `02` stack, `18` |

## Operational deliverables the specs require (produced inside `backend/` when it exists)

- **Backend architecture:** `backend/docs/01_DOMAIN_MAP.md`, `02_SERVICE_BOUNDARIES.md`,
  `03_DEPENDENCY_GRAPH.md`, `04_STATE_MACHINES.md`, `05_AUTHORIZATION_MATRIX.md`,
  `06_EVENT_CATALOG.md`, `07_BACKEND_GAP_ANALYSIS.md`, `08_BACKEND_IMPLEMENTATION_PLAN.md`.
- **Engines:** `ENGINE_STATUS.md`, `COMPLETE_FEATURE_MATRIX.md`, `ENGINE_GAP_REPORT.md`,
  `ENGINE_DEPENDENCY_GRAPH.md`, `API/EVENT/DB/ADMIN/FRONTEND_ENGINE_MATRIX.md`,
  `FAILURE_PATH_MATRIX.md`, `IMPLEMENTATION_PRIORITY.md`.
- **Database:** `backend/docs/database/` (ERD, TABLE_CATALOG, RELATIONSHIP_MATRIX,
  INDEX_STRATEGY, TENANCY_MODEL, FINANCIAL/EVENT/AI data models, DATA_SECURITY_CLASSIFICATION,
  DATA_RETENTION, MIGRATION_STRATEGY).
- **API:** `backend/docs/api/` (API_OVERVIEW, API_CONTRACT_MATRIX, DOMAIN_COMMANDS,
  EVENT_CONTRACTS, AUTHORIZATION_MATRIX, ERROR_CATALOG, VERSIONING, OpenAPI, frontend-backend-
  contract).
- **Events/async:** `EVENT_REGISTRY.md`, `EVENT_DEPENDENCY_GRAPH.md`, `WORKFLOW_CATALOG.md`,
  `WORKFLOW_STATE_MACHINES.md`, `EVENT_SCHEMA_CATALOG.md`, `ASYNC_IDEMPOTENCY_MATRIX.md`,
  `ASYNC_FAILURE_MATRIX.md`, `RETRY_POLICY.md`, `DLQ_AND_REPLAY.md`, `ASYNC_OBSERVABILITY.md`.
- **Security:** `SECURITY_THREAT_MODEL.md`, `PERMISSION_MATRIX.md`, `TENANT_ISOLATION_MATRIX.md`,
  `SECURITY_EVENT_MATRIX.md`, `AGENT_PERMISSION_MATRIX.md`.
- **Subscriptions:** `backend/docs/subscriptions/10-*.md` (audit, gap, data model, state
  machines, api contract, frontend map, admin spec, recurring jobs, testing, implementation).
- **Infrastructure:** `backend/docs/infrastructure/` (production architecture, env config,
  observability, logging, metrics, tracing, alerting, celery ops, DB ops, backup/restore, DR,
  deployment, rollback, security ops, incident response, production readiness).
- **Testing:** `backend/docs/testing/` (TEST_STRATEGY, TEST_MATRIX, STATE_MACHINE_TESTS,
  SECURITY/PERFORMANCE/RESILIENCE_TEST_PLAN, DISASTER_RECOVERY_TEST, PRODUCTION_READINESS_
  CHECKLIST, KNOWN_FAILURES) + `docs/audit/PHASE_AUDIT.json`.
- **Final audit:** `backend/docs/audit/` (final-backend-audit, feature-matrix, api-inventory,
  frontend-backend-contract, security-readiness, production-readiness, implementation-plan) +
  `docs/architecture/system-map.md` + `docs/audit/decisions.md` + release-blocker matrix.

## Frontend deliverables (in the existing repo)
- Replace `README.md`; neutralize Lovable residue; add real API transport + env; add FE test
  suite (Vitest/RTL/Playwright); contract tests against backend OpenAPI. (See `11`.)

## Status legend used throughout (from `back1`)
✅ complete · 🟢 production-ready · 🟡 partial · 🟠 needs refactor · 🔴 incorrect · ⚠️ frontend-
only / ⚠️ backend-only · ❌ missing · 🗑️ remove · 🔗 integration required · 🔒 security blocker ·
💰 finance blocker.
