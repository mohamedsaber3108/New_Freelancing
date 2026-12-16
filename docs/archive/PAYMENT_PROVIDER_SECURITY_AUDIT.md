# Payment Provider & Card-Data Security Audit

Per prompt §16/§22/§23/§27/§28.

## Card-data audit (prompt §22) — CLEAN
Repository-wide search for raw card/bank credential field names:
`card_number`, `pan`, `cvv`, `cvc`, `security_code`, `bank_password`, `magnetic`, `track_data`.

**Result: no matches** in `backend/apps/**/*.py` or `src/**/*.{ts,tsx}`. USAM does not model,
store, log, or transmit raw card credentials. Payments are provider-abstracted; the design stores
only provider references/tokens + `brand`/`last4` (see `PaymentIntent.gateway_ref`,
`PaymentProviderConfig`). Final PCI DSS posture = **REQUIRES PAYMENT PROVIDER / PCI REVIEW**.

- No card fields are sent to analytics/AI/session replay — see "Session replay" below.
- Provider secrets are NEVER stored in the DB: `PaymentProviderConfig` records only
  `credentials_present` (a boolean), never the secret itself (secrets live in env/secret store).

## Provider abstraction (prompt §16/§27) — reviewed
`apps/finance/gateways.py`:
- Interface: `PaymentGateway` with `charge`/`refund`.
- `MockGateway` (default) — deterministic; extended this phase with `get_payment_status`,
  `verify_webhook`, `normalize_webhook`, `create_payout` for the hardened webhook flow.
- `StripeGateway` — real provider; env-gated (`PAYMENT_GATEWAY=stripe` + `STRIPE_SECRET_KEY`);
  never fabricates success; async settlement via `settle_from_webhook`.
- Provider-specific logic stays inside the adapter; domain services call `get_gateway()` only.
- Methods not conceptually supported by the platform were NOT invented.

Status: adapter contract **COMPLETE**; live Stripe/Paymob credentials = **EXTERNAL_BLOCKER**.

## MockPaymentProvider (prompt §17) — deterministic
`MockGateway` behaviour is driven by the payment reference prefix (no randomness):
- success (default), `fail:` → failed payment, `failrf:` → refund failure, `failpo:` → payout failure.
- `verify_webhook` deterministic (`X-Mock-Signature: valid`).
Tests: `tests/test_finance_governance_api.py::test_mock_gateway_*`.

## Webhook hardening (prompt §18/§19) — implemented
- `PaymentWebhookEvent` is unique per `(provider, event_id)`; `governance.ingest_webhook` is
  idempotent (replay creates no duplicate / re-applies nothing). Signature verification is the
  adapter's job BEFORE trust. Tests: `test_webhook_duplicate_is_idempotent`,
  `test_mock_gateway_webhook_signature`.
- The existing `StripeWebhookView` (`apps/finance/views.py`) settles async payments.
- EXTERNAL_BLOCKER: live signing secret for a real provider.

## Payout destination security (prompt §21) — PARTIAL
- Step-up is already enforced for `payout.manage`/`refund.create` via
  `permissions_catalog.STEP_UP_ACTIONS`.
- A dedicated bank-destination-change cooldown + change-notification flow + masked display is
  **PARTIAL** (not yet a standalone model/flow). No raw bank credentials are stored anywhere.

## KYC/KYB (prompt §20) — REUSE + EXTERNAL_BLOCKER
Reuses existing `apps/accounts` `VerificationCase`/`VerificationTier` (no duplicate domain).
External KYC provider adapter = **EXTERNAL_BLOCKER** until a provider is selected/approved.

## Session replay / analytics (prompt §23) — NOT IN USE
No session-replay SDK and no third-party analytics SDK are present in `src/` (confirmed in
`COOKIE_TRACKING_TECHNOLOGY_REGISTER.md`). Therefore there is nothing capturing card/bank/KYC
fields today. This is reported as **NOT IN USE**, not "secure". When any such SDK is added, it
MUST mask password/card/bank/KYC/token/private-message fields before capture.
