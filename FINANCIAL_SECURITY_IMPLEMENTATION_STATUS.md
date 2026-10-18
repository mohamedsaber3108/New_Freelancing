# Financial Security Implementation Status

Backend: `apps/finance/models.py` (governance models appended), `apps/finance/governance.py`
(services), reusing the existing double-entry ledger (`apps/finance/ledger.py`). Migration
`finance/0002`. Tests: `backend/tests/test_finance_governance.py` (9, all pass).

## Base currency = EGP — COMPLETE
- `settings.BASE_CURRENCY = "EGP"`, `SUPPORTED_CURRENCIES = EGP,SAR,AED,USD,EUR`.
- `finance/models.base_currency()` callable; 11 Money fields default to it (FeeSchedule, Wallet,
  Quote, Contract, Order, PaymentIntent, Payout, Invoice, Refund, Credit, LedgerAccount).
- **Non-destructive**: only new rows default to EGP; historical transaction currencies are
  preserved (no data-mutating migration). Evidence: `test_base_currency_is_egp`,
  `test_new_money_fields_default_to_egp`.

## Refund policy engine + workflow — COMPLETE
- `RefundPolicy` + `RefundPolicyVersion` (immutable + `content_hash`); `publish_refund_policy`.
- `RefundCase` stores the `policy_version` applicable at purchase time; `evaluate_refund` applies
  THAT version, never today's. Evidence: `test_refund_uses_policy_version_stored_on_case`.
- `execute_refund` is idempotent and posts a **balanced** compensating transaction through
  `ledger.post` (never mutates a wallet directly). Parks in `waiting_provider` when no external
  gateway is configured. Evidence: `test_refund_execution_is_idempotent_and_balances_ledger`.
- Decision outcomes: full/partial/credit/no-refund/provider-/platform-compensation.
- Refund percentage rules are PRODUCT defaults → **REQUIRES BUSINESS/LEGAL REVIEW**.

## Chargebacks — COMPLETE (internal); inbound webhook = EXTERNAL BLOCKER
- `Chargeback` + `ChargebackEvidence` + `ChargebackEvent`; `transition_chargeback` enforces the
  state machine (`received→evidence_required→responded→won|lost→reversed→closed`) and posts a
  compensating ledger entry on `lost`. Evidence: `test_chargeback_illegal_transition_rejected`,
  `test_chargeback_lost_posts_compensating_ledger_entry`.
- Kept SEPARATE from project/marketplace disputes (different domain). Inbound provider chargeback
  webhook ingestion depends on the provider → **EXTERNAL BLOCKER**.

## FX — COMPLETE (internal); live rate feed = EXTERNAL BLOCKER
- `ExchangeRate`, `FXQuote` (expiring), `Conversion` (preserves BOTH source and destination
  amount/currency). `create_fx_quote`/`convert`/`latest_rate`. Evidence:
  `test_fx_conversion_preserves_source_amount_and_currency`, `test_fx_expired_quote_rejected`.
- No market rate is fabricated; `convert` uses the quote's stored rate; expired quotes rejected.

## Payment provider + webhook security
- `PaymentProviderConfig` records which provider is configured + whether credentials/webhook are
  present (secrets NEVER stored in the row — env/secret store only).
- `PaymentWebhookEvent` is unique per `(provider, event_id)`; `ingest_webhook` is idempotent — a
  replayed event does not create a duplicate or re-apply effects. Evidence:
  `test_webhook_ingest_is_idempotent`.
- Signature verification is the gateway adapter's job BEFORE trusting a webhook; the live signing
  secret and real capture/refund calls are **EXTERNAL BLOCKER** (mock gateway active by default).
- Adapter contract: existing `apps/finance/gateways.py` (`create_payment`, refund, status,
  webhook verify) — domain services never call a provider SDK directly.

## Card data rule — architecture COMPLETE, PCI review required
- No raw PAN/CVV/PIN/track data is modeled or stored; the design stores provider tokens/references
  + brand/last4 only (consistent with `PaymentIntent`/provider adapter). Final PCI DSS posture is
  **REQUIRES PAYMENT PROVIDER / PCI REVIEW**.

## KYC/KYB — REUSE + EXTERNAL BLOCKER
- Reuses existing `apps/accounts` `VerificationCase`/`VerificationTier` (no duplicate domain).
- External KYC/KYB provider adapter → **EXTERNAL BLOCKER** until a provider is selected/approved.

## Payout destination protection — PARTIAL
- Existing security-center step-up (`permissions_catalog.STEP_UP_ACTIONS` includes `payout.manage`,
  `refund.create`). A dedicated bank-destination-change cooldown/notification flow is pending.


---

# PHASE 3 UPDATE
- **Refund API COMPLETE**: `apps/finance/governance_views.py` — `POST/GET /api/v1/refunds`,
  `/refunds/{id}` (owner or finance admin), `/approve` + `/reject` + `/execute` (finance-admin
  only; state changes only via `governance.*`, never raw PATCH). Tests
  `tests/test_finance_governance_api.py::test_refund_*`.
- **Chargeback API COMPLETE**: `/api/v1/chargebacks` (finance admin) + validated transition
  endpoint; illegal jumps rejected (409). Tests `test_chargeback_*`.
- **Mock provider COMPLETE (deterministic)**: `MockGateway` extended — `get_payment_status`,
  `verify_webhook`, `normalize_webhook`, `create_payout`; reference-prefix driven success/fail.
- **Reconciliation COMPLETE (internal)**: `ReconciliationRun/Item/Mismatch` + `governance.reconcile`
  (no ledger mutation). See `PAYMENT_RECONCILIATION_STATUS.md`.
- **Card-data audit CLEAN**, **session replay NOT IN USE** — see `PAYMENT_PROVIDER_SECURITY_AUDIT.md`.
- Finance governance models all registered in Django admin (`apps/finance/admin.py`).
- EXTERNAL_BLOCKER unchanged: live provider credentials/webhook secret/FX feed/KYC provider.
