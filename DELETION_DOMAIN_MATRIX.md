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
