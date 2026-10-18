# Legal / Privacy / Finance — Test & E2E Report

## Automated backend tests — EXECUTED, PASSING
Command: `pytest` (settings `config.settings.test`), run in this environment.

**Result: 179 passed, 0 failed** (full suite, including 23 new tests). `flake8` clean,
`black --check`/`isort` clean, `manage.py makemigrations --check` → no drift,
`manage.py check` clean.

### New legal tests — `backend/tests/test_legal.py` (14)
- Policy: `test_publish_sets_hash_and_published_state`,
  `test_publishing_new_version_supersedes_previous`,
  `test_acceptance_recorded_and_idempotent`,
  `test_acceptance_api_rejects_non_current_version`, `test_acceptance_api_records_current`
- Consent: `test_consent_grant_then_withdraw_preserves_record`,
  `test_user_cannot_read_another_users_consents` (cross-user isolation)
- Cookies: `test_cookie_defaults_all_optional_off`,
  `test_cookie_update_persists_and_mirrors_consent`
- Jurisdiction: `test_jurisdiction_deadline_resolution`
- Privacy requests: `test_privacy_request_is_owner_scoped` (cross-user 404),
  `test_privacy_request_deadline_from_jurisdiction`
- Deletion: `test_deletion_blocked_by_active_legal_hold`,
  `test_deletion_without_hold_enters_grace_period`

### New finance tests — `backend/tests/test_finance_governance.py` (9)
- Currency: `test_base_currency_is_egp`, `test_new_money_fields_default_to_egp`
- Refund: `test_refund_uses_policy_version_stored_on_case`,
  `test_refund_execution_is_idempotent_and_balances_ledger`
- Chargeback: `test_chargeback_illegal_transition_rejected`,
  `test_chargeback_lost_posts_compensating_ledger_entry`
- FX: `test_fx_conversion_preserves_source_amount_and_currency`,
  `test_fx_expired_quote_rejected`
- Webhook: `test_webhook_ingest_is_idempotent`

## Frontend — BUILD/TYPE CHECKED (not browser-run)
- `tsc --noEmit`: pass. `vite build` (node-server preset): pass.

## Browser E2E (spec §37/§41, prompt §41) — NOT EXECUTED
The following were **not** run in a real browser in this environment and remain to be validated
before any production sign-off. I am NOT reporting them as "verified":
- Cookie first-visit banner; Accept optional / Reject optional / Manage; withdraw; persistence;
  Arabic/RTL; mobile; light/dark.
- Signup: Terms unchecked by default; marketing unchecked; acceptance recorded on the backend
  (the POST path exists and the backend acceptance API is unit/integration-tested, but the full
  browser signup → server row round-trip was not click-tested).
- Privacy Center: cookie settings reopen; marketing toggle → server; privacy request create.
- Legal routes: no dead links (route tree verified at build; not click-tested).
- Checkout: payment/refund notices render.

## Honest distinction
- **Verified by automated tests + build**: backend policy/consent/cookie/marketing/jurisdiction/
  privacy-request/deletion logic; finance refund/chargeback/FX/webhook/currency logic; frontend
  compiles and builds.
- **Not verified**: live browser behavior, live HTTPS, real payment/FX/KYC provider round-trips,
  cross-domain export/deletion execution.


---

# PHASE 3 UPDATE

## Automated backend tests — EXECUTED, PASSING
`pytest` → **213 passed, 0 failed** (+34 this phase). flake8 clean, black --check clean, isort
clean, `manage.py check` clean, `makemigrations --check` no drift. Frontend `tsc` + `vite build` pass.

New test files this phase:
- `tests/test_legal_enforcement.py` (15): export execution/idempotency/no-secrets/owner-only/
  expiry/audit; deletion orchestration + hold-block + per-domain events; retention executor +
  legal-hold helper.
- `tests/test_legal_governance.py` (8): processor activation gates; transfer-blocks-processor;
  breach state machine + jurisdiction-derived deadlines + review-required-when-unset; full
  breach lifecycle.
- `tests/test_finance_governance_api.py` (11): refund API (owner create, finance-gated
  approve/execute, no raw PATCH); chargeback API (gated + validated); deterministic mock provider
  (success/fail/refund-fail/webhook-sig); webhook idempotency; reconciliation mismatch detection +
  no-ledger-mutation.

## Browser E2E (prompt §35) — NOT EXECUTED in this environment (honest)
I do **not** have a browser-automation tool in this environment, and the live app runs on the
remote EC2 host. I did not run the browser flows and I am **not** reporting them as verified.

**Runbook to execute them** (manual or Playwright/Cypress against a running instance with
`VITE_USE_REAL_API=true` pointed at the Django backend):
- A. Cookies: fresh browser → banner → Reject optional → reload persists; Manage → Analytics on /
  Marketing off → save; withdraw analytics.
- B. Signup: Terms unchecked by default; marketing unchecked; cannot submit without Terms; backend
  `PolicyAcceptance` row created (verify `GET /api/v1/legal/acceptances`).
- C. Auth sync: anonymous cookie choice → login → `reconcileConsentOnAuth` merge; verify
  `GET /api/v1/privacy/cookie-preferences`.
- D. Privacy Center: read/update prefs; create privacy request; request history; export (then
  `GET /privacy/export/{id}/download`); deletion request.
- E. Legal: all `/legal/*` routes; current versions from `GET /legal/documents/{type}/current`;
  no dead links; reacceptance interstitial if the test flag is set.
- F. Checkout: payment/refund notice links; EGP default; "escrow" wording per
  `ESCROW_TERMINOLOGY_AUDIT.md` decision.
- G. RTL: Arabic + mobile viewport + light/dark.

## Accessibility (prompt §37) — NOT EXECUTED here
Same tooling limitation. The cookie dialog uses Radix `Dialog` (focus trap + Escape + ARIA) and
semantic buttons/labels/switches; verify with a screen reader + keyboard-only pass during the
browser E2E run above.
