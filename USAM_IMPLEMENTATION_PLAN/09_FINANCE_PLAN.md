# 09 — Finance Plan

Finance architecture is built **now** (not deferred). The external payment provider is the last
external integration. The internal ledger — never the payment provider — is the source of truth.

## Money

- `Money = {amount(Decimal/minor units), currency(ISO-4217)}`. **No floats.** FX rate captured
  at transaction time and preserved; historical transactions never recomputed with today's rate.
- Currencies are **admin-configurable** (activate/deactivate), not hardcoded.

## Immutable double-entry ledger

- Accounts: Platform Revenue, Platform Fees, Provider Payable, Provider Earnings, Customer
  Receivable, Customer Credits, Tax Payable, Refund Liability, Payout Clearing, Payment Provider
  Clearing, Subscription Revenue, Managed Services Revenue/Cost, Chargeback Loss, Promotional
  Credits, Deferred Revenue, Adjustment. Extensible.
- Every financial mutation writes immutable entries. Corrections = compensating entries. Never
  mutate posted transactions. `sum(debits)==sum(credits)` enforced.

## Engines (all versioned; historical snapshots immutable)

- **Pricing:** fixed/hourly/milestone/package/dynamic-quote/retainer/managed-outcome/enterprise
  rate card; inputs scope/complexity/provider/capacity/urgency/market/currency/fees/taxes.
- **Fee/Commission:** buyer/provider/platform/processing/managed-margin/subscription/retainer/
  cross-border; percentage/fixed/min/max; per engagement/provider/client/country/plan/volume;
  **fee versioning** — old transactions keep their applied snapshot.
- **Quote:** DRAFT→SENT→VIEWED→ACCEPTED/REJECTED/EXPIRED; accepted terms immutable except via
  change orders.
- **Checkout / Payment Intent:** created→processing→succeeded/failed/cancelled/refunded; idempotent
  attempts; never trust the browser for payment confirmation.
- **PaymentProviderInterface + adapters** (Stripe/Paymob/Fawry/PayPal — selected at deploy, not
  in code): create/authorize/capture/refund/payout/webhook/status/reconcile.
- **Funds protection:** `FundsProtectionMode` abstraction (payment hold / platform-held funds via
  licensed partner). **Do not call it "escrow"** unless licensed.
- **Engagement financial state machine:** DRAFT→QUOTED→ACCEPTED→PAYMENT_PENDING→FUNDED→ACTIVE→
  MILESTONE_REVIEW→ACCEPTED→EARNINGS_CREATED→PAYOUT_ELIGIBLE→PAID (+ CANCELLED/REFUNDED/
  PARTIALLY_REFUNDED/DISPUTED/CHARGEBACK/PAYMENT_FAILED/PAYOUT_FAILED). Every transition:
  preconditions + authz + audit + event + notification + ledger action.
- **Milestone payments + split allocation** across multi-provider teams (server-side, never FE).
- **Provider earnings:** pending/available/paid/on-hold/disputed/reversed. **Payout engine:**
  requested→pending_review→approved→processing→completed/failed/reversed; eligibility rules
  (completed/accepted, refund window, dispute, risk, KYC, settlement, min payout, currency).
- **Refund / Credit / Coupon / Compensation policy engine** — engagement-type-aware; refunds =
  compensating ledger entries.
- **Invoice + Tax engines** — versioned, jurisdiction-configurable; unique server-side invoice
  numbering.
- **Subscriptions** (platform plans: Free/Starter/Business/Enterprise/Freelancer Pro) — calendar-
  aware billing, entitlements, trials, proration, pause, cancel, dunning.
- **Retainers** (client↔provider recurring) — fixed/hourly/usage/deliverable/hybrid/milestone
  models, periods, usage tracking, overage, renewal/pause/cancel. **Distinct** from subscriptions.
- **Managed-outcome model** — client price − provider/team cost − ops/QA cost = managed margin;
  fully configurable, never hardcoded.
- **Enterprise billing** — negotiated pricing, rate cards, PO, budgets, Net 15/30/45/60.
- **Reconciliation + settlement** — internal ledger vs provider vs bank vs payout; detect
  missing/duplicate/mismatch; reconciliation incidents; settlement ≠ payment amount.
- **Economic intelligence** — provider (effective rate, profitability, utilization) + client
  (spend by category/provider/dept, cost per outcome).

## Idempotency & safety

Idempotency keys on payments/payouts/refunds/webhooks/ledger postings/subscription renewals/
invoice creation. Duplicate webhook must never double-credit. Prevent double charge/credit/
refund/payout, negative balances, duplicate invoice/renewal/period.

## Admin financial control (no DB edits)

Currencies, pricing, plans, packages, fees, commissions, taxes, coupons, credits, subscriptions,
retainers, refund/payout rules, payout methods, payment providers, eligibility, limits,
enterprise rate cards, managed margin — all admin-configurable, versioned, audited. Manual
adjustments create compensating entries only (no direct balance editing).

## Dashboards

Admin (GMV, gross/net revenue, fees, payouts, managed margin, subscription revenue, refunds,
chargebacks, taxes, receivables, take rate, by country/currency/engagement/plan/cohort).
Provider (pending/available/paid/held earnings, payouts, invoices). Client/Business/Enterprise
(spend, commitments, invoices, budgets, PO, department/vendor spend, forecast).

## Sequencing (see `01` C-8/C-9, `14`)

Ledger + Money + Pricing + Fee + Currency + Payout model + PaymentProviderInterface = **now**.
Real payment provider = last external integration (deploy/compliance decision, flagged as
external dependency, not a code blocker). Frontend already has finance routes and reads
backend-calculated values only.

## Deliverables (backend repo)

`docs/finance/*`, `docs/database/FINANCIAL_DATA_MODEL.md`, `docs/audit/finance-audit`,
plus the financial test suite in `13`.
