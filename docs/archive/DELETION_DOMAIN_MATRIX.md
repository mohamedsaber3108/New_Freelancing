# Account Deletion Domain Matrix

Per prompt §5. Data-driven classification of how each domain is treated on account deletion.
Source of truth: `backend/apps/legal/deletion_matrix.py` (`DELETION_MATRIX`). The orchestration
service (`apps/legal/enforcement.py::orchestrate_account_deletion`) iterates this map and emits a
per-domain deletion event (`privacy.deletion.domain.requested`) so each owning domain's consumer
performs the concrete action — the policy is NOT buried in one giant function.

## Actions
- **DELETE** — remove outright.
- **ANONYMIZE** — keep the row, strip personal identifiers.
- **DETACH** — unlink from the user; keep the (non-personal) record.
- **RETAIN_RESTRICTED** — immutable / legally-required; kept, restricted from product use.
- **BLOCK_UNTIL_RESOLVED** — deletion cannot complete while open.

## Matrix

| Domain | Action |
|---|---|
| identity | ANONYMIZE |
| account | ANONYMIZE |
| organization_memberships | DETACH |
| provider_profile | ANONYMIZE |
| portfolio | DELETE |
| saved_items | DELETE |
| sessions | DELETE |
| api_keys | DELETE |
| files | DELETE |
| search_documents | DELETE |
| recommendations | DELETE |
| reviews | ANONYMIZE |
| proof_of_work | ANONYMIZE |
| reputation | ANONYMIZE |
| projects | BLOCK_UNTIL_RESOLVED |
| tasks | ANONYMIZE |
| deliverables | ANONYMIZE |
| messages | ANONYMIZE |
| disputes | BLOCK_UNTIL_RESOLVED |
| support | ANONYMIZE |
| ai_conversations | DELETE |
| ai_memory | DELETE |
| embeddings | DELETE |
| analytics_identifiers | ANONYMIZE |
| marketing_preferences | DELETE |
| invoices | RETAIN_RESTRICTED |
| ledger | RETAIN_RESTRICTED |
| payments | RETAIN_RESTRICTED |
| payouts | BLOCK_UNTIL_RESOLVED |
| refunds | RETAIN_RESTRICTED |
| audit_records | RETAIN_RESTRICTED |
| contracts | RETAIN_RESTRICTED |

## Guarantees (tested)
- Immutable finance/legal records (ledger, invoices, payments, refunds, audit, contracts) are
  **RETAIN_RESTRICTED** — never deleted.
- Active legal hold blocks the whole workflow (`test_deletion_orchestration_blocked_by_hold`).
- Orchestration deactivates the user (not a row delete) + emits a per-domain event for each
  domain (`test_deletion_orchestration_completes_and_deactivates`,
  `test_deletion_emits_per_domain_events`).

## Status
- Orchestration + matrix + per-domain event dispatch + session revocation + deactivation:
  **COMPLETE**.
- The concrete per-domain erasure/anonymization CONSUMERS (search/recommendation/embedding/AI
  cleanup) that act on the emitted events: **PARTIAL** — the events are emitted and auditable;
  each owning domain must implement its consumer. This is internal follow-up work, not an
  external blocker. `BLOCK_UNTIL_RESOLVED` domains (open projects/disputes/payouts) must be
  resolved before completion; the obligation checks are modeled on the request.


---

## Phase 13 update (2026-10-18) — per-domain consumers now execute

The deletion matrix is no longer emit-only. `apps/legal/deletion_consumers.py` provides a
per-domain consumer registry invoked by `enforcement.orchestrate_account_deletion`:

- In-process consumers implemented: `sessions` (revoke), `marketing_preferences` (delete),
  `ai_memory` / `ai_conversations` (delete), `saved_items` (delete), `reviews` (anonymize),
  `identity` (anonymize in place). Domains without an in-process consumer degrade to a skip and
  are dispatched via the `privacy.deletion.domain.requested` event for async owners.
- **Blocking gate:** `has_open_obligations()` checks open projects / disputes / pending payouts
  before completion; a request with open obligations is parked at `checking_obligations`.
- **Idempotency + audit:** one `DeletionDomainExecution` row per (request, domain) records the
  action, status and affected count; a re-run skips `done` domains.
- **Retention preserved:** `RETAIN_RESTRICTED` finance/audit/contract domains are never deleted;
  active legal holds still block the whole run.
- **Dry-run:** `orchestrate_account_deletion(request, dry_run=True)` reports the plan with no writes.

Status: `IMPLEMENTED_TESTED` (9 tests). Not run against real production users.
