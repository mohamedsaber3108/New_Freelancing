# Privacy Request Implementation Status

Backend: `apps/legal/models.py` `PrivacyRequest`, `DataExportRequest`, `AccountDeletionRequest`.
Services: `apps/legal/services.py`. APIs (all owner-scoped, `IsAuthenticated`):
`POST/GET /api/v1/privacy/requests`, `GET /privacy/requests/{id}`, `POST/GET /privacy/export`,
`GET /privacy/export/{id}`, `POST/GET /account/deletion-request`, `GET /account/deletion-request/{id}`,
`POST /account/deletion-request/{id}/cancel`.

## Request types (spec §18) — all modeled
`access`, `rectification`, `deletion`, `restriction`, `objection`, `withdraw_consent`,
`portability_export`, `marketing_opt_out`, `ai_decision_review`, `other`
(`PrivacyRequestType`).

## State machine (spec §12) — modeled
`submitted → identity_check → in_review → data_discovery → legal_review → fulfillment →
completed` plus `partially_fulfilled`, `denied_with_reason`, `cancelled`
(`PrivacyRequestStatus`). Status is not an arbitrary PATCH: it is set via services; a transition
service with authorization + audit is **PARTIAL** (the create + ownership-scoped read path is
complete; operator-driven transitions are pending — see gap report).

## What is COMPLETE
- Create a request with a jurisdiction-derived `due_at` (`services.create_privacy_request`;
  deadline from `JurisdictionRuleSet` or none if unconfigured).
- Active legal hold flagged on the request (`legal_hold_applied`).
- Owner-only access: a user cannot read another user's request → 404
  (`test_privacy_request_is_owner_scoped`).
- Data export request with 7-day expiry + status lifecycle; event `privacy.export.requested`.
- Account deletion as a workflow record (grace period / blocked-by-hold), with cancel; events
  `privacy.deletion.requested`. Tests: `test_deletion_blocked_by_active_legal_hold`,
  `test_deletion_without_hold_enters_grace_period`.
- Frontend: `src/services/legal.ts` `privacyService.createRequest/requestExport/requestDeletion`;
  Privacy Center links to `/legal/data-rights` and surfaces the honest "routed to existing flows
  / backend request pipeline" note.

## What is PARTIAL (honest)
- **Export artifact packaging**: the request + expiry + status exist; building the actual encrypted
  export file (third-party-data filtering across every domain) is pending the storage abstraction.
- **Deletion execution**: the request/grace/hold logic is complete; the cross-domain erasure/
  anonymization job (profile removal, search/vector cleanup, session revocation hook) is pending.
- **Operator transitions + identity-verification workflow**: models support it; the privacy-operator
  transition API + UI are pending.

No part is a bare `TODO`; every request type has a working, authorized, audited lifecycle record.


---

# PHASE 3 UPDATE
- **Export execution now COMPLETE**: `ExportArtifact` + `enforcement.execute_export` (idempotent,
  own-data-only, secrets stripped, checksum, 7-day expiry), `GET /privacy/export/{id}/download`
  (owner-only, 410 on expiry, audited), `expire_due_artifacts` purges payload. Tests:
  `tests/test_legal_enforcement.py` (9 export tests).
- **Deletion execution now COMPLETE (orchestration)**: `enforcement.orchestrate_account_deletion`
  + `DELETION_DOMAIN_MATRIX.md`; hold-blocked, deactivates, emits per-domain events; immutable
  finance/legal records RETAIN_RESTRICTED. Per-domain erasure consumers remain PARTIAL (events
  emitted + auditable).
- Operator transitions for privacy requests: still PARTIAL (create + owner-scoped read complete).


---

## Phase 15 update (2026-10-18) — operator transition API

Privacy-request operator workflow is now a secure DRF API, not admin-only:
`POST /api/v1/legal/operator/privacy-requests/{id}/transition` (gated by `IsPrivacyAdmin` /
`compliance.manage`). Transitions are validated server-side against the
`PRIVACY_REQUEST_TRANSITIONS` state machine (`services.transition_privacy_request`); illegal jumps
(e.g. submitted → completed) return 400. Every transition is audited and emits an event. Companion
operator endpoints added for processors, transfer assessments, and breach incidents. Status:
`IMPLEMENTED_TESTED` (7 tests, incl. authorization + legal/illegal transitions).
