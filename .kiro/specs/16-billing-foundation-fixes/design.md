# Design: Billing foundation fixes

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Add to `billing.Subscription`: `paid_until`, `anchor_day`, `grace_until`, `cancel_at_period_end`, `price_snapshot` (JSON), status `pending`. Keep `ending` readable and migrate rows with a data migration.
- Settlement: extend `finance.commerce.settle_intent` with a `subscription` branch. Do not write a second settlement path. `billing.engine._charge` stops being the settlement point for hosted gateways.
- Use `ledger.post` and `InvoiceSequence`. Reference format `sub:<uuid>:<period_start>`, unique.
- Dates: a pure function `next_period(anchor_day, start, interval)` with table tests, Africa/Cairo for day boundaries.
- Hourly fee: new `ContractRecord.fee_bearer`, default `client` for new contracts, `provider` for existing hourly ones. Client hold for hourly becomes amount + fee + tax. Check `held < needed` with the new total.
- Files: `billing/engine.py`, `billing/models.py`, `platform/freelancer_pro.py`, `platform/freelancer_entitlements.py`, `finance/commerce.py`, `finance/webhooks.py`, `engagement/timesheets.py`.
