# Legal / Privacy / Finance — Backend Implementation Status (Phase 2)

Authoritative backend built behind the Phase-1 frontend slice. House conventions reused:
`BaseModel`, `apps.core.audit.record`, `apps.core.events.emit` (outbox), envelope renderer,
DRF `APIView` + `extend_schema`, platform permission catalog.

**Verification (this environment):**
- Backend: `pytest` → **179 passed, 0 failed** (23 new). `flake8` clean. `makemigrations --check` → **no drift**. `manage.py check` clean.
- Frontend: `tsc --noEmit` clean; `vite build` (node-server) passes.
- NOT done: live-browser E2E (see `LEGAL_PRIVACY_E2E_TEST_REPORT.md`); real payment/FX/KYC provider calls (external, BLOCKED).

Legend: **COMPLETE** (model+migration+service+API+authz+audit+event+tests where applicable) ·
**PARTIAL** · **EXTERNAL BLOCKER** · **REQUIRES LEGAL REVIEW**.

---

## P0 — Foundations

| Capability | Status | Evidence |
|---|---|---|
| Policy document + version engine (immutable, lifecycle, supersede) | **COMPLETE** | `apps/legal/models.py` `PolicyDocument`/`PolicyVersion`/`PolicyLifecycle`; `services.publish_policy_version`; migration `legal/0001_initial`; `GET /api/v1/legal/documents*`; event `legal.policy.published`; tests `test_publish_*`, `test_publishing_new_version_supersedes_previous` |
| Policy acceptance (authoritative, server-validated) | **COMPLETE** | `PolicyAcceptance` (unique user+version); `services.record_acceptance`; `POST /api/v1/legal/acceptances` (rejects stale version 409); event `legal.policy.accepted`; tests `test_acceptance_recorded_and_idempotent`, `test_acceptance_api_rejects_non_current_version` |
| Consent engine (per-purpose, grant/withdraw, history) | **COMPLETE** | `ConsentPurpose`/`ConsentRecord`/`ConsentStatus`; `services.set_consent`/`withdraw_consent`; `GET /privacy/consents`, `POST /privacy/consents/{purpose}/grant|withdraw`; events `legal.consent.granted|denied|withdrawn`; tests `test_consent_grant_then_withdraw_preserves_record`, `test_user_cannot_read_another_users_consents` |
| Cookie preferences (server-side, mirrors consent) | **COMPLETE** | `CookiePreference`; `services.save_cookie_preferences`; `GET/PUT /privacy/cookie-preferences`; tests `test_cookie_defaults_all_optional_off`, `test_cookie_update_persists_and_mirrors_consent` |
| Marketing preferences (channels + suppression) | **COMPLETE** | `MarketingPreference` (`suppressed` flag); `services.save_marketing_preferences`; `GET/PUT /privacy/marketing-preferences` |
| Jurisdiction rule engine (configurable, no hardcoded law) | **COMPLETE** (values **REQUIRES LEGAL REVIEW**) | `Jurisdiction`/`JurisdictionRuleSet`; `services.active_rule_set`/`privacy_deadline_for`; seed `seed_legal` (EG/SA, deadlines=0=review); test `test_jurisdiction_deadline_resolution` |
| Authorization (explicit perms, not is_staff=all) | **COMPLETE** | `apps/legal/permissions.py` `IsLegalPolicyAdmin`/`IsPrivacyAdmin`/`IsFinancePolicyAdmin` from `permissions_catalog`; ownership scoping in views |
| Audit + events | **COMPLETE** | `audit.record(...)` + `events.emit(...)` in every state-changing service |

## P1 — Privacy requests / export / deletion

| Capability | Status | Evidence |
|---|---|---|
| Privacy request engine (10 types, 10 states, owner-scoped) | **COMPLETE** (fulfillment execution **PARTIAL** — see note) | `PrivacyRequest`; `services.create_privacy_request` (jurisdiction deadline + legal-hold flag); `POST/GET /privacy/requests`, `GET /privacy/requests/{id}`; event `privacy.request.created`; tests `test_privacy_request_is_owner_scoped`, `test_privacy_request_deadline_from_jurisdiction` |
| Data export request (async job record + expiry) | **COMPLETE** (artifact packaging **PARTIAL**) | `DataExportRequest` (status + `expires_at` + `file_ref`); `services.request_data_export`; `POST/GET /privacy/export`; event `privacy.export.requested` |
| Account deletion workflow (not a row delete; hold-aware) | **COMPLETE** (cross-domain erasure job **PARTIAL**) | `AccountDeletionRequest` (grace period, hold block); `services.request_account_deletion`/`cancel_account_deletion`; `POST/GET /account/deletion-request`, `/cancel`; event `privacy.deletion.requested`; tests `test_deletion_blocked_by_active_legal_hold`, `test_deletion_without_hold_enters_grace_period` |
| Retention engine (rules + eligibility + hold override) | **PARTIAL** | `RetentionRule`, `LegalHold` models + seed; eligibility consulted in deletion flow via active-hold check. A standalone `evaluate_retention(...)` executor + scheduled job is not yet wired (see gap). |
| Legal hold | **COMPLETE** | `LegalHold` (scope/status); blocks deletion in `request_account_deletion`; test `test_deletion_blocked_by_active_legal_hold` |

> **Fulfillment note (honest):** request/export/deletion are real workflow records with correct
> state + authorization + audit + events. The *actual cross-domain data discovery / erasure /
> export packaging* is PARTIAL: it requires traversal across every domain's data and the
> repository's storage abstraction, which is a larger task tracked in the gap report. No feature
> is left as a bare `TODO`; each has a working request lifecycle.

## P2 — Processor / transfer / breach / authorization registries

| Capability | Status | Evidence |
|---|---|---|
| Processor registry (review-gated activation) | **PARTIAL** | `Processor` model with full review-state machine fields + admin; service-level `activate` guard + API not yet exposed (models + admin + seed path exist). |
| Data transfer register | **PARTIAL** | `DataTransfer` model + admin; approval-gate service pending. |
| Regulatory authorization registry | **PARTIAL** | `RegulatoryAuthorization` model + admin; references intentionally unset (**REQUIRES LEGAL REVIEW**). |
| Breach workflow | **PARTIAL** | `BreachIncident` model + admin + jurisdiction-clock fields; transition service pending; deadline source = `JurisdictionRuleSet`. |

## P3 — Finance internal domains

| Capability | Status | Evidence |
|---|---|---|
| Base currency = EGP (backend) | **COMPLETE** | `settings.BASE_CURRENCY="EGP"`; `finance/models.base_currency()`; 11 Money fields default to it; migration `finance/0002`; test `test_base_currency_is_egp`, `test_new_money_fields_default_to_egp`. Historical currencies preserved (non-destructive). |
| Multi-currency readiness | **COMPLETE** | `SUPPORTED_CURRENCIES`; currency stored per-row; test `test_fx_conversion_preserves_source_amount_and_currency` |
| Refund policy versioning | **COMPLETE** | `RefundPolicy`/`RefundPolicyVersion` (immutable+hash); `governance.publish_refund_policy`; test `test_refund_uses_policy_version_stored_on_case` |
| Refund workflow + ledger posting + idempotency | **COMPLETE** | `RefundCase`/`RefundDecision`/`RefundAttempt`; `governance.evaluate_refund`/`execute_refund` (reuses `ledger.post`); events `finance.refund.completed|waiting`; tests `test_refund_execution_is_idempotent_and_balances_ledger` |
| Chargebacks (internal workflow + compensating ledger) | **COMPLETE** (inbound provider webhook **EXTERNAL BLOCKER**) | `Chargeback`/`ChargebackEvidence`/`ChargebackEvent`; `governance.transition_chargeback` (validated transitions + ledger on `lost`); tests `test_chargeback_illegal_transition_rejected`, `test_chargeback_lost_posts_compensating_ledger_entry` |
| FX foundations | **COMPLETE** (live rate feed **EXTERNAL BLOCKER**) | `ExchangeRate`/`FXQuote`/`Conversion`; `governance.create_fx_quote`/`convert`/`latest_rate`; tests `test_fx_conversion_preserves_source_amount_and_currency`, `test_fx_expired_quote_rejected` |
| Payment webhook idempotency | **COMPLETE** (live signature secret **EXTERNAL BLOCKER**) | `PaymentWebhookEvent` (unique provider+event_id); `governance.ingest_webhook`; test `test_webhook_ingest_is_idempotent` |
| Payment provider abstraction / config record | **COMPLETE** (live credentials **EXTERNAL BLOCKER**) | `PaymentProviderConfig`; existing `apps/finance/gateways.py` adapter contract (mock default) |
| KYC/KYB | **PARTIAL / REUSE** | Existing `apps/accounts` `VerificationCase`/`VerificationTier` reused; external KYC provider adapter = **EXTERNAL BLOCKER** |

---

## EXTERNAL BLOCKERS (not internal stubs)
- Live payment provider credentials (Stripe/Paymob) + webhook signing secret → `PaymentProviderConfig.credentials_present=false`, mock gateway active.
- Live FX rate feed → rates must be entered/seeded; `convert()` works on stored rates.
- External KYC/KYB provider selection.

## REQUIRES LEGAL REVIEW
- All policy document wording (`PolicyDocument.requires_legal_review=true` on 13/15).
- EG/SA privacy-request deadlines (`JurisdictionRuleSet.*_days = 0`), cross-border permit requirements, retention durations (`RetentionRule.duration_days = 0`), regulatory authorization references, DPO identity, refund-percentage business rules.

## Not claiming compliance
This is a working implementation of the internal capabilities. It is **not** a statement that USAM
is legally compliant or production-secure. Entity/provider/jurisdiction decisions remain open.


---

# PHASE 3 UPDATE — Internal gap closure

Backend suite now **213 passed / 0 failed** (+34 this phase). flake8 clean, black --check clean,
isort clean, `manage.py check` clean, `makemigrations --check` no drift. Frontend tsc + build pass.

## Newly COMPLETE
| Capability | Evidence |
|---|---|
| Data export EXECUTION | `apps/legal/enforcement.py::execute_export/download_artifact/expire_due_artifacts`, model `ExportArtifact` (migration `legal/0002`), `POST /privacy/export` + `GET /privacy/export/{id}/download`, task `usam.privacy.process_export`, events `privacy.export.generated/completed`; tests `tests/test_legal_enforcement.py` (9 export tests) |
| Account deletion ORCHESTRATION | `enforcement.orchestrate_account_deletion` + `deletion_matrix.py` (`DELETION_MATRIX`), `DELETION_DOMAIN_MATRIX.md`, task `usam.privacy.process_due_deletions`, events `privacy.deletion.domain.requested`/`privacy.deletion.completed`; tests `test_deletion_orchestration_*` |
| Retention EXECUTOR | `enforcement.run_retention/evaluate_retention_rule`, models `RetentionExecution`/`RetentionException`, task `usam.privacy.run_retention`, event `privacy.retention.execution.requested`; tests `test_retention_*` (unapproved durations disabled) |
| Legal-hold ENFORCEMENT | `enforcement.is_legal_hold_active/assert_not_held` used by deletion + retention paths; tests `test_legal_hold_helper_detects_active_hold`, `test_deletion_orchestration_blocked_by_hold` |
| Processor activation GATES | `apps/legal/governance.py::submit/approve_*_review/activate_processor/suspend/terminate`; `activate_processor` fails if reviews incomplete OR required transfer unapproved; tests `test_processor_*` |
| Data transfer WORKFLOW + transfer-blocks-processor | `governance.create_transfer/create_assessment/approve_assessment/reject_assessment`, model `TransferAssessment` (migration `legal/0003`); test `test_processor_requiring_transfer_blocked_without_approved_transfer` |
| Breach TRANSITION service | `governance.transition_breach/calculate_notification_deadlines/record_*`, model `BreachEvent`; deadlines read from `JurisdictionRuleSet` (flag `deadline_review_required` when unset); tests `test_breach_*` |
| Refund API | `apps/finance/governance_views.py` (`/api/v1/refunds` + approve/reject/execute), state only via services; tests `tests/test_finance_governance_api.py::test_refund_*` |
| Chargeback API | `ChargebacksView`/`ChargebackTransitionView` (`/api/v1/chargebacks`); tests `test_chargeback_*` |
| Mock payment provider (deterministic) | `apps/finance/gateways.py::MockGateway` (fail/failrf/failpo prefixes, verify_webhook, normalize_webhook, create_payout); tests `test_mock_gateway_*` |
| Reconciliation foundation | models `ReconciliationRun/Item/Mismatch` (migration `finance/0003`), `governance.reconcile` (no ledger mutation); tests `test_reconciliation_*` |
| Admin control tower | `apps/legal/admin.py` + `apps/finance/admin.py` register ALL legal + finance governance models (published versions read-only) |
| Legal placeholder publication guard | `apps/legal/management/commands/check_legal_config.py` (fails if mandatory fields unset) |

## Still PARTIAL (internal follow-up, NOT external blockers)
- Per-domain erasure/anonymization CONSUMERS that act on `privacy.deletion.domain.requested`
  (events emitted + auditable; each owning domain must implement its consumer).
- Export artifact storage via an external object store (currently inline JSON payload on the
  artifact row; storage abstraction swap is a config change).
- Payout bank-destination-change cooldown/notification standalone flow (step-up already gated).
- Processor/transfer/breach ADMIN **APIs** beyond Django admin (services + Django admin exist;
  dedicated DRF admin endpoints are a thin add).

## EXTERNAL_BLOCKER (unchanged)
Live payment/FX/KYC provider credentials + webhook signing + rate feed.

## LEGAL_REVIEW_REQUIRED (unchanged)
Policy wording, EG/SA deadlines/permits, retention durations, refund percentages, DPO/entity,
and the "escrow" user-facing terminology (`ESCROW_TERMINOLOGY_AUDIT.md`).
