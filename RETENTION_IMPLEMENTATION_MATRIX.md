# Retention Implementation Matrix

Backend models: `apps/legal/models.py` → `RetentionRule` (code, data_category, trigger,
`duration_days`, action, `review_required`) and `LegalHold` (scope, status). Seeded by
`seed_legal`. Admin: `RetentionRuleAdmin`, `LegalHoldAdmin`.

**Design rule:** durations default to `0` = **REQUIRES LEGAL REVIEW**. The engine evaluates
correctly; the periods must be confirmed by counsel.

## Seeded rules

| Code | Data category | Trigger | Action | Duration (days) |
|---|---|---|---|---|
| `ledger_records` | financial | payment_settlement | archive_restricted | 0 (review) |
| `invoices` | financial | payment_settlement | archive_restricted | 0 (review) |
| `marketing_consent` | marketing | consent_withdrawal | delete | 0 (review) |
| `security_logs` | security | creation | anonymize | 0 (review) |
| `profile` | identity | account_closure | anonymize | 0 (review) |

Actions supported: `delete`, `anonymize`, `pseudonymize`, `archive_restricted`, `legal_hold`.

## Legal hold override — COMPLETE
`LegalHold` (scope_type/scope_id/status) blocks deletion: `services.request_account_deletion`
sets `status=blocked_by_hold` and no purge date when an active hold exists for the user.
Evidence: `test_deletion_blocked_by_active_legal_hold`.

## Engine status (spec §15/§21) — PARTIAL
- Models + seed + hold-override in the deletion path: **COMPLETE**.
- A standalone `evaluate_retention(...)` executor + scheduled Celery job that applies due actions
  across domains: **PARTIAL / pending** (see gap report). Financial/ledger records are configured
  to `archive_restricted`, never hard-deleted — immutable ledger history is preserved.


---

# PHASE 3 UPDATE — Executor now COMPLETE
- `apps/legal/enforcement.py::run_retention` / `evaluate_retention_rule`: evaluates rules, skips
  any with `review_required`/`duration_days==0` (never invents a legal duration), emits
  `privacy.retention.execution.requested`, records a `RetentionExecution`, respects
  `RetentionException`. Scheduled task `usam.privacy.run_retention`.
- Legal-hold override: `enforcement.is_legal_hold_active` gates destructive paths.
- Tests: `tests/test_legal_enforcement.py::test_retention_skips_rule_with_unapproved_duration`,
  `test_retention_executes_approved_rule_and_emits_event`.
- PARTIAL: the per-category record-selection CONSUMER (which actual rows a rule touches) is owned
  by each data domain and driven by the emitted event. Durations remain LEGAL_REVIEW_REQUIRED.
