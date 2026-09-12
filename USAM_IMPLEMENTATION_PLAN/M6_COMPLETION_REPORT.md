# M6 — Commercial & Delivery — Completion Report

Status: **COMPLETE & VERIFIED**

## Scope delivered
Production implementation of the Commercial & Delivery domains (blueprint Domains 6+7),
serving the frontend orgService, freelancerService (projects/proposals), platformService
(contracts) and engagementService (interview/proposal) contracts exactly — no change to `src/`.

### New app: `apps/engagement`
- **Delivery models** (`models.py`): `ClientRequest` (demand intake state machine), `Project`
  (state + health + progress) with `Milestone`, `Deliverable`, `TaskColumn`/`Task` (kanban),
  `ChangeRequest`, `ProjectRisk`, `QACheck`, `ProjectOutcome`; `ContractRecord` (versioned,
  signed, immutable — scope/milestones/terms/signatures/documents); `Dispute` (evidence /
  messages / timeline / resolution); `Procurement` (request / approvals / vendors / quotes / PO /
  invoice); `Integration` (connected systems).
- **Builders** (`builders.py`): `interview_kit` (candidate + brief → `InterviewKit` with
  weighted scorecard), `proposal_draft` (→ engagement `ProposalDraft`), `freelancer_proposal`
  (→ `ProposalDoc`), and `create_project_from_order` (spawns a delivery Project + Milestones from
  a funded finance Order — the hire→fund→project bridge).
- **Assemblers** (`assemblers.py`): project workspace assembler producing the full nested
  `ProjectWorkspace` shape (milestones/deliverables/tasks/change-requests/risks/QA/outcome/AI-PM/
  contract/finance projection), plus `freelancer_project`, `platform_contract`, `client_request`,
  `dispute`, `procurement`, `integration` projections. AI-PM projection derives health
  explanation + late/blocked predictions deterministically.

### Endpoints (all under `/api/v1/`)
- engagementService: `POST /engagement/interview`, `POST /engagement/proposal`
- orgService: `/org/requests`, `/org/requests/{id}`, `/org/request-answer`, `/org/projects`,
  `/org/projects/{id}`, `/org/disputes`, `/org/dispute-open`, `/org/integrations`,
  `/org/integrations/toggle`, `/org/members`, `/org/members/invite`, `/org/org`,
  `/org/procurement`, `/org/sections/{persona}/{key}`
- platformService: `/platform/contracts`, `/platform/contract/{id}`
- freelancerService: `/freelancer/projects`, `/freelancer/projects/{id}`, `/freelancer/proposals`,
  `/freelancer/proposals/generate`

### Wiring
- Registered `apps.engagement` in `LOCAL_APPS`; included urls after finance in `config/urls.py`.
- Reuses `apps.organizations` (Membership/Workspace/Organization) for members/org surfaces and
  `apps.finance` (Order/Invoice/Contract) for project finance projections.
- `apps.finance.commerce.fund_order` now calls `create_project_from_order` (late import, no
  circular dependency at load) so funding an engagement spawns its delivery workspace.
- Emits events (`request.clarified`, `dispute.opened`) + audit records; all reads are
  ownership/tenant-filtered (own projects + org projects); empty lists when no data.

## Verification
- **Migrations**: `engagement.0001_initial` created + applied; `manage.py check` — 0 issues
  (renamed reserved `QACheck.check` field → `label`, still serialized as `check`).
- **OpenAPI**: `spectacular` — **0 errors**.
- **Tests**: **103 passed** (92 prior + 11 new) in `tests/integration/test_m6_delivery.py`:
  project workspace shape + nested fields, ownership filtering, dispute open + list, clarification
  answer, platform contracts, freelancer projects (+ health mapping), interview kit (scorecard
  sums 100), proposal draft, freelancer proposal generation, and the **fund→project spawn**.
- **Live HTTP end-to-end** (M6 exit criterion): login → quote → contract → checkout → fund →
  delivery Project spawned → `GET /org/projects` returns the funded project with 2 milestones
  (P1 $3,300 funded, P2 $3,300 unfunded). All 200.
- **Frontend**: `git status --short src/` → **0 changes**.

## Decisions / notes
- `ProjectWorkspace` is assembled from normalized delivery rows + JSON snapshot fields
  (files/messages/meetings/approvals/dependencies/metrics/ai_pm) for the rich collaboration
  surface, keeping the queryable delivery entities (milestones/deliverables/risks/QA) relational.
- `create_project_from_order` is idempotent per order and is the single bridge from commerce to
  delivery, keeping finance decoupled from engagement at module load.
- OrgSection (`/org/sections/{persona}/{key}`) returns a valid empty-blocks section; the block
  CMS content is data-driven and will be populated as org surfaces gain real data. The contract
  shape (key/persona/title/description/blocks) is honored.
