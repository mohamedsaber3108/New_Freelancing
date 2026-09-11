# 06 — API Contract Plan

The API expresses **business capabilities**, not database tables. State changes are **commands**,
not arbitrary status PATCHes. It must satisfy the contract the existing frontend already speaks.

## Envelope & pagination (already used by the frontend — do not change)

```jsonc
// success
{ "success": true, "data": {}, "message": "OK", "errors": null }
// error
{ "success": false, "data": null, "message": "Human readable",
  "errors": { "field": ["..."] }, "request_id": "…", "timestamp": "…" }
// list
{ "count": 100, "next": "url|null", "previous": "url|null", "results": [] }
```

- Versioned base path: `/api/v1/…`. Frontend `API_BASE_URL` becomes `${VITE_API_URL}/api/v1`.
- Stable machine-readable error codes: `VALIDATION_ERROR`, `AUTHENTICATION_REQUIRED`,
  `AUTHORIZATION_DENIED`, `RESOURCE_NOT_FOUND`, `CONFLICT`, `INVALID_STATE`, `RATE_LIMITED`,
  `IDEMPOTENCY_CONFLICT`, `PAYMENT_ERROR`, `INTEGRATION_ERROR`, `AI_PERMISSION_REQUIRED`,
  `AI_EXECUTION_ERROR`, `INTERNAL_ERROR`.
- HTTP status discipline: 401 unauthenticated, 403 unauthorized, 404 not-visible, 409
  concurrency/state, 422 semantically invalid, 429 rate limited, 202 async accepted.

## Layering

```
HTTP/DRF → authentication → authorization/policy → validation(DTO) → application service →
domain logic → repository → DB → transactional outbox → async consumers
```

Controllers/viewsets stay thin. Never expose ORM models directly — use request/response DTOs
(serializers). Domain model ≠ API DTO.

## Command endpoints (never `PATCH {status}`)

Examples (full list generated in `backend/docs/api/API_CONTRACT_MATRIX.md`):
`POST /engagements/:id/accept|fund|start|pause|resume|complete|cancel|dispute`,
`POST /milestones/:id/submit|accept|reject`,
`POST /deliverables/:id/submit|review|accept|request-revision`,
`POST /outcomes/:id/verify`, `POST /quotes/:id/accept|reject`,
`POST /change-orders/:id/approve|reject`, `POST /contracts/:id/sign`,
`POST /payments/create|:id/confirm`, `POST /refunds`, `POST /payouts/:id/release`,
`POST /disputes/:id/evidence|respond|escalate|resolve`.

## Cross-cutting

- **Idempotency-Key** required for payments, payouts, refunds, engagement commands, change-order
  approvals, contract signing, webhook processing.
- **Concurrency:** optimistic locking / version fields / row locks / unique constraints for
  double-booking, double-payment, duplicate approval, duplicate milestone acceptance.
- **Tenant isolation:** derive tenant/workspace from authenticated identity, server-side. If the
  client sends an org/workspace id, validate it against memberships.
- **Command → event:** every state-changing command mutates DB + writes an outbox event in the
  same transaction. See `07`.
- **Async:** long AI/search/report ops return `202` + `operation_id`; poll `GET /operations/:id`.
- **OpenAPI** generated from the real implementation (drf-spectacular). No fictional docs.
- **Internal vs public APIs** separated (public / authenticated-user / org / enterprise / admin /
  internal-service / webhook). Ledger writes are never exposed to normal clients.

## Frontend ↔ Backend contract map (the connection guarantee)

The frontend `src/services/index.ts` already defines the exact call surface. The backend must
implement matching endpoints. Representative mapping (full matrix in `15_FEATURE_MATRIX.md` and
`backend/docs/audit/frontend-backend-contract.md`):

| FE service method | Backend endpoint (v1) | Notes |
|---|---|---|
| `authService.login/register/refresh/...` | `POST /auth/login|register|refresh|verify-email|forgot-password|reset-password` | returns `Session` |
| `sessionService.me` | `GET /me` (FE calls `/session` → alias or update FE path) | ⚠️ minor path reconcile |
| `talentService.list/detail/reviews/proofOfWork` | `GET /providers`, `/providers/:id`, `/reviews`, `/proof-of-work` | |
| `catalogService.services/solutions/teams/skills` | `GET /services`, `/solutions`, `/teams`, `/skills` | |
| `discoveryService.search/item` | `POST /discovery/search`, `GET /discovery/:id` | |
| `engagementService.analyze/reply/route/blueprint/matches/interview/proposal/quote/contract/checkout/fund` | `POST /engagement/*` (map to `/discovery`, `/matching`, `/quotes`, `/engagements/*` command endpoints) | ⚠️ FE uses a `/engagement/*` façade; backend can expose these as a BFF-style orchestration group or map 1:1 |
| `freelancerService.*` (full OS) | `GET/POST /freelancer/*` | large surface |
| `orgService.*` (business/enterprise) | `GET/POST /org/*`, `/organizations/*` | |
| `platformService.*` (messages/notifications/finance/calendar/docs/trust/support/settings) | `GET/POST /platform/*` → real domain endpoints | |

### Contract reconciliation actions
- **R1:** Align a few FE paths (`/session` vs `/me`, the `/engagement/*` façade vs granular
  domain endpoints). Decision: backend provides both a granular domain API **and** the
  `/engagement/*` orchestration group the FE journey uses (thin BFF), so the FE need not change.
- **R2:** Widen `Money.currency` FE type to ISO string fed by `/config/currencies` (see `01` C-13).
- **R3:** Keep envelope/pagination identical → zero FE transport changes.
- **R4:** Add auth token attach + refresh-rotation to the FE `api-client` when flipping to real
  API (see `11`).

## Deliverables (backend repo)

`backend/docs/api/`: `API_OVERVIEW.md`, `API_CONTRACT_MATRIX.md`, `DOMAIN_COMMANDS.md`,
`EVENT_CONTRACTS.md`, `AUTHORIZATION_MATRIX.md`, `ERROR_CATALOG.md`, `VERSIONING.md`,
`OPENAPI` (generated), `frontend-backend-contract.md`.
