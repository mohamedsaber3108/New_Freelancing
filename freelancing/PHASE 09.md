You are implementing PHASE 09 of the USAM platform.

IMPORTANT:

USAM is NOT a demo, prototype, MVP, mock marketplace, or educational project.

USAM is being built as a production-grade, market-ready platform intended for real users, real companies, real freelancers/providers, real contracts, real transactions, real money, real payouts, refunds, disputes, subscriptions and financial reporting.

DO NOT create fake financial architecture that only looks good in the UI.

DO NOT hardcode prices, fees, currencies, commissions, payout amounts, tax values, balances or financial states.

DO NOT assume the payment provider is the source of truth.

The platform's internal financial system must be the source of truth for marketplace accounting, while external payment providers act as payment execution/settlement rails.

You MUST inspect the existing repository before implementing anything.

==================================================
1. FIRST — FULL EXISTING SYSTEM AUDIT
==================================================

Before writing code:

1. Inspect the entire existing backend.
2. Inspect the existing frontend financial/payment UI.
3. Inspect database models.
4. Inspect authentication and authorization.
5. Inspect users/providers/clients/businesses.
6. Inspect projects and engagements.
7. Inspect contracts.
8. Inspect subscriptions if already present.
9. Inspect invoices.
10. Inspect wallets/balances if present.
11. Inspect payment integrations.
12. Inspect webhooks.
13. Inspect notifications.
14. Inspect admin dashboard.
15. Inspect environment/configuration.
16. Inspect migrations.
17. Inspect existing tests.
18. Inspect existing API contracts.

Search the entire repository for:

payment
payments
transaction
transactions
invoice
invoices
wallet
balance
credit
credits
payout
payouts
refund
refunds
subscription
subscriptions
retainer
commission
fee
fees
tax
currency
exchange
ledger
financial
checkout
billing
billing_cycle
payment_provider
stripe
paymob
paypal
webhook
escrow
dispute
chargeback
coupon
discount
pricing
quote
quote_item
order
engagement
contract

Then produce an internal implementation assessment:

EXISTS CORRECTLY
EXISTS BUT INCOMPLETE
EXISTS BUT INCORRECT
DUPLICATED
CONFLICTING
MISSING
SHOULD BE REPLACED
SHOULD BE EXTENDED

Do NOT blindly add duplicate models/services.

Reuse correct existing architecture.

If an existing implementation conflicts with this financial architecture, identify the conflict and refactor it safely.

Do not break unrelated existing functionality.

==================================================
2. FINANCIAL ARCHITECTURE PRINCIPLE
==================================================

Implement this financial flow:

CUSTOMER
    ↓
PRICING
    ↓
QUOTE
    ↓
CHECKOUT
    ↓
PAYMENT INTENT
    ↓
PAYMENT PROVIDER
    ↓
PAYMENT CONFIRMED
    ↓
INTERNAL LEDGER
    ↓
ESCROW / HELD FUNDS IF APPLICABLE
    ↓
ENGAGEMENT EXECUTION
    ↓
MILESTONE / ACCEPTANCE / OUTCOME
    ↓
PROVIDER EARNING
    ↓
PLATFORM FEE
    ↓
TAX / ADJUSTMENTS
    ↓
PAYOUT ELIGIBILITY
    ↓
PAYOUT
    ↓
RECONCILIATION
    ↓
FINANCIAL REPORTING

Every stage must be represented explicitly.

==================================================
3. INTERNAL FINANCIAL LEDGER
==================================================

Create a production-grade immutable double-entry-style financial ledger.

The ledger must be the platform's financial source of truth.

Never calculate historical financial information from mutable project/order records.

Never delete financial ledger entries.

Never modify posted financial transactions.

Corrections must happen through compensating/reversal entries.

Ledger must support:

- charges
- payments
- platform fees
- provider earnings
- commissions
- taxes
- refunds
- partial refunds
- credits
- promotional credits
- adjustments
- chargebacks
- payout deductions
- payout reversals
- subscription revenue
- managed-project revenue
- managed-project costs
- deferred revenue
- retained funds
- released funds
- currency conversion adjustments
- manual admin adjustments
- disputes
- cancellations
- failed payments

Every ledger entry must have:

- id
- immutable UUID
- transaction/reference ID
- account
- account type
- direction
- amount
- currency
- exchange rate where applicable
- original amount
- converted amount
- transaction type
- source entity
- source entity ID
- engagement ID
- project ID
- invoice ID
- payment ID
- payout ID
- user/provider/company
- timestamp
- effective date
- status
- metadata
- idempotency key
- created_by/system actor
- audit information

Use Decimal-based money calculations.

NEVER use floating point for money.

==================================================
4. FINANCIAL ACCOUNTS
==================================================

Implement a proper account structure.

Support accounts such as:

Platform Revenue
Platform Fees
Provider Payable
Provider Earnings
Customer Receivable
Customer Credits
Tax Payable
Refund Liability
Payout Clearing
Payment Provider Clearing
Subscription Revenue
Managed Services Revenue
Managed Services Cost
Chargeback Loss
Promotional Credits
Deferred Revenue
Adjustment Account

Design the account model so additional account types can be added without rewriting the financial engine.

==================================================
5. MONEY OBJECT
==================================================

Create one canonical money representation.

Every monetary value must contain:

amount
currency

Never pass raw floating-point monetary values through the system.

Support:

EGP
USD
SAR
AED
EUR
GBP

But currencies must be configurable.

Do not hardcode supported currencies into business logic.

Admin must be able to activate/deactivate currencies.

==================================================
6. MULTI-CURRENCY ENGINE
==================================================

Implement:

- transaction currency
- provider payout currency
- platform reporting currency
- FX rate
- FX source
- FX timestamp
- conversion amount
- FX spread if applicable
- conversion fee
- historical FX preservation

Never recalculate historical transactions using today's exchange rate.

Store the rate used at transaction time.

Support currency conversion during:

checkout
refund
payout
reporting
subscriptions
enterprise billing

==================================================
7. PRICING ENGINE
==================================================

Create a centralized Pricing Engine.

Pricing must NEVER be hardcoded inside frontend components.

The engine must support:

- service package pricing
- custom project pricing
- dynamic quotes
- consultation pricing
- talent hiring pricing
- team pricing
- solution pricing
- managed outcome pricing
- retainer pricing
- subscription pricing
- enterprise negotiated pricing
- custom rate cards
- add-ons
- urgency fees
- extra revisions
- additional scope
- expedited delivery
- recurring billing

Pricing should support:

base price
quantity
unit
duration
scope
complexity
provider level
geography
urgency
team size
tax
discount
platform fee
provider fee
payment processing fee
currency

==================================================
8. PACKAGE ARCHITECTURE
==================================================

Keep these concepts completely separate:

PLATFORM PLAN
CUSTOMER PACKAGE
SOLUTION PACKAGE
ENGAGEMENT TYPE
QUOTE
INVOICE
PAYMENT
RETAINER

Do NOT create one generic "package" model that mixes all of them.

Platform Plans:

Free
Starter
Business
Enterprise
Freelancer Pro

Customer Service Packages:

Basic
Standard
Premium
Custom

Solution Packages:

Example:

Launch MVP
Build E-commerce
Automate Support
Build BI Dashboard
Generate Qualified Leads
Audit Existing Application
Modernize Legacy System

Support AI Dynamic Quotes for anything that cannot fit a fixed package.

==================================================
9. FEE ENGINE
==================================================

Create a configurable Fee Engine.

Never hardcode "10%" or any commission.

Admin must control fee rules.

Support:

- buyer fee
- provider fee
- platform commission
- transaction fee
- payment processing fee
- managed service margin
- subscription fee
- retainer management fee
- cross-border fee
- currency conversion fee
- enterprise negotiated fee

Fee rules must support:

percentage
fixed amount
minimum
maximum
currency
engagement type
provider type
client type
country
region
subscription plan
volume
transaction value
promotion
effective date
expiration date

Example:

Provider receives 90%
Platform receives 10%

But this must be configurable rather than hardcoded.

==================================================
10. FEE VERSIONING
==================================================

Critical:

Historical transactions must preserve the fee configuration used at the time of transaction.

If admin changes the marketplace commission tomorrow:

Old transactions MUST NOT change.

Create versioned pricing/fee rules.

Every financial transaction must retain its applied pricing snapshot.

==================================================
11. QUOTE ENGINE
==================================================

Implement:

Draft Quote
Generated Quote
Sent Quote
Viewed Quote
Accepted Quote
Rejected Quote
Expired Quote
Revised Quote
Cancelled Quote

A quote must snapshot:

scope
deliverables
milestones
price
currency
fees
taxes
discounts
payment schedule
provider earnings
platform revenue
expiration
acceptance criteria
change policy

Once accepted, the financial terms must be immutable except through explicit change-order mechanisms.

==================================================
12. CHECKOUT ENGINE
==================================================

Build a unified checkout architecture.

Checkout must support:

service
consultation
custom project
solution
team
managed outcome
retainer
subscription
enterprise purchase

Display clearly:

Subtotal
Discount
Platform Fee
Payment Processing Fee
Tax
Total

For provider-side financial visibility:

Gross Value
Platform Fee
Other Deductions
Net Earnings

Never hide financial deductions.

==================================================
13. PAYMENT INTENT ENGINE
==================================================

Separate:

Payment Intent
Payment Attempt
Payment Provider Transaction
Settlement
Ledger Posting

Support:

created
requires_payment
processing
succeeded
failed
cancelled
expired
refunded
partially_refunded
disputed

Payment attempts must be idempotent.

Prevent duplicate charges.

Use idempotency keys.

==================================================
14. PAYMENT PROVIDER ABSTRACTION
==================================================

DO NOT couple the business logic directly to Stripe/Paymob/PayPal/etc.

Create:

PaymentProviderInterface

and provider adapters.

The financial system should be able to support multiple providers.

Examples:

Stripe
Paymob
PayPal
other compliant regional providers

Do NOT activate a provider merely because it is listed.

Build an abstraction layer first.

Provider-specific code belongs inside adapters.

==================================================
15. WEBHOOK ENGINE
==================================================

Payment webhooks are critical.

Implement:

signature verification
event validation
idempotency
deduplication
event storage
processing status
retry
dead-letter handling
audit trail

Never trust the frontend to confirm payment.

Payment confirmation must come from verified provider events/API verification.

Support events such as:

payment succeeded
payment failed
payment cancelled
refund created
refund succeeded
refund failed
chargeback
dispute
payout created
payout completed
payout failed
subscription created
subscription renewed
subscription cancelled

==================================================
16. ESCROW / HELD FUNDS ARCHITECTURE
==================================================

Do not build an illegal or misleading "escrow" service if the jurisdiction/provider does not permit USAM to hold regulated client funds.

Instead:

Create an abstraction:

FUNDS_PROTECTION_MODE

with provider/compliant-partner implementation.

Support:

payment authorized
payment captured
funds protected/held where legally supported
milestone funded
milestone released
refund
dispute

Regulated payment/escrow/KYC functions must be implemented through appropriately licensed providers/partners where required.

==================================================
17. ENGAGEMENT FINANCIAL STATE MACHINE
==================================================

Financial state must be connected to Engagement State.

Example:

DRAFT
↓
QUOTED
↓
ACCEPTED
↓
PAYMENT_PENDING
↓
FUNDED
↓
ACTIVE
↓
MILESTONE_REVIEW
↓
ACCEPTED
↓
EARNINGS_CREATED
↓
PAYOUT_ELIGIBLE
↓
PAID

Alternative states:

CANCELLED
REFUNDED
PARTIALLY_REFUNDED
DISPUTED
CHARGEBACK
PAYMENT_FAILED
PAYOUT_FAILED

Every state transition requires:

preconditions
authorization
audit log
event
notification
ledger action where applicable
allowed next states

No undefined financial states.

==================================================
18. MILESTONE PAYMENTS
==================================================

Support:

project-level payment
milestone-level payment
partial milestone payment
split payments
provider/team allocation
platform fees

Example:

Client pays $10,000

Platform fee = $1,000
Provider/team earnings = $9,000

If multiple providers:

Provider A
Provider B
Provider C

Each receives an explicit allocation.

Never calculate provider earnings only on the frontend.

==================================================
19. PROVIDER EARNINGS ENGINE
==================================================

Create Provider Earnings Engine.

Track:

gross earnings
platform fees
tax deductions
adjustments
refund deductions
chargebacks
pending earnings
available earnings
paid earnings
lifetime earnings

Provider dashboard must distinguish:

Pending
Available
Paid
On Hold
Disputed
Reversed

Do not allow a provider to withdraw funds that are not payout-eligible.

==================================================
20. PAYOUT ENGINE
==================================================

Implement:

Payout Account
Payout Method
Payout Request
Payout Batch
Payout Transaction

Support payout states:

requested
pending_review
approved
processing
completed
failed
cancelled
reversed

Payout eligibility rules must consider:

completed engagement
accepted milestone
refund window
dispute
risk status
KYC status
payment settlement
minimum payout
currency
country
payout method

==================================================
21. PAYOUT METHODS
==================================================

Create an abstraction for:

bank transfer
local payout providers
supported payment wallets
international payout providers

Do not hardcode one payout provider.

Sensitive payout information must never be exposed to unauthorized users.

Never store sensitive credentials/secrets in plain text.

==================================================
22. REFUND ENGINE
==================================================

Support:

full refund
partial refund
milestone refund
automatic refund
manual refund
provider-approved refund
admin refund

Refund states:

requested
approved
processing
completed
failed
reversed

Refunds must generate compensating ledger entries.

Never edit the original transaction.

==================================================
23. DISPUTE & CHARGEBACK FINANCE
==================================================

Connect disputes to finance.

Support:

dispute opened
evidence submitted
under review
resolved for client
resolved for provider
partial resolution
chargeback
chargeback reversed

Financial consequences must be represented in the ledger.

Never manually change balances to resolve disputes.

Use compensating financial entries.

==================================================
24. CREDITS ENGINE
==================================================

Create a separate Credits Engine.

Credits are NOT cash.

Support:

promotional credits
refund credits
service credits
enterprise credits
admin-issued credits
referral credits

Every credit must have:

source
amount
currency
expiration
conditions
eligible products
status
transaction history

Credits cannot automatically become withdrawable cash unless explicitly supported by a compliant financial rule.

==================================================
25. COUPONS & DISCOUNTS
==================================================

Support:

percentage discount
fixed discount
first purchase
subscription discount
service-specific discount
solution-specific discount
enterprise discount
referral discount

Rules:

minimum spend
maximum discount
usage limit
per-user limit
expiration
eligible plans
eligible services
country
currency

Prevent coupon abuse.

==================================================
26. INVOICING ENGINE
==================================================

Create production-grade invoice lifecycle:

draft
issued
sent
viewed
partially_paid
paid
overdue
void
refunded

Invoice must include:

USAM legal entity information
customer information
provider information where relevant
invoice number
issue date
due date
line items
subtotal
discount
platform fee where applicable
tax
total
currency
payment status
payment reference
engagement/project reference

Invoice numbering must be unique and configurable.

Do not rely on frontend-generated invoice numbers.

==================================================
27. TAX ENGINE
==================================================

Do NOT hardcode one country's tax logic.

Create a tax abstraction.

Support:

tax jurisdiction
tax type
tax rate
tax-inclusive pricing
tax-exclusive pricing
tax exemption
customer tax status
provider tax status
tax ID
tax reporting

Allow future country-specific tax rules.

Where regulated tax calculations require specialist infrastructure, integrate with appropriate providers.

The architecture must support Egypt, GCC, MENA and international expansion.

==================================================
28. SUBSCRIPTION BILLING
==================================================

Platform subscriptions:

Free
Starter
Business
Enterprise
Freelancer Pro

Support:

monthly
annual
custom enterprise contract

Lifecycle:

trial
active
past_due
paused
cancelled
expired
payment_failed

Support:

upgrade
downgrade
proration
renewal
cancellation
invoice generation
payment retry
grace period

Do not mix subscription revenue with marketplace transaction revenue.

==================================================
29. RETAINER BILLING
==================================================

Retainers are recurring engagement relationships.

Support:

monthly retainer
weekly retainer
custom period
hours/capacity
deliverables
usage-based retainer
fixed recurring service

Track:

contract
billing cycle
amount
currency
included scope
overage
renewal
pause
cancel
provider earnings
platform fee

==================================================
30. MANAGED OUTCOME FINANCIAL MODEL
==================================================

Managed Outcome is NOT a normal marketplace commission.

Support:

client price
provider/team cost
platform management cost
QA cost
operations cost
gross margin
tax
payment fees
net platform margin

Example:

Client pays:
$20,000

Provider/team:
$15,000

Platform gross margin:
$5,000

But NEVER hardcode these numbers.

Admin must configure commercial models.

==================================================
31. ENTERPRISE BILLING
==================================================

Enterprise must support:

custom contracts
negotiated pricing
rate cards
purchase orders
budgets
department budgets
approval workflows
invoice consolidation
monthly billing
usage billing
transaction billing
subscription billing
managed services
custom payment terms

Support:

Net 15
Net 30
Net 45
Net 60

as configurable terms where legally/commercially applicable.

==================================================
32. FINANCIAL ADMIN CONTROL CENTER
==================================================

Build complete admin financial control.

Admin must be able to manage:

Currencies
Pricing
Plans
Packages
Fees
Commissions
Taxes
Coupons
Credits
Subscriptions
Retainers
Refund rules
Payout rules
Payout methods
Payment providers
Provider payout eligibility
Minimum payout
Payment limits
Transaction limits
Enterprise rate cards
Managed service margin
Cross-border fees

Every sensitive configuration change must be audited.

==================================================
33. ADMIN FINANCIAL DASHBOARD
==================================================

Create complete financial analytics.

Dashboard:

GMV
Gross Revenue
Net Revenue
Platform Fees
Provider Earnings
Managed Services Revenue
Managed Services Margin
Subscription Revenue
Refunds
Credits
Chargebacks
Taxes
Outstanding Receivables
Pending Provider Payouts
Completed Payouts
Failed Payments
Payment Success Rate
Refund Rate
Dispute Rate
Take Rate
Average Transaction Value
Revenue by country
Revenue by currency
Revenue by engagement type
Revenue by plan
Revenue by provider type
Revenue by industry
Revenue by month
Revenue by cohort

Charts must support:

date filtering
currency
country
engagement
plan
provider type
customer type

==================================================
34. PROVIDER FINANCE DASHBOARD
==================================================

Provider sees:

Total Earnings
Pending
Available
Paid
On Hold
Refund deductions
Fees
Taxes where applicable
Payout history
Invoices
Financial documents
Earnings by project
Earnings by client
Earnings by service
Earnings by month

Never expose other providers' financial information.

==================================================
35. CLIENT FINANCE DASHBOARD
==================================================

Client sees:

Total Spend
Active Commitments
Pending Payments
Invoices
Payment History
Refunds
Credits
Subscriptions
Retainers
Project spending
Spend by department
Spend by provider
Spend by category

Business/Enterprise users additionally see:

Budget
Approvals
PO
Department spending
Vendor spending
Workforce spending
Forecast

==================================================
36. FINANCIAL PERMISSIONS
==================================================

Implement RBAC/ABAC.

Examples:

Platform Owner
Finance Admin
Finance Manager
Support Admin
Operations
Risk Analyst
Business Admin
Business Finance
Project Manager
Provider
Client

Financial actions must have permission boundaries.

Example:

Support Admin:
can view transaction status

but cannot:

modify ledger
change provider payout
issue unrestricted refund
change fee configuration

High-impact financial actions require explicit permissions.

==================================================
37. ADMIN MANUAL ADJUSTMENTS
==================================================

Allow controlled manual adjustments.

But:

NO direct balance editing.

Admin selects:

account
amount
currency
reason
reference
supporting evidence

System generates a proper compensating ledger entry.

Require audit trail.

For high-value adjustments require approval workflow.

==================================================
38. RECONCILIATION ENGINE
==================================================

Build a Payment Reconciliation Engine.

It compares:

Internal Ledger
Payment Provider
Bank/Settlement
Payout System

Detect:

missing transactions
duplicate transactions
wrong amounts
wrong currency
missing refunds
failed payouts
unmatched payments
settlement discrepancies

Create:

matched
partially_matched
unmatched
exception

records.

Admin gets reconciliation dashboard.

==================================================
39. SETTLEMENT ENGINE
==================================================

Track payment provider settlement separately from customer payment.

Example:

Customer payment:
$1,000

Provider processes payment.

Settlement:
$970

Processing fee:
$30

Internal ledger must represent the difference correctly.

Never simply assume:

payment = settlement.

==================================================
40. FINANCIAL REPORTING
==================================================

Create exportable reports:

transactions
ledger
GMV
revenue
fees
provider earnings
payouts
refunds
subscriptions
taxes
credits
chargebacks
reconciliation
managed project margins

Support CSV/XLSX-compatible export architecture.

Apply permission filtering.

==================================================
41. IDEMPOTENCY
==================================================

Every financial mutation must be idempotent.

Especially:

payments
refunds
payouts
webhooks
ledger postings
subscription renewals
invoice creation

Duplicate requests must never create duplicate money movement.

==================================================
42. AUDIT LOGGING
==================================================

Financial actions must generate immutable audit records.

Track:

who
what
when
before
after
reason
IP/device where appropriate
source
request ID
transaction ID

Audit:

refunds
payouts
fee changes
pricing changes
credit issuance
manual adjustments
invoice changes
subscription changes
payment status changes
financial permissions

==================================================
43. SECURITY
==================================================

Financial security is mandatory.

Implement:

encryption at rest
TLS
secret management
tokenization where supported
PCI-conscious architecture
webhook signature verification
RBAC
ABAC where required
audit logging
rate limiting
fraud signals
idempotency
anti-replay
sensitive data masking
secure logs
no secrets in source code
no payment credentials in frontend
no card storage unless explicitly supported by a compliant provider architecture

Never log:

card numbers
CVV
payment secrets
private payout credentials
access tokens

==================================================
44. FRAUD & RISK INTEGRATION
==================================================

Connect finance to:

Provider Risk Score
Client Risk Score
Marketplace Integrity
Anti-Gaming Engine
Device Risk
Behavioral Risk
KYC status
Verification level

High-risk transactions may trigger:

manual review
payment delay
payout hold
additional verification
transaction restriction

Do not silently block legitimate users without an explainable internal state.

==================================================
45. EVENT-DRIVEN FINANCE
==================================================

Financial events must integrate with the platform event bus.

Examples:

PaymentSucceeded
PaymentFailed
PaymentRefunded
PaymentPartiallyRefunded
EngagementFunded
MilestoneAccepted
ProviderEarningsCreated
PayoutEligible
PayoutRequested
PayoutCompleted
PayoutFailed
SubscriptionRenewed
SubscriptionCancelled
InvoiceIssued
DisputeOpened
DisputeResolved
ChargebackCreated
CreditIssued
CreditExpired

These events must connect to:

notifications
engagement state
project execution
reputation
analytics
admin control tower
AI Work Brain where appropriate

==================================================
46. FINANCIAL EVENT FLOW
==================================================

Example:

PaymentSucceeded
        ↓
Verify Provider Event
        ↓
Idempotency Check
        ↓
Ledger Posting
        ↓
Engagement Funded
        ↓
Notification
        ↓
Project Activation
        ↓
Milestone Completion
        ↓
Outcome Verification
        ↓
Provider Earnings
        ↓
Platform Revenue
        ↓
Payout Eligibility
        ↓
Payout
        ↓
Reconciliation
        ↓
Financial Analytics

==================================================
47. FRONTEND/API CONTRACT
==================================================

All financial APIs must follow the platform API contract:

{
  "success": true,
  "data": {},
  "message": "string",
  "errors": null
}

Never expose internal ledger implementation unnecessarily.

Create dedicated DTOs/read models for frontend.

Frontend must never calculate authoritative:

fees
taxes
provider earnings
balances
refund amounts
payout eligibility

Frontend only displays backend-calculated values.

==================================================
48. FINANCIAL API DOMAINS
==================================================

Organize APIs/services around:

/finance
/pricing
/quotes
/checkout
/payments
/refunds
/invoices
/credits
/subscriptions
/retainers
/payouts
/ledger
/reconciliation
/taxes
/fees
/financial-reports
/admin/finance

Follow the existing API versioning convention.

==================================================
49. DATABASE DESIGN
==================================================

Review existing schema first.

Create normalized financial models.

At minimum evaluate the need for:

Money
Currency
PricingRule
FeeRule
FeeRuleVersion
Quote
QuoteItem
PaymentIntent
PaymentAttempt
PaymentProviderTransaction
PaymentWebhookEvent
LedgerAccount
LedgerTransaction
LedgerEntry
Invoice
InvoiceItem
Refund
CreditWallet
CreditTransaction
Subscription
SubscriptionItem
Retainer
PayoutAccount
PayoutRequest
PayoutTransaction
Settlement
ReconciliationRecord
TaxRule
TaxTransaction
FinancialAdjustment
FinancialAuditLog

Do not create all of these blindly.

Reuse existing models where they already correctly represent the concept.

==================================================
50. FINANCIAL DATA INTEGRITY
==================================================

Enforce:

ledger immutability
decimal precision
currency consistency
transaction atomicity
database transactions
foreign-key integrity
idempotency
unique references
no negative balances unless explicitly permitted
no payout above available balance
no refund above refundable amount
no duplicate provider transaction
no duplicate webhook processing
no impossible state transitions

==================================================
51. FINANCIAL STATE MACHINE TESTING
==================================================

Write tests for every valid and invalid transition.

Test:

payment success
payment failure
duplicate webhook
refund
partial refund
double refund
payout
duplicate payout
failed payout
payout retry
chargeback
dispute
subscription renewal
subscription failure
retainer renewal
currency conversion
fee changes
historical fee preservation
tax calculation
credit expiration
manual adjustment
reconciliation

==================================================
52. MONEY CALCULATION TESTING
==================================================

Test:

0
0.01
0.99
1
999.99
large transactions
percentage fees
fixed fees
tax
discounts
rounding
multi-currency
partial refunds
split provider payments

Use deterministic Decimal calculations.

Define rounding policy explicitly.

==================================================
53. ADMIN PRICING CONTROL
==================================================

The platform owner must be able to change:

service prices
package prices
subscription prices
commission
transaction fee
provider fee
buyer fee
managed service margin
retainer fee
enterprise rates
minimum payout
currency activation
discounts
credits

Changes must:

not modify historical transactions
create versioned rules
be audited
have effective dates
support rollback/deactivation

==================================================
54. FINANCIAL BUSINESS MODEL
==================================================

The platform revenue model must support:

PRIMARY:
Transaction Fees

SECONDARY:
Managed Project / Managed Outcome Margin

THIRD:
Business Subscription

LATER:
Freelancer Pro

ENTERPRISE:
Custom SaaS / Workforce / Managed Contract

ADDITIONAL:
Retainer Management
Cross-border Fees
Later API / AI Infrastructure / White-label

Do not implement unnecessary monetization complexity merely because it is possible.

The architecture must support it without forcing it into the initial user experience.

==================================================
55. ENGAGEMENT-SPECIFIC FINANCE
==================================================

Financial behavior must understand:

Talent Hire
Service
Consultation
Diagnosis
Solution
Custom Project
Team
Agency
Managed Outcome
Retainer
Existing Project / Fix / Continue

Each engagement type may have different:

pricing
fee
payment schedule
provider allocation
refund rules
payout timing
contract structure

Do not create disconnected payment systems for each type.

They must use the same Finance Core.

==================================================
56. EXISTING PROJECT / CONTINUATION
==================================================

For:

Audit
Fix
Continue
Replace
Expand

support:

initial consultation payment
audit payment
custom quote
milestone funding
provider replacement
partial refund
remaining balance
new contract
change order

==================================================
57. CHANGE ORDER FINANCE
==================================================

Connect Scope & Change Order Engine to Finance.

When scope changes:

original amount
additional amount
refund
new fee
new tax
new provider allocation

must be recalculated through a new financial version/change order.

Never silently mutate the original accepted financial terms.

==================================================
58. FINANCIAL NOTIFICATIONS
==================================================

Create notifications for:

payment required
payment succeeded
payment failed
invoice issued
invoice overdue
refund requested
refund completed
payout requested
payout completed
payout failed
subscription renewal
subscription failed
retainer renewal
credit issued
credit expiring
dispute opened
dispute resolved

==================================================
59. ADMIN FINANCE CONTROL TOWER
==================================================

Create a central Financial Control Tower.

Show:

REAL-TIME FINANCIAL HEALTH
PAYMENTS
PAYOUTS
REFUNDS
DISPUTES
CHARGEBACKS
RECONCILIATION
REVENUE
GMV
FEES
MARGINS
SUBSCRIPTIONS
CREDITS
TAXES
FINANCIAL EXCEPTIONS
RISK FLAGS

Allow drill-down:

Dashboard
→ Metric
→ Transaction
→ Ledger
→ Engagement
→ User/company
→ Payment provider
→ Audit trail

==================================================
60. OBSERVABILITY
==================================================

Financial systems require dedicated monitoring.

Track:

payment latency
payment success rate
webhook failures
duplicate events
refund failures
payout failures
reconciliation mismatches
ledger exceptions
negative balance attempts
fraud flags
provider settlement mismatch
subscription churn
revenue anomalies

Create alerts for critical failures.

==================================================
61. OPEN-SOURCE / FREE INFRASTRUCTURE
==================================================

Before implementing custom infrastructure, research the existing open-source ecosystem and evaluate production-suitable options.

Consider appropriate open-source technologies for:

queues
event bus
workflow orchestration
database
search
observability
metrics
logs
fraud/risk support
document generation
invoice generation
testing
financial reporting

Do not add a dependency just because it is open source.

For every proposed dependency:

check maintenance
license
security
production maturity
community
integration quality
performance
operational complexity

Use the simplest production-safe option.

==================================================
62. AI IS NOT THE FINANCIAL SOURCE OF TRUTH
==================================================

IMPORTANT:

AI may assist with:

pricing recommendations
financial anomaly detection
forecasting
expense analysis
fraud signals
enterprise spend intelligence
revenue insights

But AI MUST NOT independently perform unrestricted:

money movement
refund approval
payout approval
fee modification
ledger modification
tax override
financial account modification

High-impact financial actions require explicit authorization/policy gates.

AI outputs must remain explainable and auditable.

==================================================
63. FRONTEND FINANCE REQUIREMENTS
==================================================

After backend architecture is correct, ensure the frontend has complete financial UX.

Build/review:

Checkout
Payment status
Payment methods
Invoices
Billing
Subscriptions
Retainers
Project payments
Milestone payments
Provider earnings
Payouts
Refunds
Credits
Transaction history
Financial details
Business spend
Enterprise finance
Admin finance

Every financial page must support:

loading
empty
error
success
processing
pending
failed
restricted
permission denied

Use clear financial terminology.

Never show confusing internal accounting terminology to normal users unless appropriate.

==================================================
64. USER EXPERIENCE PRINCIPLE
==================================================

The user should understand:

What am I paying?
Why am I paying it?
What does the provider receive?
What does USAM charge?
What taxes/fees apply?
When will the provider be paid?
What happens if the project is cancelled?
What happens if there is a dispute?
What happens if the payment fails?

Financial transparency is mandatory.

==================================================
65. PRODUCTION READINESS
==================================================

Do NOT mark this phase complete because:

"Payment button works."

Phase 09 is complete only when:

- ledger works
- pricing works
- fees work
- quotes work
- checkout works
- payment abstraction works
- webhook handling works
- refunds work
- payouts work
- provider earnings work
- invoices work
- subscriptions work
- retainers work
- credits work
- taxes are architecturally supported
- reconciliation works
- financial state machine works
- admin financial control works
- audit logs work
- permissions work
- idempotency works
- security controls exist
- tests exist
- frontend contracts exist
- frontend financial states exist
- integration boundaries are clean

==================================================
66. FINAL AUDIT
==================================================

At the end, DO NOT simply say "done".

Produce:

01_FINANCE_AUDIT.md

with:

A. Existing financial architecture
B. Correct existing components
C. Missing components
D. Incorrect components
E. Conflicts
F. Removed/merged components
G. New components
H. Database changes
I. API changes
J. Event changes
K. Security changes
L. Admin changes
M. Frontend/API integration requirements
N. Payment provider abstraction
O. Reconciliation architecture
P. Financial state machines
Q. Tests
R. Production risks
S. Remaining blockers
T. Recommended next implementation phase

Also create:

02_FINANCE_DATA_MODEL.md
03_FINANCE_API_CONTRACT.md
04_FINANCE_STATE_MACHINES.md
05_FINANCE_EVENTS.md
06_FINANCE_SECURITY.md
07_FINANCE_TEST_MATRIX.md
08_FINANCE_ADMIN_CONTROL.md

==================================================
67. ABSOLUTE RULES
==================================================

1. DO NOT build a demo.
2. DO NOT create fake payment success.
3. DO NOT trust frontend payment confirmation.
4. DO NOT use floating-point money.
5. DO NOT directly mutate balances.
6. DO NOT edit historical ledger entries.
7. DO NOT hardcode commissions.
8. DO NOT hardcode prices.
9. DO NOT hardcode tax rates.
10. DO NOT hardcode currencies into business logic.
11. DO NOT duplicate financial systems.
12. DO NOT couple the core to one payment provider.
13. DO NOT allow duplicate webhooks to duplicate money.
14. DO NOT allow payout above eligible earnings.
15. DO NOT allow refund above refundable amount.
16. DO NOT bypass authorization.
17. DO NOT expose sensitive financial information.
18. DO NOT break existing functionality.
19. DO NOT introduce unnecessary dependencies.
20. DO NOT invent financial/legal capabilities that require licensing.
21. Use licensed/compliant partners where required.
22. Preserve backward compatibility where possible.
23. Use migrations safely.
24. Write tests before declaring completion.
25. Audit everything financially sensitive.

==================================================
68. FINAL ARCHITECTURAL PRINCIPLE
==================================================

The final architecture must look conceptually like:

                    USAM PLATFORM
                          │
                    PRICING ENGINE
                          │
                     QUOTE ENGINE
                          │
                   CHECKOUT ENGINE
                          │
                 PAYMENT ABSTRACTION
                          │
             ┌────────────┴────────────┐
             │                         │
       PAYMENT PROVIDER          INTERNAL LEDGER
             │                         │
        SETTLEMENT              FINANCIAL ACCOUNTS
             │                         │
             └────────────┬────────────┘
                          │
                  ENGAGEMENT FINANCE
                          │
          ┌───────────────┼────────────────┐
          │               │                │
       MILESTONES       RETAINERS      SUBSCRIPTIONS
          │               │                │
          └───────────────┼────────────────┘
                          │
                    EARNINGS ENGINE
                          │
                    PAYOUT ENGINE
                          │
                  RECONCILIATION
                          │
                  FINANCIAL REPORTING
                          │
                 ADMIN CONTROL TOWER

And the financial system must connect to:

Identity
Trust/KYC
Provider Graph
Client/Business
Engagement Engine
Contracts
Projects
Milestones
Scope Changes
Outcome Verification
Risk
Disputes
Notifications
Analytics
Admin
AI Work Brain

The Finance Core must therefore be a PLATFORM-WIDE INFRASTRUCTURE LAYER, not an isolated payment feature.

Before modifying anything, inspect the existing implementation deeply, compare it against this specification, identify conflicts, preserve what is correct, refactor what is weak, remove unnecessary duplication, and implement only what is actually required.

Do not stop at architecture documents.

Implement the production-grade backend foundation, database models, services, APIs, events, state machines, validation, security, tests, admin controls, and frontend integration contracts required for this phase.