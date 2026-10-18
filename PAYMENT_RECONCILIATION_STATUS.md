# Payment Reconciliation Status

Per prompt §28/§29. Internal reconciliation foundation implemented; the ledger is NEVER
auto-corrected — mismatches become investigation items.

## Models (`apps/finance/models.py`, migration `finance/0003`)
- `ReconciliationRun` — a pass (provider, status, items_checked, mismatches_found).
- `ReconciliationItem` — one compared record (internal vs provider amount, matched flag).
- `ReconciliationMismatch` — investigation item; types: `missing_internal`, `missing_provider`,
  `amount_mismatch`, `currency_mismatch`, `status_mismatch`, `duplicate_provider`,
  `duplicate_internal`; status `open|investigating|resolved`.

## Service (`apps/finance/governance.py::reconcile`)
Compares every internal `PaymentIntent` against a provider's reported transactions:
- internal with no provider record → `missing_provider`
- provider record with no internal → `missing_internal`
- amount/currency differences → `amount_mismatch` / `currency_mismatch`
- repeated provider reference → `duplicate_provider`
- records an audit entry (`finance.reconciliation.completed`)
- **does NOT mutate the ledger** — surfaces mismatches for human investigation.

## Tests (`tests/test_finance_governance_api.py`)
- `test_reconciliation_matching_and_mismatches` — detects amount mismatch + missing internal.
- `test_reconciliation_does_not_mutate_ledger` — ledger transaction count unchanged after a run.

## Status
- Internal reconciliation engine + models + service + tests: **COMPLETE**.
- Feeding it a REAL provider transaction list (pulling from Stripe/Paymob): **EXTERNAL_BLOCKER**
  (needs live provider credentials). The service already accepts a provider-records list, so the
  only missing piece is the live fetch adapter.
