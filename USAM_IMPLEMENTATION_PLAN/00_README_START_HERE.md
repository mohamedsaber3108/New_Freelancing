# USAM — Final Implementation Plan

> AI-powered Talent, Services, Solutions & Outcomes Platform
> Egypt → GCC → MENA → Africa → Global
> Status: **Production build plan (NOT an MVP plan)**

This folder is the single reconciled source of truth for building USAM to a complete,
production-ready state. It was produced after reading, comparing and reconciling:

- The v4 Complete Product Blueprint (`Freelancer_Talent_Platform_FINAL_..._v4.docx`, 81 sections)
- All backend architecture prompts: `01`–`08`, `back1`
- All phase/engine prompts: `PHASE 09`, `PROMPT 10`, `PHASE 11`, `Phase 12`, `prompt 13`, `Phase 14`
- The frontend master command (`Front notes.md`)
- The reusable backend scaffold prompt (`promt-backend (3).md`) — reconciled in file `18`
- The **actual existing frontend codebase** at the workspace root (`src/`)

## The one-paragraph summary

The **frontend already exists and is strong**: a TanStack Start + React 19 app, already
branded **USAM** with the Deep Teal identity, already using the exact API envelope and a
clean `services → api-client → mock-adapter` abstraction where every call maps 1:1 to a
future Django REST endpoint. **What does not exist yet is the real backend.** The core work
is: (1) build the greenfield Django/DRF platform behind the contract the frontend already
speaks, (2) flip the frontend from mock adapter to the real API without breaking anything,
(3) deepen the surfaces that are currently thin, and (4) harden everything (finance,
security, events, observability, testing) to production grade.

## How to read this folder

| File | Purpose |
|------|---------|
| `00_README_START_HERE.md` | This file. Orientation + the canonical decisions. |
| `01_RECONCILIATION_AND_DECISIONS.md` | Every conflict/inconsistency found across the specs + the resolved decision. |
| `02_TARGET_ARCHITECTURE.md` | The one canonical target architecture (5 layers, 14 domains, stack). |
| `03_CURRENT_STATE_AUDIT.md` | Evidence-based state of frontend (exists) vs backend (greenfield). |
| `04_DOMAIN_AND_ENGINE_MAP.md` | The 14 domains → engines → owning modules, with status legend. |
| `05_DATA_MODEL_PLAN.md` | Database plan: table groups, tenancy, ledger, versioning, migrations. |
| `06_API_CONTRACT_PLAN.md` | API plan: envelope, versioning, command endpoints, idempotency, the FE↔BE contract. |
| `07_EVENTS_AND_WORKFLOWS_PLAN.md` | Event bus, outbox/inbox, workflow catalog, sagas. |
| `08_SECURITY_IAM_PLAN.md` | Identity, RBAC/ABAC, multi-tenancy, agent permissions, threat model. |
| `09_FINANCE_PLAN.md` | Ledger, pricing/fee/quote/checkout, payments, payouts, subscriptions, retainers. |
| `10_DISCOVERY_MATCHING_AI_PLAN.md` | Search, discovery, matching, graphs, AI platform, Dalel. |
| `11_FRONTEND_COMPLETION_PLAN.md` | Frontend gaps, mock→real wiring, surface deepening, cleanup. |
| `12_OBSERVABILITY_SRE_DEVOPS_PLAN.md` | Logging, tracing, metrics, health, backups, CI/CD, deploy. |
| `13_TESTING_QA_RESILIENCE_PLAN.md` | Test architecture, financial/security/state-machine tests, DR. |
| `14_MASTER_EXECUTION_ROADMAP.md` | The canonical phased roadmap (M0–M9) that sequences everything above. |
| `15_FEATURE_MATRIX.md` | Every feature/engine × frontend × backend × status × action. |
| `16_GAP_REPORT_AND_BLOCKERS.md` | Prioritized gaps (P0/P1/P2/P3) + production blockers. |
| `17_DELIVERABLES_INDEX.md` | The exact doc/code deliverables each spec asked for, mapped to where they live. |
| `18_BACKEND_BOOTSTRAP_PROMPT.md` | The `promt-backend (3).md` prompt reconciled + corrected into a USAM production bootstrap prompt (use this to start the backend). |

## Canonical decisions (the short list)

These are decided here and are binding for the rest of the plan. Full rationale in `01`.

1. **Product name:** `USAM` everywhere. The cloned `README.md` ("Outcome Engine") is stale
   and will be replaced. Blueprint titles ("v2/v3/v4", "Freelancer Talent Platform") are
   historical; the shipping product is USAM.
2. **AI guide name:** `Dalel` (already in the frontend).
3. **Brand identity:** Deep Teal system (`#0A3836` anchor, Soft Sage `#BECFCF`, etc.).
   Already implemented in `src/styles.css`. The "purple vs teal" conflict is already
   resolved in code — no re-skin needed, only cleanup of stale references.
4. **Frontend stack:** Keep the existing TanStack Start app as-is. Do **not** rewrite it.
5. **Backend stack:** **Django + Django REST Framework + Celery + Redis + PostgreSQL**
   (confirmed by phases 11–14). Modular monolith, not 50–100 microservices.
6. **Search/vector:** OpenSearch. **Storage:** S3-compatible. **Observability:**
   OpenTelemetry + Prometheus + Grafana + Sentry. **Workflows:** Celery first; Temporal only
   if/when durability needs exceed Celery. **AuthZ:** app-layer policy engine first; OpenFGA
   only if relationship-graph authz becomes necessary. Keycloak is **not** adopted (Django
   auth + DRF SimpleJWT is the identity core).
7. **Sequencing:** Finance domain architecture is built **now** (ledger/pricing/fees), the
   external **payment provider** is the last external integration, the **AI provider APIs**
   come after core is stable — but AI *interfaces/registries* are built now.
8. **This is not an MVP.** Every capability is scoped to production Definition-of-Done
   (domain logic + persistence + authz + validation + API + events + audit + tests +
   observability + frontend wiring + admin control + security + failure handling).

## The product loop (never lose this)

```
PROBLEM/GOAL → AI DISCOVERY → SOLUTION ROUTER → SCOPE → PRICE → PROVIDER/TEAM
→ CONTRACT → FUNDING → EXECUTION → AI MONITORING → QA → CLIENT REVIEW → ACCEPTANCE
→ OUTCOME VERIFICATION → PROOF-OF-WORK → REPUTATION → REHIRE / RETAINER → (more data → better matching)
```

Everything in this plan exists to serve that one connected loop across the four surfaces
(Freelancer OS, Client OS, Business OS, Enterprise Workforce OS) plus the public marketplace
and the admin control tower.
