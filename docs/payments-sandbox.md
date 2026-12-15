# Paymob sandbox checklist (spec 06, task 13)

Status: **not run.** No Paymob account or keys were available, so nothing here was executed against
Paymob. The adapter (`backend/apps/finance/paymob.py`) is tested against faked HTTP only. Run this
checklist once with sandbox keys before any real money moves.

Source of the request shapes: Paymob's own public integration guide on GitHub
(`PaymobAccept/Paymob-AI-Integration-Skill`, `universal-prompt.md`). `developers.paymob.com` is a
JavaScript page and could not be read from the build host. Where this file and the live Paymob docs
differ, the live docs win. Update `paymob.py` and its fixtures when that happens.

## Before you start

- [ ] Owner decisions D2 and D3 (provider, merchant setup) are made. Until then `PAYMENT_GATEWAY`
      stays `mock`.
- [ ] A Paymob **test mode** account. The secret key and the integration ids must both be test mode
      (a mix returns 404 on intention creation).
- [ ] A public HTTPS URL for the staging backend. Paymob cannot call localhost.
- [ ] Set on the staging server only (never in git): `PAYMENT_GATEWAY=paymob`, `PAYMOB_SECRET_KEY`,
      `PAYMOB_PUBLIC_KEY`, `PAYMOB_HMAC_SECRET`, `PAYMOB_API_KEY`,
      `PAYMOB_INTEGRATION_IDS` (for example `card:<id>`), `PAYMENT_NOTIFICATION_URL`
      (`https://<host>/api/v1/finance/webhooks/paymob`), `PAYMENT_RETURN_URL`
      (`https://<host>/checkout/return`).
- [ ] In the Paymob dashboard, set the transaction callback URL of the integration to the same
      notification URL.
- [ ] Production refuses to start with `paymob` selected and a key missing. Confirm this on staging.

## Payment

- [ ] Create an order and open checkout. The page shows a phone field. Enter a real-looking number.
- [ ] The browser goes to Paymob's hosted page. No card field appears on our pages.
- [ ] Pay with the sandbox Mastercard from the Paymob guide (5123450000000008, 01/39, 123).
- [ ] The return page shows "confirming", then "funded" after the callback. It reads our status
      endpoint, not the query string Paymob adds.
- [ ] In the database: one `PaymentWebhookEvent` (`signature_verified` true, `processed` true), the
      `PaymentIntent` is `succeeded` and has `provider_data.transaction_id`, the order is `funded`,
      the ledger has one `escrow` posting for the order total.
- [ ] Send the same callback again (replay from the dashboard). Nothing changes, response says
      `duplicate: true`.
- [ ] Send a callback with one character of the body changed. Response is 401, nothing is stored.
- [ ] Amount check: confirm the intent amount equals `amount_cents / 100`. A deliberate mismatch
      (edit the stored intent amount in a copy) parks the intent as `needs_review`.

## Failure and stuck payments

- [ ] Start a payment and close the Paymob page. The intent stays `processing`. After 15 minutes
      the poller (`payment.poll_stuck_intents`) opens one reconciliation mismatch (no transaction id
      to look up). It does not fail the intent.
- [ ] Pay, then block the callback (firewall) and wait 15 minutes. Confirm whether the inquiry call
      works for your account type (`POST /api/auth/tokens`, then
      `GET /api/acceptance/transactions/{id}`) and settles the intent. **Open question:** the guide
      says to confirm the inquiry shape in the Paymob API explorer. Record the result here.
- [ ] Decline simulation: Paymob does not publish decline cards. Ask Paymob support for one, then
      confirm the intent becomes `failed` and the order stays `pending`.

## Escrow

- [ ] Provider submits a milestone. `auto_release_at` is 7 days out (or the `FeeSchedule` value).
- [ ] Set `auto_release_at` to the past in the database and run the engine
      `escrow.auto_release_scan`. The milestone is accepted once, the acceptance row says
      `decided_by_system`, and the ledger shows one `release` posting.
- [ ] Platform fee: `platform_revenue` equals the order's `platform_fee`. A fee invoice exists for
      the client with the next sequence number.

## Refund and void

- [ ] Cancel a funded, not started milestone. Paymob shows a refund for that amount, our ledger
      shows `client_funds` and `escrow` down by the same amount.
- [ ] Confirm partial refunds work for the method you enabled (the guide lists cards and wallets
      as supporting partial refunds, kiosk as none).
- [ ] Void a same-day card payment from the dashboard. The callback arrives as `voided` and the
      intent goes to `needs_review` (we do not post the ledger for a provider-side action).

## Reconciliation and payouts

- [ ] Run `finance.reconcile_daily`. A clean day reports zero mismatches.
- [ ] Change one amount in Paymob test data (or the intent) and run it again. A mismatch opens,
      and the provider who earns from that payment is left out of the next payout batch.
- [ ] Enable `PAYOUT_REQUIRE_APPROVAL`. Run `billing.process_payouts`. A draft batch appears in
      Django admin. A second staff user approves it, exports the CSV, and marks it paid after the
      bank confirms.

## Not covered by this checklist (not built)

Paymob payouts, split payments, subscriptions, saved cards and auth/capture. Nothing in the code
claims them.
