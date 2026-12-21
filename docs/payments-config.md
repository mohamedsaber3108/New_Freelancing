# Payments configuration notes (Spec 06 gaps)

- **Provider choice.** `get_gateway(currency=...)` first looks for an active `PaymentProviderConfig`
  row with status `configured`, `credentials_present` and the currency in `supported_currencies`;
  otherwise it uses `PAYMENT_GATEWAY` (default `mock`). With no rows nothing changes. Staff set the
  rows in admin; `credentials_present` is a claim, so check the keys are really set.
- **MPGS (Bank of Alexandria).** `PAYMENT_GATEWAY=mpgs`, or a `PaymentProviderConfig` row with
  provider `mpgs`. Environment: `MPGS_MERCHANT_ID`, `MPGS_API_PASSWORD`, `MPGS_NOTIFICATION_SECRET`,
  `MPGS_GATEWAY_HOST`, `MPGS_API_VERSION` (100), `MPGS_INTERACTION_OPERATION` (`PURCHASE` or
  `AUTHORIZE`), `MPGS_MERCHANT_NAME`, `MPGS_CURRENCIES` (default `EGP`),
  `MPGS_ABANDON_AFTER_MINUTES` (default 60), plus `PAYMENT_RETURN_URL` and
  `PAYMENT_NOTIFICATION_URL`. Production refuses to start with `mpgs` and a missing value. The
  full test plan is `docs/payments-mpgs-test.md`. Paymob stays as an optional adapter.
- **Currency.** Paymob takes the currencies in `PAYMOB_CURRENCIES` (default `EGP`). Any other
  currency is refused before a call with 422 `PAYMENT_CURRENCY_NOT_SUPPORTED`. When a payment in
  another currency succeeds, `finance.fx.record_for_intent` stores an `FXQuote` and a `Conversion`
  (both amounts and the rate) from the latest `ExchangeRate` row; with no stored rate nothing is
  written. **BLOCKED-OWNER:** Paymob confirming USD for the account, and where the EGP rate comes
  from (rows are entered by hand today).
- **Refund fee.** A published `RefundPolicyVersion` of the policy with `engagement_type=milestone`
  may carry `rules["provider_fee"] = {"pct": "2.5", "bearer": "client"|"platform"}`. `client`: the
  client gets the amount less the fee; `platform`: the client gets everything and the fee is booked
  as an expense (`processing_fees`). With no rule the fee is 0. **BLOCKED-OWNER:** who bears the
  fee (open question Q6) and the percentage; no processor rate is in the code.
- **Reconciliation.** `reconcile_paymob` checks each payment against the provider's inquiry.
  `reconcile_settlement_report(rows)` / `parse_settlement_csv(text)` compare a settlement report
  (columns `transaction_id,amount_cents,currency,success`) with the payments and raise the same
  mismatches and `finance.reconciliation.mismatch` events. **BLOCKED-OWNER:** Paymob's real
  settlement report format and a way to download it; map it into those four columns.
- **PDF.** `GET /finance/invoices/<id>/pdf?lang=en|ar` and `GET /finance/statements/pdf?year&month&lang`
  (recipient only). See `docs/contracts-workspace.md` for the font and Arabic notes.
- **Sandbox run.** Still `Status: not run` in `docs/payments-sandbox.md`. **BLOCKED-OWNER:** a Paymob
  sandbox account, its keys and callback URL.
