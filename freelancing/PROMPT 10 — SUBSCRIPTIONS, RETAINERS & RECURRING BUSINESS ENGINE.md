PROMPT 10 — SUBSCRIPTIONS, RETAINERS & RECURRING BUSINESS ENGINE

You are continuing the production implementation of the USAM platform.

This is NOT an MVP.
This is NOT a demo.
This is NOT a prototype.

USAM is intended to operate as a real production marketplace with real clients, freelancers, teams, companies, recurring contracts, recurring payments, recurring work, and financial obligations.

Your job is to AUDIT the existing implementation first, then implement, repair, integrate, and harden the complete Subscriptions + Retainers + Recurring Business Engine without breaking any existing frontend, backend, marketplace, project, financial, authentication, or navigation functionality.

============================================================
0. NON-NEGOTIABLE RULES
============================================================

1. DO NOT blindly rewrite existing code.
2. DO NOT create duplicate systems when an existing correct system already exists.
3. Inspect the current repository, database models, services, APIs, frontend routes, components, state management, payment architecture, order/project architecture, and existing financial architecture first.
4. Reuse correct existing architecture.
5. Repair incorrect architecture where necessary.
6. Remove redundant/conflicting implementations only after proving they are obsolete.
7. Preserve all existing valid functionality.
8. Do not break existing frontend pages or APIs.
9. Do not introduce fake production data.
10. Do not use hardcoded financial values.
11. Do not use floating-point arithmetic for money.
12. Do not store raw card/payment credentials.
13. Do not make AI a dependency for any subscription or retainer functionality.
14. AI integration must remain optional and provider-agnostic.
15. All recurring financial operations must be idempotent.
16. All payment-provider webhooks must be verified and safely replayable.
17. All financial mutations must be auditable.
18. Never silently modify historical financial records.
19. Historical invoices, charges, fees, taxes, payouts, and ledger records must remain immutable.
20. Corrections must happen through explicit reversal/adjustment records.
21. Every important operation must have loading, success, empty, error, and retry states.
22. Every user-facing flow must work on mobile and desktop.
23. RTL must work correctly.
24. Do not expose internal provider secrets or financial implementation details to normal users.
25. Do not label unfinished functionality as "coming soon", "demo", "placeholder", or "TODO".
26. Do not stop at UI implementation. This feature requires complete frontend + backend + database + financial integration.
27. Before implementation, research mature marketplace/subscription/retainer patterns and compare them against the existing USAM architecture.
28. Do not copy competitors blindly. Use research to identify missing capabilities and better architecture.
29. If a requirement conflicts with an existing architectural decision, analyze the conflict and choose the safer production architecture.
30. Do not ask unnecessary questions. Make architecture decisions based on the existing system and document them.

============================================================
1. FIRST: FULL EXISTING-SYSTEM AUDIT
============================================================

Before changing code, inspect:

BACKEND
- user/account models
- client/company models
- freelancer/team models
- project models
- order models
- contract models
- milestone models
- payment models
- invoice models
- transaction models
- ledger models
- wallet/balance models
- payout models
- refund models
- credit models
- notification models
- permissions
- Celery/background jobs
- scheduled tasks
- webhook handlers
- payment provider integrations
- existing financial services
- existing admin interfaces
- existing API serializers
- existing API permissions
- existing tests

FRONTEND
- pricing pages
- checkout
- project pages
- contract pages
- billing pages
- invoices
- wallet
- earnings
- transaction history
- company billing
- freelancer dashboard
- client dashboard
- notification center
- account settings
- navigation
- route guards
- existing subscription/retainer components
- existing design system

INFRASTRUCTURE
- PostgreSQL/database
- Redis
- Celery
- scheduled jobs
- email system
- storage
- payment providers
- webhook infrastructure
- monitoring/logging
- environment configuration

Create:

docs/subscriptions/
    10-audit.md
    10-gap-analysis.md
    10-existing-architecture.md
    10-data-model.md
    10-state-machines.md
    10-api-contract.md
    10-frontend-map.md
    10-admin-spec.md
    10-recurring-jobs.md
    10-testing-plan.md
    10-implementation-plan.md

The audit MUST explicitly classify every relevant capability as:

- EXISTS AND CORRECT
- EXISTS BUT INCOMPLETE
- EXISTS BUT INCORRECT
- DUPLICATED
- CONFLICTING
- MISSING
- NOT REQUIRED

Do not start implementing blindly before this audit.

============================================================
2. CORE BUSINESS CONCEPTS
============================================================

USAM must support two distinct recurring commercial models:

A. SUBSCRIPTIONS

Recurring access to a USAM product/service/platform capability.

Examples:
- company subscription
- freelancer premium plan
- team plan
- enterprise plan
- platform membership
- recurring SaaS/service access

B. RETAINERS

Recurring commercial relationships between a client/company and freelancer/team/agency.

Examples:
- monthly design retainer
- monthly development retainer
- marketing retainer
- consulting retainer
- maintenance retainer
- managed service retainer
- recurring project execution
- recurring service delivery

Do NOT mix these concepts.

A platform subscription is not the same thing as a freelancer retainer.

============================================================
3. SUBSCRIPTION ENGINE
============================================================

Implement a complete subscription domain.

Required entities where appropriate:

SubscriptionPlan
SubscriptionPlanVersion
Subscription
SubscriptionItem
SubscriptionPrice
SubscriptionFeature
SubscriptionEntitlement
SubscriptionUsage
SubscriptionCycle
SubscriptionPayment
SubscriptionInvoice
SubscriptionChange
SubscriptionPause
SubscriptionCancellation
SubscriptionDiscount
SubscriptionTax
SubscriptionEvent

Every subscription must have:

- owner
- plan
- plan version
- currency
- price
- billing interval
- billing anchor
- start date
- next billing date
- status
- trial information where applicable
- cancellation information
- pause information
- payment state
- tax state
- created_at
- updated_at

============================================================
4. SUBSCRIPTION BILLING INTERVALS
============================================================

Support configurable:

- weekly
- monthly
- quarterly
- semi-annual
- annual
- custom interval where architecturally justified

Do not hardcode only monthly/yearly.

Billing calculations must correctly handle:

- different month lengths
- leap years
- billing anchors
- timezone differences
- DST where relevant
- failed payments
- retries
- cancellation
- upgrades
- downgrades
- pauses
- resumptions

Never calculate billing dates using naive "30 days = one month" logic.

Use proper calendar-aware date calculations.

============================================================
5. SUBSCRIPTION PLAN ENGINE
============================================================

Admin must be able to create and manage:

- plan name
- description
- internal identifier
- public identifier
- price
- currency
- billing interval
- features
- limits
- entitlements
- usage limits
- overage rules
- trial period
- tax behavior
- availability
- target customer type
- active/inactive state

Examples of entitlement categories:

- number of active projects
- number of team members
- number of job postings
- advanced analytics
- company features
- storage
- platform tools
- premium support
- API usage
- marketplace capabilities

Do not hardcode feature access directly throughout the frontend.

Use an entitlement system.

Example conceptual model:

Plan
→ Features
→ Entitlements
→ User/Organization subscription
→ Effective entitlements

This allows plans to evolve without rewriting application logic.

============================================================
6. VERSIONED PRICING
============================================================

Never modify historical subscription pricing retroactively.

Use versioned plans/prices.

Example:

Plan v1
$10/month

Plan v2
$15/month

Existing customers may remain on v1.

New customers use v2.

Admin must be able to:

- create new versions
- schedule effective dates
- preserve old versions
- migrate customers explicitly
- preview billing impact

Historical invoices must always reference the exact price/version used.

============================================================
7. SUBSCRIPTION LIFECYCLE
============================================================

Implement a formal state machine.

Minimum states:

DRAFT
→ TRIALING
→ ACTIVE
→ PAST_DUE
→ PAUSED
→ CANCELED
→ EXPIRED

Additional states may be introduced if required.

Every state transition must:

- be validated
- be persisted
- create an audit/event record
- trigger required notifications
- trigger required financial operations
- be idempotent

Example:

ACTIVE
→ payment fails
→ PAST_DUE

PAST_DUE
→ payment succeeds
→ ACTIVE

PAST_DUE
→ retry exhaustion
→ CANCELED / EXPIRED according to configured policy

Do not scatter status changes across random controllers.

Use a dedicated domain/service layer.

============================================================
8. TRIALS
============================================================

Support configurable trials.

Admin can configure:

- trial duration
- eligible plans
- eligibility rules
- whether payment method is required
- what happens at trial expiration
- whether trial can be repeated
- cancellation behavior

Prevent abuse such as:

- unlimited repeated trials
- account deletion/recreation abuse where technically detectable
- duplicate active trials

Trial expiration must be handled by scheduled jobs.

============================================================
9. UPGRADE / DOWNGRADE
============================================================

Support:

- immediate upgrade
- next-cycle upgrade
- immediate downgrade
- next-cycle downgrade

Implement proper proration where applicable.

Example:

User has already paid for part of the month.

They upgrade halfway through.

The system must calculate:

unused old-plan value
+
remaining new-plan value
=
proration adjustment

Do not implement simplistic full-charge logic unless explicitly configured.

Every proration must generate auditable financial records.

============================================================
10. SUBSCRIPTION PAUSE
============================================================

Support configurable pause behavior:

- pause immediately
- pause at end of billing period
- pause for fixed duration
- indefinite pause where allowed

Define what happens to:

- access
- entitlements
- billing
- invoices
- scheduled payments
- usage
- credits

Do not leave these undefined.

============================================================
11. SUBSCRIPTION CANCELLATION
============================================================

Support:

- cancel immediately
- cancel at period end
- cancellation reason
- optional feedback
- administrative cancellation
- provider cancellation
- automatic cancellation after payment failures

Cancellation must not destroy historical records.

A canceled subscription must remain queryable.

============================================================
12. RETAINER ENGINE
============================================================

Build a dedicated Retainer domain.

A Retainer represents an ongoing commercial relationship between:

CLIENT/COMPANY
and
FREELANCER / TEAM / AGENCY / SERVICE PROVIDER

A retainer may be associated with:

- project
- service
- solution
- contract
- team
- individual freelancer

Required concepts:

Retainer
RetainerVersion
RetainerPeriod
RetainerDeliverable
RetainerMilestone
RetainerInvoice
RetainerPayment
RetainerUsage
RetainerCredit
RetainerAdjustment
RetainerPause
RetainerCancellation
RetainerEvent

============================================================
13. RETAINER PRICING MODELS
============================================================

Support multiple models.

A. FIXED MONTHLY RETAINER

Example:

$1,000/month

B. HOURLY RETAINER

Example:

$2,000 monthly budget
100 hours maximum

C. USAGE-BASED RETAINER

Example:

100 social posts/month

D. DELIVERABLE-BASED

Example:

20 designs/month

E. HYBRID

Example:

$1,000 base
+
additional hourly usage

F. MILESTONE-BASED RECURRING WORK

Example:

monthly recurring development milestone

The architecture must allow additional models later.

============================================================
14. RETAINER TERMS
============================================================

Every retainer must define:

- client
- provider
- service/project
- start date
- end date if applicable
- renewal behavior
- billing interval
- currency
- base amount
- usage limits
- included usage
- overage price
- platform fee
- tax
- payment schedule
- deliverables
- SLA where applicable
- cancellation policy
- notice period
- pause policy
- refund policy
- approval rules

All important terms must be versioned.

Do not overwrite historical terms.

============================================================
15. RETAINER PERIOD ENGINE
============================================================

A retainer is divided into billing/work periods.

Example:

Retainer:
$1,500/month

Period 1:
Jan 1 → Jan 31

Period 2:
Feb 1 → Feb 28

Period 3:
Mar 1 → Mar 31

Each period should independently track:

- opening
- usage
- deliverables
- approvals
- invoice
- payment
- fees
- tax
- provider earnings
- completion
- disputes
- adjustments

Historical periods must remain immutable after financial closure except through controlled adjustments.

============================================================
16. RETAINER USAGE TRACKING
============================================================

If the retainer contains usage:

Track:

- included quantity
- consumed quantity
- remaining quantity
- overage quantity
- overage price
- approved quantity
- disputed quantity

Never trust frontend usage values.

All financial usage must be validated server-side.

Example:

Included:
40 hours

Used:
45 hours

Overage:
5 hours

If overage is $30/hour:

Overage:
5 × $30 = $150

This must appear explicitly in the financial breakdown.

============================================================
17. RETAINER DELIVERABLES
============================================================

Support recurring deliverables.

Each deliverable may have:

- title
- description
- quantity
- due date
- status
- submission
- approval
- rejection
- revision
- evidence
- associated period
- associated payment

States:

PENDING
IN_PROGRESS
SUBMITTED
UNDER_REVIEW
APPROVED
REVISION_REQUESTED
REJECTED
CANCELED

Integrate with the existing project/workspace system rather than creating a disconnected work system.

============================================================
18. RETAINER APPROVAL
============================================================

Clients must be able to:

- review period
- review usage
- review deliverables
- approve
- request correction
- dispute
- accept invoice

Provider must be able to:

- submit work
- submit usage
- submit deliverables
- see approval status
- see earnings

Administrative users must be able to intervene through controlled permissions.

============================================================
19. RETAINER RENEWAL
============================================================

Support:

- automatic renewal
- manual renewal
- renewal with new terms
- non-renewal
- renewal reminder
- renewal failure

Renewal must create a new period/version rather than rewriting history.

============================================================
20. RETAINER PAUSE
============================================================

Support:

- client-requested pause
- provider-requested pause
- administrative pause
- scheduled pause

Define:

- billing behavior
- usage behavior
- deliverables
- deadlines
- access
- renewal date

Every pause/resume must be audited.

============================================================
21. RETAINER CANCELLATION
============================================================

Support:

- immediate cancellation
- end-of-period cancellation
- notice period
- mutual cancellation
- client cancellation
- provider cancellation
- admin cancellation

Calculate all outstanding:

- usage
- approved work
- unpaid invoices
- fees
- taxes
- credits
- refunds
- provider earnings

before final closure.

============================================================
22. PAYMENT INTEGRATION
============================================================

Integrate subscriptions and retainers with the financial architecture from PROMPT 09.

Do NOT create another payment system.

Use the existing:

- PaymentIntent
- Transaction
- Ledger
- Invoice
- Fee
- Tax
- Refund
- Payout
- Reconciliation

architecture.

Recurring billing must create proper financial records.

Example:

Client payment:
$1,000

Platform fee:
$100

Provider payable:
$900

The ledger must represent the complete financial movement.

============================================================
23. PAYMENT PROVIDER ABSTRACTION
============================================================

Do not hardwire business logic directly into Stripe/PayPal/Adyen/etc.

Create a provider abstraction.

Conceptually:

PaymentProvider
    create_customer()
    create_payment_method()
    create_payment_intent()
    create_recurring_payment()
    cancel_recurring_payment()
    refund_payment()
    create_payout()
    verify_webhook()
    retrieve_payment()
    retrieve_subscription()
    retrieve_invoice()

Then implement provider adapters.

The core USAM financial engine must remain provider-independent.

If multiple providers are supported:

Provider
→ Adapter
→ USAM Payment Service
→ Financial/Ledger Service

Never:

Frontend
→ Provider-specific business logic

============================================================
24. WEBHOOK ARCHITECTURE
============================================================

Recurring billing depends heavily on asynchronous provider events.

Implement:

- signature verification
- event ID
- provider ID
- received timestamp
- processing status
- retry count
- raw event metadata where safe
- processing result
- error state

Every webhook must be idempotent.

If the same event arrives 10 times:

It must produce the same final financial state as receiving it once.

Use unique constraints/idempotency keys.

Never rely solely on frontend redirects to confirm payment.

============================================================
25. RECURRING BILLING JOB ENGINE
============================================================

Use the existing background task infrastructure.

Required scheduled processes:

- upcoming invoice generation
- subscription billing
- retainer period creation
- retainer invoice generation
- payment retry
- trial expiration
- subscription renewal
- retainer renewal
- failed payment handling
- overdue invoice processing
- cancellation processing
- payout scheduling
- reconciliation
- stale transaction detection
- webhook retry
- notification reminders

Every scheduled job must be:

- idempotent
- retryable
- observable
- logged
- safe against concurrent execution

Use distributed locking where necessary.

Do not allow duplicate billing because two workers execute the same task.

============================================================
26. PAYMENT RETRY ENGINE
============================================================

Support configurable retry policies.

Example:

Attempt 1
→ immediate

Attempt 2
→ +2 days

Attempt 3
→ +5 days

Attempt 4
→ +7 days

After retry exhaustion:

configured action:
- cancel
- pause
- restrict access
- mark overdue
- administrative review

Do not hardcode retry policy.

============================================================
27. DUNNING
============================================================

Implement a complete dunning flow.

Notify customers about:

- upcoming payment
- failed payment
- retry scheduled
- final payment attempt
- subscription restriction
- cancellation

Notifications should exist through the existing notification system.

Support:

- in-app
- email
- optional future channels

Do not duplicate notification infrastructure.

============================================================
28. INVOICING
============================================================

Every recurring commercial event must integrate with invoices.

Subscription invoices:

- invoice number
- customer
- billing period
- plan
- line items
- subtotal
- discount
- fees
- taxes
- total
- currency
- payment status
- due date
- paid date

Retainer invoices:

- retainer
- period
- base fee
- usage
- overage
- deliverables where applicable
- adjustments
- platform fees
- taxes
- total

Invoices must preserve historical values.

============================================================
29. PRORATION
============================================================

Implement a reusable proration engine.

Support:

- upgrade
- downgrade
- quantity changes
- plan changes
- billing interval changes
- cancellation
- partial periods
- credits

All calculations must use exact monetary arithmetic.

Example conceptual calculation:

unused_old_value
+
new_plan_remaining_value
-
existing_credit
+
tax_difference
+
fee_difference

The final result must be auditable line-by-line.

============================================================
30. CREDITS
============================================================

Integrate with the financial credit system.

Credits may come from:

- refunds
- promotions
- administrative compensation
- subscription adjustments
- retainer adjustments

Credits must have:

- source
- amount
- currency
- issue date
- expiry date if applicable
- remaining amount
- restrictions
- status
- audit trail

Never create anonymous balance adjustments.

============================================================
31. DISCOUNTS / COUPONS
============================================================

Support configurable recurring discounts.

Examples:

- percentage
- fixed amount
- first cycle only
- first N cycles
- lifetime
- specific plan
- specific customer type
- campaign
- referral

Prevent:

- negative invoice totals
- stacking when not allowed
- expired coupons
- unauthorized reuse
- currency mismatch

============================================================
32. TAX ENGINE
============================================================

Do not hardcode tax rates.

Use the financial tax architecture.

Recurring transactions must calculate taxes based on configurable:

- jurisdiction
- customer profile
- seller/provider profile
- product/service category
- tax status
- effective date

Every invoice must preserve the tax calculation used at that time.

============================================================
33. MARKETPLACE SETTLEMENT
============================================================

For retainers:

Client pays.

Funds become associated with the commercial obligation.

USAM calculates:

gross amount
- applicable platform fee
- payment fee where applicable
- taxes
- refunds
- adjustments
=
provider payable amount

Provider payout must occur according to configured settlement rules.

Do not represent funds as provider earnings before the financial conditions are actually satisfied.

============================================================
34. HOLDS / RESERVES
============================================================

If the marketplace requires payment holds:

Implement a proper financial hold model.

A hold must define:

- source transaction
- amount
- currency
- reason
- creation time
- release conditions
- expiration
- released amount
- remaining amount
- status

Do not call this legally "escrow" unless the actual legal/payment architecture supports escrow.

Use neutral terminology such as:

payment hold
settlement hold
platform-held funds

unless legally verified otherwise.

============================================================
35. REFUNDS
============================================================

Support:

- full refund
- partial refund
- invoice-level refund
- payment-level refund
- credit instead of cash refund where policy permits

Refunds must update:

- payment
- invoice
- ledger
- provider
- customer balance
- provider payable
- platform revenue
- tax treatment
- payout state where necessary

Never simply set:

payment.status = refunded

without financial reconciliation.

============================================================
36. CHARGEBACKS / DISPUTES
============================================================

Support financial states for:

- dispute opened
- dispute evidence
- dispute won
- dispute lost
- chargeback
- chargeback reversal

Integrate with the ledger.

A chargeback must not silently modify balances.

Represent financial consequences explicitly.

============================================================
37. BALANCE PROTECTION
============================================================

Prevent:

- double charges
- double credits
- double refunds
- double payouts
- negative provider balances unless explicitly supported
- duplicate invoice generation
- duplicate renewal
- duplicate period creation

Use:

- database constraints
- unique identifiers
- idempotency keys
- database transactions
- row locking where appropriate
- distributed locks for scheduled operations

============================================================
38. FINANCIAL STATE MACHINE
============================================================

Create formal state machines for:

Subscription
Retainer
RetainerPeriod
Invoice
Payment
Refund
Payout
Credit
Dispute

Document:

- allowed transitions
- forbidden transitions
- transition triggers
- side effects
- financial consequences
- notifications

Do not allow arbitrary status mutation through serializers/controllers.

============================================================
39. FRONTEND — CUSTOMER SUBSCRIPTIONS
============================================================

Build/review:

/pricing
/plans
/subscription
/subscription/manage
/subscription/billing
/subscription/invoices
/subscription/payment-method
/subscription/usage

If routes already exist, integrate instead of duplicating.

Subscription UI must show:

- current plan
- billing interval
- price
- next billing date
- included features
- usage
- payment status
- invoices
- payment method summary
- upgrade
- downgrade
- pause
- cancel
- resume
- billing history

============================================================
40. FRONTEND — RETAINERS
============================================================

Build/review:

/retainers
/retainers/:id
/retainers/:id/overview
/retainers/:id/period
/retainers/:id/work
/retainers/:id/usage
/retainers/:id/invoices
/retainers/:id/payments
/retainers/:id/settings

The exact routing can follow the existing application architecture.

Retainer dashboard should clearly display:

- status
- client/provider
- monthly amount
- next billing date
- current period
- included usage
- consumed usage
- remaining usage
- overage
- deliverables
- invoice
- payment state
- earnings
- activity
- documents/contract
- cancellation/pause options

============================================================
41. CLIENT RETAINER EXPERIENCE
============================================================

Client must be able to:

- create/request retainer
- review terms
- accept terms
- add payment method
- approve recurring payment
- view current period
- review usage
- review deliverables
- approve work
- view invoice
- pay
- dispute
- pause
- cancel
- renew
- view history

============================================================
42. PROVIDER RETAINER EXPERIENCE
============================================================

Freelancer/team/provider must be able to:

- receive retainer proposal
- accept/reject
- review terms
- view current period
- submit work
- report usage
- submit deliverables
- track approval
- view gross earnings
- view platform fees
- view net earnings
- view payout state
- request changes where supported
- pause/cancel according to policy

============================================================
43. RETAINER CREATION FLOW
============================================================

Build a structured flow:

1. Select client
2. Select service/project
3. Define scope
4. Define pricing
5. Define billing interval
6. Define usage
7. Define deliverables
8. Define overage
9. Define payment terms
10. Define cancellation terms
11. Review
12. Send proposal
13. Client acceptance
14. Payment authorization
15. Retainer activation
16. First period creation

Every step must validate before progressing.

============================================================
44. RETAINER PROPOSAL
============================================================

Proposal must show:

- provider
- client
- scope
- pricing
- billing frequency
- included work
- usage limits
- overage
- platform fees where applicable
- taxes
- estimated total
- cancellation policy
- renewal policy
- start date
- payment requirements

Both parties must see exactly what they are agreeing to.

============================================================
45. BILLING PREVIEW
============================================================

Before activation or modification, show:

Current amount
New amount
Proration
Discount
Platform fee
Payment fee where applicable
Tax
Credit
Total

Never hide financial changes.

============================================================
46. CUSTOMER BILLING PORTAL
============================================================

Create/review a unified billing center.

It should contain:

Subscriptions
Retainers
Invoices
Payments
Refunds
Credits
Payment Methods
Billing Profile
Tax Information
Transaction History

Avoid creating five unrelated billing systems.

============================================================
47. PROVIDER EARNINGS
============================================================

Provider financial dashboard should distinguish:

- gross retainer revenue
- platform fees
- payment processing fees if applicable
- taxes
- refunds
- adjustments
- pending earnings
- available earnings
- paid earnings

Do not display gross revenue as withdrawable earnings.

============================================================
48. ADMIN — SUBSCRIPTION MANAGEMENT
============================================================

Admin must be able to:

- create plans
- edit future plan versions
- activate/deactivate plans
- configure pricing
- configure billing interval
- configure entitlements
- configure trial
- configure discounts
- inspect subscribers
- inspect billing
- pause/cancel subscriptions
- review failed payments
- inspect churn
- issue controlled credits
- inspect invoices
- inspect payment history

Sensitive financial actions must be permission-controlled and audited.

============================================================
49. ADMIN — RETAINER MANAGEMENT
============================================================

Admin must be able to:

- search retainers
- filter by status
- inspect client/provider
- inspect terms
- inspect periods
- inspect usage
- inspect invoices
- inspect payments
- inspect fees
- inspect provider earnings
- pause
- cancel
- intervene in disputes
- issue controlled adjustments
- inspect financial history

Administrative adjustments must require:

- reason
- actor
- timestamp
- amount
- currency
- affected entity
- financial reference
- audit record

============================================================
50. ADMIN — RECURRING BILLING DASHBOARD
============================================================

Create finance/admin metrics:

- active subscriptions
- MRR
- ARR where meaningful
- new subscriptions
- cancellations
- churn
- failed recurring payments
- recovered payments
- active retainers
- retainer revenue
- outstanding invoices
- upcoming billing
- refunds
- disputes
- provider payable
- platform revenue

All metrics must be derived from authoritative financial data.

Do not build fake counters from frontend state.

============================================================
51. ANALYTICS
============================================================

Support:

Subscription:

- MRR
- ARR
- churn
- retention
- upgrades
- downgrades
- trial conversion
- failed payment rate

Retainers:

- active retainers
- new retainers
- canceled retainers
- average retainer value
- average duration
- renewal rate
- usage utilization
- overage revenue
- provider earnings
- client spend

Financial metrics must reconcile with the ledger.

============================================================
52. NOTIFICATIONS
============================================================

Integrate with existing notifications.

Events include:

- subscription created
- trial ending
- payment upcoming
- payment succeeded
- payment failed
- payment retry
- subscription paused
- subscription canceled
- subscription resumed
- retainer proposed
- retainer accepted
- retainer rejected
- retainer period opened
- work submitted
- approval required
- invoice issued
- invoice overdue
- payment received
- payout available
- renewal upcoming
- renewal completed
- retainer canceled

Do not duplicate notification infrastructure.

============================================================
53. EMAIL TEMPLATES
============================================================

Create production-quality email templates for recurring billing events.

Templates must support:

- English
- Arabic
- RTL
- dynamic currency
- dynamic dates
- invoice numbers
- secure links
- branding

Do not hardcode USAM text into business logic.

============================================================
54. API ARCHITECTURE
============================================================

Follow the existing API architecture.

Existing convention:

/api/v1/

Maintain the standard response envelope:

{
    success,
    data,
    message,
    errors
}

Use pagination consistently.

Do not create a second API style.

Conceptual resources:

/api/v1/subscriptions/
/api/v1/subscription-plans/
/api/v1/subscription-invoices/
/api/v1/subscription-usage/

/api/v1/retainers/
/api/v1/retainers/{id}/periods/
/api/v1/retainers/{id}/usage/
/api/v1/retainers/{id}/deliverables/
/api/v1/retainers/{id}/invoices/
/api/v1/retainers/{id}/payments/

/api/v1/billing/
/api/v1/billing/invoices/
/api/v1/billing/payments/
/api/v1/billing/credits/

Use the existing naming conventions if they differ.

============================================================
55. API SECURITY
============================================================

Enforce:

- authentication
- authorization
- ownership checks
- company membership checks
- provider/client role checks
- object-level permissions
- admin permissions
- rate limiting
- idempotency

Never allow a client to access another client's:

- subscription
- retainer
- invoice
- payment
- usage
- financial records

Never rely only on frontend route protection.

============================================================
56. DATABASE INTEGRITY
============================================================

Use:

- foreign keys
- unique constraints
- indexes
- check constraints
- transaction boundaries
- appropriate decimal/integer money representation
- immutable financial references
- audit records

Index high-volume fields:

- customer
- provider
- status
- next_billing_at
- invoice_number
- payment_id
- provider_event_id
- created_at
- currency

Review query performance.

============================================================
57. CONCURRENCY
============================================================

Assume multiple workers may process:

- the same subscription
- the same retainer
- the same invoice
- the same webhook
- the same payment
- the same renewal

Implement safe concurrency.

Example:

Two workers attempt renewal simultaneously.

Result must be:

ONE renewal.

Not:

TWO invoices
TWO payment attempts
TWO ledger entries

============================================================
58. FRONTEND ARCHITECTURE
============================================================

Follow existing frontend architecture.

Use:

- service layer
- TanStack Query
- React Hook Form
- Zod
- existing design system
- existing auth state
- existing notifications
- existing routing
- existing components

Do not put API calls directly inside UI components.

Use:

subscriptionService
retainerService
billingService

or equivalent existing architecture.

============================================================
59. UX REQUIREMENTS
============================================================

Recurring billing UX must clearly communicate:

- what the customer pays
- when they pay
- what they receive
- what renews automatically
- what happens after cancellation
- what happens after failed payment
- what is refundable
- what is non-refundable where policy applies
- usage
- overage
- taxes
- fees

Avoid confusing financial language.

Use clear confirmation screens before:

- activation
- upgrade
- downgrade
- cancellation
- pause
- renewal
- payment
- refund

============================================================
60. ACCESSIBILITY
============================================================

All recurring billing UI must support:

- keyboard navigation
- screen readers
- visible focus
- proper labels
- accessible dialogs
- accessible tables
- accessible errors
- accessible confirmation states
- sufficient contrast
- RTL

Do not use color alone to communicate payment status.

============================================================
61. MOBILE UX
============================================================

Test:

- pricing
- checkout
- subscription management
- retainer dashboard
- invoice pages
- billing history
- usage dashboards
- approval flows

on mobile.

Tables must transform appropriately instead of overflowing.

============================================================
62. PERFORMANCE
============================================================

Optimize:

- subscription lists
- retainer lists
- invoices
- transaction history
- admin finance screens

Use:

- pagination
- server-side filtering
- indexed queries
- selective fields
- caching where safe
- background processing

Do not load thousands of financial records into the browser.

============================================================
63. AUDIT LOGGING
============================================================

Every sensitive recurring-billing action must be auditable.

Examples:

- plan created
- plan version changed
- subscription created
- subscription upgraded
- subscription downgraded
- subscription paused
- subscription canceled
- retainer created
- retainer modified
- retainer paused
- retainer canceled
- invoice generated
- payment attempted
- payment succeeded
- payment failed
- refund created
- credit issued
- administrative adjustment

Audit record:

actor
action
entity
entity_id
before
after
timestamp
request/context identifier
reason where required

Never log secrets or card data.

============================================================
64. OPEN-SOURCE / FREE TECHNOLOGY REVIEW
============================================================

Before introducing new dependencies, inspect the existing stack.

Prefer mature open-source libraries for:

- date handling
- money arithmetic
- PDF invoice generation
- background jobs
- validation
- database tooling
- testing
- observability

But do NOT add a library simply because it is free.

Evaluate:

- maintenance
- security
- license
- compatibility
- community
- production maturity
- performance

Payment rails themselves are not assumed to be free.

============================================================
65. OBSERVABILITY
============================================================

Track:

- recurring billing job success/failure
- renewal failures
- payment failures
- webhook failures
- duplicate-event prevention
- invoice generation
- retainer period generation
- payout failures
- reconciliation exceptions

Use structured logs.

Never log:

- card numbers
- CVV
- payment secrets
- provider API secrets
- authentication tokens

============================================================
66. TESTING — MANDATORY
============================================================

Create comprehensive tests.

UNIT TESTS

- billing date calculation
- proration
- discounts
- tax
- fee calculation
- usage calculation
- overage
- invoice totals
- credit application
- subscription transitions
- retainer transitions

FINANCIAL TESTS

- double-entry correctness
- refund
- partial refund
- failed payment
- recovered payment
- cancellation
- upgrade
- downgrade
- credit
- negative balance prevention

INTEGRATION TESTS

- payment provider
- webhook
- invoice generation
- recurring billing
- payout
- reconciliation

SECURITY TESTS

- unauthorized subscription access
- unauthorized retainer access
- unauthorized invoice access
- IDOR
- admin permission escalation
- webhook forgery
- replay attack
- duplicate request

CONCURRENCY TESTS

- duplicate renewal
- duplicate webhook
- duplicate payment
- duplicate invoice
- simultaneous cancellation/payment

FRONTEND TESTS

- pricing
- checkout
- subscription management
- retainer creation
- approval
- cancellation
- invoice
- payment failure
- mobile layout

============================================================
67. FAILURE SCENARIOS
============================================================

Explicitly test:

1. Payment succeeds but frontend crashes.
2. Payment succeeds but webhook arrives late.
3. Webhook arrives twice.
4. Webhook arrives out of order.
5. Payment provider is unavailable.
6. Invoice creation fails.
7. Ledger transaction fails.
8. Renewal job crashes halfway.
9. Provider payout fails.
10. Customer cancels during renewal.
11. Customer upgrades during billing.
12. Customer downgrades during billing.
13. Retainer is canceled with unpaid work.
14. Refund occurs after provider payout.
15. Chargeback occurs after provider payout.
16. Tax configuration changes.
17. Currency changes.
18. Worker executes the same job twice.
19. Client refreshes checkout multiple times.
20. Network request is retried.
21. Browser closes during payment.
22. Subscription payment method expires.
23. Retainer period contains disputed usage.
24. Invoice becomes overdue.
25. Credit expires.

For each scenario define:

expected database state
expected financial state
expected ledger state
expected provider state
expected UI state
expected notifications

============================================================
68. DATA MIGRATION
============================================================

If subscription/retainer functionality already exists:

DO NOT destroy production data.

Create a migration strategy.

Identify:

- legacy subscriptions
- legacy recurring payments
- legacy retainers
- legacy invoices
- legacy contracts
- duplicate records
- inconsistent states

Create migration scripts only where required.

Every migration must be:

- reversible where realistically possible
- tested
- idempotent
- documented

============================================================
69. NO AI DEPENDENCY
============================================================

The complete recurring engine must function without:

- GPT
- Claude
- Gemini
- Bedrock
- any AI model

AI may later provide:

- subscription recommendations
- pricing recommendations
- churn prediction
- retainer recommendations
- financial explanations

But none of those are required for the core system.

Create clean service interfaces so AI can be plugged in later.

============================================================
70. DOCUMENTATION
============================================================

Create/update:

docs/subscriptions/10-audit.md
docs/subscriptions/10-gap-analysis.md
docs/subscriptions/10-data-model.md
docs/subscriptions/10-state-machines.md
docs/subscriptions/10-api-contract.md
docs/subscriptions/10-frontend-map.md
docs/subscriptions/10-admin-spec.md
docs/subscriptions/10-recurring-jobs.md
docs/subscriptions/10-testing-plan.md
docs/subscriptions/10-security.md
docs/subscriptions/10-implementation-plan.md
docs/subscriptions/10-go-live-checklist.md

Documentation must reflect the actual implemented architecture.

Do not write documentation claiming features exist if they do not.

============================================================
71. IMPLEMENTATION ORDER
============================================================

Implement in this order:

PHASE 1
Audit existing architecture.

PHASE 2
Finalize subscription and retainer domain model.

PHASE 3
Implement/version pricing and entitlement architecture.

PHASE 4
Implement subscription lifecycle.

PHASE 5
Implement retainer lifecycle.

PHASE 6
Integrate recurring invoices.

PHASE 7
Integrate payment provider abstraction.

PHASE 8
Integrate financial ledger.

PHASE 9
Implement recurring billing jobs.

PHASE 10
Implement retries/dunning.

PHASE 11
Implement refunds/credits/adjustments.

PHASE 12
Implement tax/fee integration.

PHASE 13
Implement frontend subscription experience.

PHASE 14
Implement frontend retainer experience.

PHASE 15
Implement customer billing center.

PHASE 16
Implement provider earnings.

PHASE 17
Implement admin finance controls.

PHASE 18
Implement analytics/reporting.

PHASE 19
Implement notifications/email.

PHASE 20
Run complete tests.

PHASE 21
Run security/concurrency/reconciliation audit.

PHASE 22
Remove redundant/conflicting code.

PHASE 23
Production hardening.

============================================================
72. FINAL ACCEPTANCE CRITERIA
============================================================

This task is complete ONLY when:

[ ] Subscription engine exists.
[ ] Retainer engine exists.
[ ] Plans are versioned.
[ ] Prices are versioned.
[ ] Entitlements are centralized.
[ ] Subscription lifecycle is enforced.
[ ] Retainer lifecycle is enforced.
[ ] Billing intervals work correctly.
[ ] Calendar-aware billing dates work.
[ ] Proration works.
[ ] Discounts work.
[ ] Credits work.
[ ] Taxes integrate correctly.
[ ] Invoices work.
[ ] Payment provider abstraction exists.
[ ] Webhooks are verified.
[ ] Webhooks are idempotent.
[ ] Recurring billing is idempotent.
[ ] Payment retries work.
[ ] Dunning works.
[ ] Refunds work.
[ ] Chargebacks/disputes are represented.
[ ] Ledger integration is correct.
[ ] Provider earnings are accurate.
[ ] Payout integration is correct.
[ ] Retainer usage works.
[ ] Retainer deliverables work.
[ ] Retainer approvals work.
[ ] Retainer renewal works.
[ ] Subscription cancellation works.
[ ] Retainer cancellation works.
[ ] Customer billing center works.
[ ] Provider earnings dashboard works.
[ ] Admin finance controls work.
[ ] Audit logging works.
[ ] Permissions work.
[ ] Mobile UX works.
[ ] RTL works.
[ ] Accessibility works.
[ ] Tests cover financial edge cases.
[ ] Concurrency is tested.
[ ] Duplicate billing is prevented.
[ ] Historical financial records are immutable.
[ ] No raw payment credentials are stored.
[ ] No AI dependency exists.
[ ] No fake financial data is used in production.
[ ] No duplicate billing architecture remains.
[ ] Existing marketplace functionality remains intact.
[ ] Existing project/workspace functionality remains intact.
[ ] Existing financial architecture remains the single source of truth.
[ ] Documentation matches actual implementation.

============================================================
73. FINAL REPORT
============================================================

At the end, produce:

1. WHAT ALREADY EXISTED
2. WHAT WAS CORRECT
3. WHAT WAS INCORRECT
4. WHAT WAS MISSING
5. WHAT WAS REUSED
6. WHAT WAS MODIFIED
7. WHAT WAS REMOVED
8. WHAT WAS CREATED
9. DATABASE CHANGES
10. API CHANGES
11. FRONTEND CHANGES
12. FINANCIAL CHANGES
13. BACKGROUND JOBS
14. PAYMENT PROVIDER CHANGES
15. SECURITY CHANGES
16. TEST RESULTS
17. CONCURRENCY TEST RESULTS
18. RECONCILIATION RESULTS
19. REMAINING RISKS
20. PRODUCTION GO-LIVE CHECKLIST

Do not claim completion based on files merely existing.

Verify actual behavior.

The final implementation must be a coherent production system, not a collection of disconnected pages and APIs.

Most importantly:

DO NOT BUILD AN MVP.

BUILD THE COMPLETE PRODUCTION-GRADE SUBSCRIPTIONS + RETAINERS + RECURRING BUSINESS ENGINE AND INTEGRATE IT WITH THE EXISTING USAM MARKETPLACE AND FINANCIAL ARCHITECTURE.