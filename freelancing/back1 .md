USAM — PRODUCTION PLATFORM MASTER AUDIT & BACKEND COMPLETION COMMAND
ROLE

You are working on USAM, a production commercial platform that will launch to real customers.

This is NOT:

a demo
an MVP
a prototype
a proof of concept
a temporary mock
a frontend-only exercise
a collection of disconnected pages

This is the final production product architecture.

Real users, freelancers, clients, businesses and enterprises will use it.

Therefore every feature must be designed as a real production capability.

1. PRIMARY MISSION

Your mission is to:

Audit the complete existing repository.
Audit the existing frontend.
Audit all backend code.
Audit all APIs.
Audit database/schema/migrations.
Audit authentication and authorization.
Audit services and integrations.
Audit all existing engines.
Audit all existing pages.
Audit all frontend/backend connections.
Compare the implementation against ALL USAM specification files.
Identify everything missing.
Identify everything incorrectly implemented.
Identify duplicated/conflicting functionality.
Identify fake/mock/demo-only implementations.
Identify frontend-only features with no real backend.
Identify backend features with no frontend.
Identify broken integrations.
Identify missing business rules.
Identify missing financial logic.
Identify missing security controls.
Identify missing admin controls.
Identify missing operational capabilities.
Identify missing production infrastructure.
Identify useful open-source components that should be integrated.
Implement/rework what is required.
Remove obsolete/conflicting code.
Keep the architecture clean and coherent.
Produce a final implementation/status report.
2. ABSOLUTE PRODUCT RULE

The platform must be treated as:

PRODUCTION / MARKET-READY

Never write:

"demo"
"prototype"
"MVP placeholder"
"future mock"
"temporary implementation"
"fake payment"
"fake production data"
"coming soon"

inside the production product unless the feature is genuinely disabled behind an internal feature flag and the UI is intentionally designed for unavailable functionality.

Do not create fake functionality simply to make the UI appear complete.

If a feature exists in the frontend but is not actually implemented:

MARK IT AS INCOMPLETE AND BUILD THE REQUIRED BACKEND.

3. SOURCE OF TRUTH

Read all files in:

USAM_PLATFORM_MASTER/

before implementation.

These documents represent the agreed product architecture.

Do not create a new architecture that contradicts them.

If two requirements conflict:

Identify the conflict.
Determine which architecture is canonical.
Preserve the higher-level domain model.
Remove duplication.
Document the resolution.
Update the relevant specification file.

Never silently create two systems that solve the same problem differently.

4. EXISTING REPOSITORY FIRST

Before writing code, inspect:

frontend/
backend/
apps/
services/
packages/
database/
migrations/
infra/
docker/
scripts/
tests/
docs/
.env*
package.json
pnpm-workspace.yaml
turbo.json
docker-compose*
README*

and all equivalent project structures.

Determine the actual architecture.

Do not assume:

NestJS
Django
FastAPI
PostgreSQL
Redis
REST
GraphQL
microservices

until the repository proves it.

If an existing backend architecture is good, extend it.

Do NOT rewrite a working production architecture simply because another technology is fashionable.

5. CORE USAM ARCHITECTURE

The canonical system is:

USER / ORGANIZATION
        │
        ▼
IDENTITY + TRUST
        │
        ▼
PROBLEM DISCOVERY
        │
        ▼
SOLUTION ROUTER
        │
        ▼
SOLUTION ARCHITECT
        │
        ▼
TALENT / SERVICE / SOLUTION / OUTCOME GRAPHS
        │
        ▼
MATCHING + PRICING + TEAM COMPOSER
        │
        ▼
ENGAGEMENT ENGINE
        │
        ▼
CONTRACT + FINANCE
        │
        ▼
EXECUTION ENGINE
        │
        ▼
QA + RISK + HUMAN REVIEW
        │
        ▼
OUTCOME VERIFICATION
        │
        ▼
PROOF OF WORK
        │
        ▼
REPUTATION
        │
        ▼
REPEAT WORK / RETAINER / RE-MATCHING
        │
        ▼
LEARNING / PLATFORM INTELLIGENCE

This is the core product loop.

6. CORE PLATFORM LAYERS

Build and maintain these layers:

Layer 1 — Identity
User
Account
Organization
Workspace
Provider
Team
Company
Enterprise
Membership
Roles
Permissions
Sessions
Authentication
MFA
Verification
Layer 2 — Trust
Identity verification
Company verification
Professional verification
Skill verification
Evidence verification
Fraud detection
Risk scoring
Device/session signals
Reputation
Reliability
Disputes
Moderation
Layer 3 — Discovery
Search
Semantic search
Filters
Categories
Skills
Industries
Expertise
Services
Solutions
Outcomes
Teams
Experts
Saved searches
Recommendations
Layer 4 — Problem Intelligence
Problem intake
Goal intake
Requirement elicitation
Clarification
Scope discovery
Constraints
Budget
Timeline
Priority
Success criteria
Existing project analysis
Layer 5 — Solution Intelligence
Solution Router
Solution Architect
Engagement recommendation
Person vs Service vs Team vs Solution vs Managed Outcome
Required skills
Required roles
Estimated complexity
Scope
Deliverables
Milestones
Risks
Dependencies
Layer 6 — Marketplace Graphs
Talent Graph

Tracks:

people
skills
expertise
evidence
experience
projects
outcomes
reputation
availability
pricing
Service Graph

Tracks:

services
packages
deliverables
pricing
providers
evidence
demand
performance
Solution Graph

Tracks:

business goals
solution patterns
required roles
required services
estimated cost
timeline
success rate
Outcome Graph

Tracks:

target outcome
baseline
expected result
achieved result
evidence
quality
business impact
7. PROVIDER MODEL

Never create separate incompatible systems for:

Freelancer
Specialist
Expert
Consultant
Team
Agency
Company
Vendor

Use:

PROVIDER
│
├── Individual
│   ├── Freelancer
│   ├── Specialist
│   ├── Expert
│   └── Consultant
│
├── Team / Squad
├── Agency
└── Company / Vendor

All providers share:

Profile
Verification
Skills
Evidence
Services
Pricing
Availability
Reputation
Performance
Contracts
Delivery
Payouts

Only capabilities and permissions differ.

8. ENGAGEMENT MODEL

Do NOT mix:

Platform Plan

What the user pays for access to USAM.

Examples:

Free
Starter
Business
Enterprise
Freelancer Pro
Customer Package

What a customer buys.

Examples:

Basic
Standard
Premium
Custom
Solution Package

A multi-service outcome.

Examples:

MVP Launch
E-commerce Launch
AI Support Automation
Engagement Type

How work is performed.

Examples:

Hire Talent
Buy Service
Consultation
Custom Project
Team
Managed Outcome
Retainer
Existing Project Continuation

These MUST remain separate entities.

9. ENGAGEMENT ENGINE

The Engagement Engine manages the lifecycle:

Draft
→ Discovery
→ Scope
→ Quote
→ Proposal
→ Negotiation
→ Contract
→ Funding
→ Active
→ Milestones
→ Delivery
→ Review
→ Acceptance
→ Completion
→ Payment Release
→ Proof
→ Reputation

Also support:

pause
cancellation
change order
dispute
replacement
recovery
restart
extension
retainer conversion
10. CONTRACT ENGINE

Must support:

parties
scope
deliverables
milestones
payment
timeline
acceptance criteria
responsibilities
IP terms
cancellation
change requests
dispute terms
versioning
audit trail
signatures/acceptance

Never mutate historical contract state destructively.

Use versioned records.

11. FINANCE ENGINE

This is one of the most important backend components.

DO NOT build finance as:

price = 100

Build a proper financial domain.

Must support:

Pricing
base price
package price
provider price
platform fee
client fee
discounts
coupons
taxes
FX
urgency
complexity
geography
add-ons
retainers
enterprise pricing
negotiated pricing
12. PRICE BOOK

Admin must control:

Currency
Country
Category
Service
Package
Provider
Plan
Fee
Tax
Discount
Commission
Minimum
Maximum

Use versioned pricing rules.

Never silently overwrite historical pricing.

Every transaction must reference the exact pricing version used.

13. PLATFORM REVENUE ENGINE

USAM must be able to earn from multiple models.

Potential revenue:

Marketplace Take Rate

Example:

Client pays $1,000

Provider receives $850

USAM earns $150

Actual percentage must be configurable by admin.

Client Service Fee

Optional configurable fee.

Freelancer Pro

Subscription.

Business Plans

Monthly/yearly subscription.

Enterprise

Custom:

platform fee
managed service fee
workforce fee
vendor management fee
usage fee
Managed Outcomes

USAM may earn:

Client Price
-
Provider Cost
-
Operational Cost
=
Managed Margin
Retainers

Recurring platform fee / take rate.

Future
API
White label
AI infrastructure
enterprise integrations
workforce intelligence
14. FINANCIAL LEDGER

Build an internal ledger.

Prefer double-entry accounting concepts.

Track:

Customer Receivable
Platform Revenue
Provider Payable
Platform Fees
Taxes
Refunds
Chargebacks
Adjustments
Payouts
Escrow/held funds

Every financial movement must have:

transaction ID
ledger entries
currency
amount
source
destination
timestamp
status
reference
idempotency key
audit trail

Never calculate financial truth from UI state.

15. PAYMENT PROVIDER ABSTRACTION

Payment integration comes later, but the architecture must be built NOW.

Create:

PaymentProvider

interface.

It must support adapters such as:

StripeAdapter
PaymobAdapter
RegionalPaymentAdapter
FutureProviderAdapter

Do NOT hardcode Stripe/Paymob logic into business entities.

The rest of the platform communicates with:

PaymentService

not directly with a provider.

Payment provider is an implementation detail.

16. PAYMENT FLOW

The final system must support:

Customer
↓
Checkout
↓
Payment Intent
↓
Payment Provider
↓
Payment Confirmation
↓
Funds Held / Authorized
↓
Engagement
↓
Milestone
↓
Acceptance
↓
Release
↓
Provider Balance
↓
Payout

Also:

failed payment
retry
refund
partial refund
chargeback
dispute
payout failure
payout retry
reconciliation
17. MONEY SAFETY

Financial actions require:

idempotency
authorization
audit logging
reconciliation
immutable ledger
transaction state machine
webhook verification
duplicate protection
retry handling
provider event mapping

NEVER trust a browser callback as proof of payment.

18. ADMIN PRICE CONTROL

Admin dashboard must allow platform owner to configure:

Platform Fees
default commission
provider-specific commission
category-specific commission
country-specific commission
plan-specific commission
enterprise pricing
managed outcome margin
Packages
create
edit
activate
deactivate
archive
version
price
currency
tax
discount
limits
included features
Add-ons

Full CRUD.

19. CURRENCY ENGINE

Do NOT hardcode currency.

Create:

Currency
CurrencyRate
Price
Money
MoneyAmount
FXRate

Store money as:

minor units + currency code

Example:

1000 EGP

should not be stored as an uncontrolled floating-point value.

20. ADMIN CONTROL TOWER

The owner/admin dashboard must provide complete operational visibility.

Main sections:

Overview
Users
Providers
Clients
Businesses
Enterprise
Organizations
Talent
Services
Solutions
Teams
Projects
Contracts
Finance
Payments
Payouts
Pricing
Packages
Subscriptions
Coupons
Transactions
Disputes
Refunds
Verification
Trust & Safety
Fraud/Risk
Moderation
Support
Notifications
Content
Search
Matching
Analytics
Marketplace Health
AI
Feature Flags
System
Audit Logs
21. ADMIN DASHBOARD — OVERVIEW

Show:

users
active users
new users
providers
active clients
active businesses
enterprise accounts
active projects
completed projects
GMV
platform revenue
provider payouts
take rate
refund volume
dispute rate
conversion
retention
repeat clients
retainers
no-match rate
successful outcomes

Time filters:

today
7d
30d
90d
custom
22. ADMIN USER CONTROL

Admin must be able to:

search users
filter
view profile
view organizations
view activity
view verification
suspend
restore
restrict
verify
revoke verification
reset security workflow
manage roles
view sessions
view risk signals
view financial status
view disputes

Dangerous actions must require confirmation and audit logging.

23. ADMIN PROVIDER CONTROL

Admin:

approve provider
reject provider
verify skills
verify evidence
change provider status
review performance
inspect complaints
inspect projects
inspect payouts
restrict visibility
suspend provider
manage categories
feature provider
remove provider from recommendations
24. ADMIN MARKETPLACE CONTROL

Control:

categories
skills
industries
services
packages
solutions
outcomes
teams
featured items
ranking rules
visibility
moderation
quality thresholds
25. ADMIN MATCHING CONTROL

Admin must be able to configure:

ranking weights
verification weight
relevance weight
experience
outcome history
availability
price fit
geography
language
reliability
risk

But changes must be:

versioned
audited
reversible
26. ADMIN FEATURE FLAGS

Create platform feature flags.

Examples:

new_search
team_composer
managed_outcomes
retainers
enterprise_workforce
new_checkout
dalel
ai_matching
dynamic_pricing

Support:

global
role
organization
percentage rollout
environment
country
27. ADMIN AUDIT LOG

Every sensitive action:

Admin
Action
Target
Before
After
Reason
Timestamp
IP/session

Examples:

change price
refund
suspend user
modify fee
modify package
change permissions
approve payout
alter ranking
modify verification
28. RBAC + ABAC

Basic RBAC is not enough.

Support:

Role
+
Permission
+
Resource
+
Organization
+
Workspace
+
Context

Example:

A project manager may manage:

Project A

but not:

Project B

unless authorized.

For complex authorization use a dedicated authorization layer.

29. SEARCH ENGINE

Search must support:

full text
filters
faceting
sorting
semantic/vector search
ranking
autocomplete
typo tolerance
synonyms
geo
availability
skills
services
solutions
teams

Search index must never become the source of truth.

PostgreSQL/database remains authoritative.

30. MATCHING ENGINE

Matching must consider:

Skill fit
Experience
Evidence
Outcome history
Availability
Budget
Timeline
Industry
Language
Location
Reliability
Reputation
Complexity
Risk
Engagement type

Return:

match_score
match_reasons
risks
missing_requirements
31. TEAM COMPOSER

Input:

Goal
Scope
Timeline
Budget
Required capabilities

Output:

Team
Roles
Members
Responsibilities
Cost
Timeline
Risks
Coverage

Support team recomposition during execution.

32. PROJECT EXECUTION ENGINE

Must manage:

project
tasks
milestones
deliverables
dependencies
files
comments
messages
activity
deadlines
calendar
risk
approvals
acceptance
change requests

Use explicit state machines.

33. TASK ENGINE

Task:

Backlog
Ready
In Progress
Blocked
Review
Changes Requested
Approved
Done
Cancelled

Support:

assignee
watchers
priority
due date
dependency
estimate
attachments
comments
34. MILESTONE ENGINE

Milestone:

Draft
Funded
In Progress
Submitted
Review
Changes Requested
Accepted
Released
Disputed
Cancelled
35. QA ENGINE

QA must support:

Automated checks

Where possible.

AI-assisted checks

Later.

Human review

Required where automated quality is insufficient.

Customer acceptance

Final authority where applicable.

36. OUTCOME VERIFICATION

Do not mark a project successful merely because:

status = completed

Outcome verification should capture:

target
expected result
actual result
evidence
client confirmation
quality
delivery performance
37. PROOF-OF-WORK ENGINE

Create reusable proof entities.

Proof can come from:

completed project
deliverable
verified result
client confirmation
approved case study
portfolio item
verified credential
GitHub/project evidence

Proof must be connected to actual work whenever possible.

38. REPUTATION ENGINE

Reputation dimensions:

quality
reliability
communication
timeliness
complexity
outcome success
repeat work
verification
dispute history

Do not reduce everything to one star score.

39. FREELANCER BUSINESS OS

Backend must support:

profile
portfolio
services
opportunities
leads
CRM
clients
proposals
contracts
invoices
payments
projects
revenue
analytics
availability
growth
reputation
retainers
40. CLIENT OS

Support:

requests
discovery
matches
shortlist
saved providers
solutions
projects
talent pools
retainers
finance
messages
41. BUSINESS OS

Support:

organization
departments
users
permissions
workforce
vendors
projects
procurement
approvals
finance
analytics
private talent pools
42. ENTERPRISE WORKFORCE OS

Support:

talent cloud
workforce requests
talent pools
vendors
assignments
approvals
compliance
procurement
budgets
spend
analytics
integrations
redeployment
workforce intelligence
43. RETAINER ENGINE

Support:

recurring scope
monthly amount
usage/capacity
deliverables
renewal
cancellation
billing cycle
performance review
utilization
provider payout
44. EXISTING PROJECT CONTINUATION

Backend must support:

Existing Project
↓
Import
↓
Assessment
↓
Gap Analysis
↓
Recommended Work
↓
Provider Matching
↓
Continuation Engagement
45. NOTIFICATION ENGINE

Centralized notification service.

Channels:

in-app
email
push later
webhook
SMS/WhatsApp later where justified

Events:

project
payment
proposal
opportunity
message
verification
contract
milestone
dispute
payout
system
46. EVENT BUS

The backend must be event-driven where appropriate.

Examples:

UserRegistered
ProfileCompleted
ProviderVerified
ServicePublished
RequestCreated
MatchGenerated
EngagementCreated
ContractAccepted
PaymentAuthorized
MilestoneSubmitted
MilestoneAccepted
PaymentReleased
ProjectCompleted
OutcomeVerified
ProofCreated
ReviewCreated
PayoutCreated

Use events to decouple domains.

47. WORKFLOW ENGINE

Long-running workflows should not depend on fragile cron logic.

Use durable workflows where appropriate for:

onboarding
verification
project lifecycle
payment lifecycle
payout
disputes
recurring retainers
notifications
enterprise approvals
matching pipelines
48. FILE ENGINE

Support:

upload
object storage
metadata
ownership
permissions
versioning
scanning
previews
signed URLs
retention
deletion
audit

Never expose raw private storage URLs.

49. COMMUNICATION ENGINE

Support:

conversations
participants
project context
organization context
attachments
read state
moderation
reporting
50. CALENDAR ENGINE

Support:

availability
meetings
interviews
deadlines
milestones
project events
timezone
51. SUPPORT ENGINE

Support:

tickets
categories
priority
assignment
SLA
internal notes
user replies
escalation
resolution
52. MODERATION ENGINE

Support:

reports
content review
provider review
service review
evidence review
user restrictions
appeal
audit
53. FRAUD / RISK ENGINE

Signals:

unusual login
multiple accounts
suspicious payments
unusual messaging
fake reviews
review rings
abnormal bidding
suspicious withdrawals
identity mismatch
device patterns

Do not permanently ban automatically without appropriate safeguards.

54. ADMIN ANALYTICS

Build analytics around:

Acquisition
signup
source
activation
Marketplace
supply
demand
liquidity
no-match
Conversion
discovery
shortlist
hire
project
completion
Financial
GMV
revenue
take rate
refunds
payouts
margins
Quality
completion
acceptance
disputes
repeat work
Freelancer
utilization
earnings
retention
opportunity conversion
Enterprise
spend
vendors
workforce
utilization
55. DATABASE PRINCIPLES

Use relational database as source of truth.

Design normalized domain entities.

Do not create:

one giant users table

with hundreds of unrelated fields.

Separate domains.

Use:

foreign keys
constraints
indexes
unique constraints
soft deletion where appropriate
versioning
audit fields
timestamps
56. MULTI-TENANCY

Organization data must be isolated.

Support:

User
Organization
Workspace
Membership
Role
Permission
Resource

Never trust frontend organization IDs.

Always enforce tenant boundaries server-side.

57. API DESIGN

Frontend must communicate through stable APIs.

Support:

REST or existing project convention
versioning
pagination
filtering
sorting
validation
consistent errors
idempotency
authorization

Maintain:

success
data
message
errors

where compatible with the existing frontend contract.

58. API SECURITY

Every endpoint must answer:

Who is calling?
What organization?
What workspace?
What resource?
What action?
Is this action allowed?
Is this operation idempotent?
Should it be audited?
59. WEBHOOK ENGINE

All external integrations need:

signature verification
idempotency
retries
dead-letter handling
event logging
reconciliation
60. CRON / SCHEDULED JOBS

Do not scatter cron logic throughout controllers.

Centralize scheduled jobs.

Examples:

expired projects
reminder notifications
retainer renewals
payout checks
verification expiry
search reindexing
analytics aggregation
cleanup
reconciliation
61. CACHING

Use caching only where justified.

Potential:

public catalog
categories
search metadata
feature flags
configuration

Never cache financial truth or authorization decisions incorrectly.

62. AI ARCHITECTURE — LAST EXTERNAL INTEGRATION

IMPORTANT:

DO NOT BLOCK THE CORE PLATFORM ON AI APIs.

AI API integration is intentionally a later layer.

But the backend must already be AI-ready.

Build:

AI Gateway
AI Provider Interface
Model Registry
Prompt Registry
Agent Registry
Tool Registry
Context Builder
Evaluation
Cost Tracking
Usage Tracking
Permissions
Audit

Then later connect:

OpenAI
AWS Bedrock
Anthropic
Alibaba Cloud
other providers

without rewriting the core platform.

63. DALEL

Dalel must eventually connect to:

discovery
search
profiles
services
solutions
projects
onboarding
support
contextual actions

But the backend must enforce authorization.

Dalel cannot bypass normal platform permissions.

64. AI AGENTS

Future agents:

Dalel
Freelancer Agent
Client Agent
Business Agent
Enterprise Agent
Matching Agent
Pricing Agent
Project Agent
QA Agent
Risk Agent

Agents must have:

identity
permissions
scopes
tools
approval thresholds
version
audit
cost limits
rollback

Agents must NOT have unrestricted platform access.

65. OPEN-SOURCE STRATEGY

Before writing custom infrastructure, investigate production-ready open-source components.

Do not blindly install everything.

For each candidate evaluate:

Function
License
Maintenance
Security
Community
Production maturity
Scalability
Integration effort
Operational cost
Vendor lock-in
66. PREFERRED OSS CANDIDATES

Potential stack:

Identity

Keycloak

Open-source IAM under Apache 2.0.

Use if it fits the existing architecture.

Authorization

OpenFGA

Fine-grained authorization inspired by Zanzibar and Apache 2.0 licensed.

Useful for:

organizations
workspaces
projects
enterprise permissions
resource-level authorization
Durable Workflows

Temporal

Open-source/MIT durable execution system.

Strong candidate for long-running workflows.

Search

OpenSearch

Apache 2.0 and supports search, analytics, vector capabilities and learning-to-rank functionality.

Cache / Queue Infrastructure

Prefer:

Valkey

BSD-3-Clause open-source datastore.

Potentially:

BullMQ

MIT licensed and useful for Node.js background jobs.

Do not introduce both unless there is a real architectural reason.

Messaging

RabbitMQ

MPL 2.0 open-source messaging platform.

Use if event/messaging requirements justify it.

Object Storage

Potential:

SeaweedFS

Apache 2.0 and S3-compatible.

Do NOT blindly choose MinIO for a new commercial architecture without reviewing its current licensing/maintenance status; its current repository states AGPLv3 and has changed materially.

Product Analytics

PostHog

Can provide product analytics, feature flags, session replay, experiments and more; self-hosting has limitations and should be evaluated against production requirements.

Observability

Use:

OpenTelemetry
Prometheus
Grafana

OpenTelemetry provides vendor-neutral telemetry instrumentation and collection.

67. DO NOT ADD OSS JUST BECAUSE IT IS FREE

Every OSS component must have a reason.

The final architecture should not become:

20 infrastructure products

that nobody can operate.

Prefer the smallest reliable stack.

68. INFRASTRUCTURE

Production must include:

environments
secrets
configuration
database
cache
queues
object storage
search
observability
backups
migrations
CI/CD
rollback
health checks
readiness
liveness
rate limiting
WAF
TLS
domain configuration
CDN where appropriate
69. BACKUPS

Define:

database backup
object storage backup
configuration backup
retention
restore testing
disaster recovery

A backup that has never been restored is not a verified backup.

70. PRODUCTION RELIABILITY

Define:

SLO
SLA where applicable
availability target
RTO
RPO
incident response
monitoring
alerting
escalation
recovery
71. SECURITY

Must include:

secure authentication
password hashing
token security
session management
MFA
RBAC/ABAC
authorization
input validation
output encoding
SQL injection protection
XSS protection
CSRF protection where applicable
rate limiting
brute force protection
file scanning
secrets management
encryption
audit logs
security headers
dependency scanning
vulnerability management
72. PRIVACY

Support:

data classification
consent where required
retention
deletion
export
privacy settings
access requests
auditability

Jurisdiction-specific legal requirements must be reviewed before launch.

73. API / FRONTEND CONNECTION MATRIX

For every frontend page:

Create:

Page
↓
Components
↓
API endpoints
↓
Backend module
↓
Database entities
↓
Events
↓
Permissions
↓
Loading state
↓
Empty state
↓
Error state

Nothing should exist as a disconnected UI.

74. PAGE MATRIX

Audit every page against:

Public
Home
Explore
Talent
Services
Solutions
Teams
Experts
Consultation
How It Works
Dalel
Business
Enterprise
Trust
Help
Authentication
Register
Login
Verify
Forgot Password
Reset
Change Password
Freelancer
Dashboard
Opportunities
Profile
Portfolio
Services
Clients
CRM
Projects
Earnings
Reputation
Growth
Retainers
AI Agent
Client
Dashboard
Discover
Requests
Matches
Talent
Services
Solutions
Projects
Talent Pool
Retainers
Finance
Business
Dashboard
Requests
Solutions
Talent
Teams
Vendors
Projects
Procurement
Approvals
Finance
Analytics
Enterprise
Dashboard
Workforce
Talent Pools
Vendors
Requests
Assignments
Compliance
Procurement
Spend
Analytics
Integrations
Shared
Messages
Calendar
Notifications
Documents
Support
Settings
Security
Admin
Dashboard
Users
Providers
Organizations
Marketplace
Projects
Finance
Payments
Payouts
Pricing
Packages
Subscriptions
Coupons
Verification
Trust
Fraud
Disputes
Moderation
Support
Analytics
Marketplace Health
Feature Flags
AI
Audit
System
75. ADMIN MUST CONTROL THE BUSINESS WITHOUT EDITING DATABASE

The platform owner should NOT need direct database manipulation for normal business operations.

Admin UI must control:

pricing
fees
packages
subscriptions
coupons
categories
services
featured content
provider visibility
verification
user status
marketplace rules
ranking configuration
limits
plans
notification templates
feature flags
operational rules

Direct DB manipulation is emergency-only.

76. CONFIGURATION ENGINE

Create centralized configuration entities.

Examples:

PlatformSetting
PricingRule
FeeRule
TaxRule
CurrencyRule
Plan
Package
FeatureFlag
MarketplaceRule
MatchingRule
NotificationRule
RiskRule

Version them.

77. NO HARD-CODED BUSINESS RULES

Do not hardcode:

commission = 10%

inside business logic.

Use configuration.

But protect configuration from arbitrary changes with:

permissions
validation
audit
versioning
rollback
78. TESTING

Production product requires:

Unit tests

Domain logic.

Integration tests

Database/API.

Contract tests

Frontend ↔ backend.

E2E

Critical user journeys.

Security tests

Auth/authz.

Financial tests

Payments/ledger/refunds/payouts.

Load tests

Critical endpoints.

79. FINANCIAL TEST CASES

Must test:

duplicate payment webhook
duplicate checkout
payment failure
refund
partial refund
chargeback
milestone acceptance
milestone rejection
payout failure
payout retry
currency conversion
fee calculation
tax calculation
coupon
cancellation
dispute

Financial correctness is non-negotiable.

80. STATE MACHINES

Where lifecycle states exist, implement explicit state transitions.

Do not allow:

completed → active

unless a legitimate transition exists.

Every transition should define:

current state
allowed next states
actor
permission
event
side effects
81. CLEAN ARCHITECTURE RULE

Avoid:

Controller
→ random DB queries
→ random business logic
→ random API calls

Prefer:

Controller
↓
Application Service
↓
Domain Logic
↓
Repository
↓
Database

and:

Domain Event
↓
Event Handler
↓
Async Worker

where appropriate.

82. NO DUPLICATED ENGINES

Before creating a new engine ask:

Does an existing domain already own this capability?

Do NOT create:

TalentMarketplaceEngine
TalentEngine
ProviderEngine
FreelancerEngine

if they duplicate one domain.

Capabilities should belong to coherent domains.

83. REQUIRED FINAL AUDIT OUTPUT

After inspecting the repository, produce:

USAM_IMPLEMENTATION_STATUS/

with:

01_CURRENT_ARCHITECTURE.md

What actually exists.

02_FEATURE_MATRIX.md

Every required feature:

Feature
Frontend
Backend
Database
API
Admin
Tests
Status
Issues
Action
03_ENGINE_MATRIX.md

Every engine:

Engine
Exists?
Quality
Dependencies
Missing
Action
04_PAGE_MATRIX.md

Every page:

Page
Route
Frontend
API
Backend
Auth
Role
Status
05_DATA_MODEL_AUDIT.md

Tables/entities:

Existing
Missing
Duplicate
Wrong
Required
06_API_AUDIT.md

Endpoints:

Existing
Missing
Broken
Duplicate
Unauthorized
Unused
07_FINANCE_AUDIT.md

Full financial architecture status.

08_ADMIN_AUDIT.md

Full control-tower status.

09_SECURITY_AUDIT.md

Security status.

10_OSS_AUDIT.md

OSS candidates:

Tool
Purpose
License
Why
Current
Required
Risk
Decision
11_FRONTEND_BACKEND_GAP.md

Every disconnected frontend feature.

12_CONFLICTS_AND_DELETIONS.md

Everything that should be:

removed
merged
renamed
refactored
replaced
13_IMPLEMENTATION_PLAN.md

Actual execution plan.

14_FINAL_READINESS.md

Production readiness score.

84. STATUS SYSTEM

Use exactly:

✅ COMPLETE
🟢 PRODUCTION READY
🟡 PARTIAL
🟠 NEEDS REFACTOR
🔴 INCORRECT
⚠️ FRONTEND ONLY
⚠️ BACKEND ONLY
❌ MISSING
🗑️ REMOVE
🔗 INTEGRATION REQUIRED
🔒 SECURITY BLOCKER
💰 FINANCE BLOCKER
85. IMPORTANT: RESEARCH BEFORE BUILDING

Whenever you encounter an area with mature comparable products:

DO RESEARCH FIRST.

Examples:

marketplace payments
talent platforms
enterprise workforce systems
procurement
project management
identity
authorization
workflow orchestration
search
observability
fraud
payouts
dispute systems
onboarding
AI agents
product analytics

Study relevant products/open-source systems.

Then ask:

What do they solve?
How do they model it?
What is better?
What is missing?
What should USAM adopt?
What should USAM deliberately avoid?

Do not copy their UI or architecture blindly.

86. OPEN-SOURCE DECISION RULE

For every infrastructure requirement:

Search mature OSS.
Check license.
Check current maintenance.
Check security history.
Check production adoption.
Check scalability.
Check integration.
Compare with custom implementation.
Decide:
USE
ADAPT
DO NOT USE
BUILD CUSTOM

Document the decision.

87. FINAL ARCHITECTURAL PRINCIPLE

Everything must ultimately connect back to:

Identity
Trust
Graphs
Discovery
Solution
Matching
Engagement
Finance
Execution
QA
Outcome
Proof
Reputation
Learning
Admin

No isolated feature islands.

88. DO NOT START IMPLEMENTATION YET

FIRST:

READ
↓
AUDIT
↓
COMPARE
↓
MAP
↓
IDENTIFY GAPS
↓
IDENTIFY CONFLICTS
↓
IDENTIFY OSS
↓
DESIGN TARGET STATE
↓
CREATE IMPLEMENTATION PLAN

ONLY THEN:

IMPLEMENT
↓
TEST
↓
INTEGRATE
↓
HARDEN
↓
VERIFY
89. FINAL COMMAND

You are not building a demo.

You are not filling empty pages.

You are not making screenshots look complete.

You are building the backend and platform infrastructure required for a real commercial USAM marketplace and work operating system.

The final system must be:

coherent
modular
secure
scalable
observable
testable
maintainable
financially correct
admin-controllable
frontend-connected
production-ready

Audit everything first.

Then tell me exactly:

WHAT EXISTS → WHAT IS CORRECT → WHAT IS WRONG → WHAT IS MISSING → WHAT MUST CHANGE → WHAT SHOULD BE REMOVED → WHAT SHOULD BE ADDED → WHAT SHOULD BE INTEGRATED → WHAT SHOULD BE BUILT FIRST.

Never guess.

Never hide missing functionality.

Never mark a UI as complete when the backend is missing.

Never mark a backend as complete when its frontend contract is broken.

Never create duplicate engines.

Never create contradictory business rules.

The final goal is:

ONE CLEAN, CONNECTED, PRODUCTION USAM PLATFORM.



نقطة مهمة جدًا بخصوص الـBackend والـPayment

أنا متفق معاك إن AI API يكون آخر Integration.

لكن Finance مش آخر حاجة.

الصح:

Finance Architecture        ← NOW
Pricing Engine              ← NOW
Ledger                      ← NOW
Fee Engine                  ← NOW
Currency Engine             ← NOW
Payout Model                ← NOW
Payment Provider Interface  ← NOW
Payment Provider            ← LAST EXTERNAL INTEGRATION
AI Provider Interface       ← NOW
AI APIs                     ← LATER

يعني ما نستناش لما نجيب Stripe/Paymob ونبدأ نفكر في الفلوس. الـFinance domain نفسه لازم يتبني من دلوقتي.

وبالنسبة للـMarketplace payments، providers مثل Stripe Connect مصممين أصلًا لنماذج marketplace فيها onboarding، verification، fees، split/routing، balances وpayouts؛ لكن مش هنفترض إن Stripe هو الحل النهائي لمصر/كل دول MENA قبل مراجعة availability والكيان القانوني والـKYC/payout requirements.

أهم حاجة ناقصة حاليًا عشان نعمل الـAudit الحقيقي

الـBlueprint عندي موجود، وبالتالي أقدر أبني Target Architecture منه، وهو بالفعل يتضمن الـFreelancer/Client/Enterprise flows والـFinance والـAdmin والـExecution وغيرها.

لكن لا أقدر أقول لك:

"الـEngine ده موجود فعلًا في الكود"
"الـAPI دي ناقصة"
"الـdatabase دي غلط"

إلا لما أشوف الـrepository/backend الفعلي.

وده مهم جدًا لأننا لا نريد أن نعيد بناء حاجة موجودة صح أو نكسر حاجة موجودة.

فالخطوة التالية الصح: ارفع/أرسل الـrepo الحالي أو ملفات الـbackend + frontend الحالية، وخصوصًا لو عندك الـplans والـdocs اللي الـAgent بنا عليها.

ساعتها هنحول الكلام ده من Target Specification إلى Actual Gap Audit:

SPEC
  ↓
CURRENT CODEBASE
  ↓
FEATURE-BY-FEATURE COMPARISON
  ↓
ENGINE-BY-ENGINE COMPARISON
  ↓
PAGE-BY-PAGE
  ↓
API-BY-API
  ↓
DATABASE-BY-DATABASE
  ↓
FRONTEND ↔ BACKEND
  ↓
ADMIN
  ↓
FINANCE
  ↓
SECURITY
  ↓
OSS
  ↓
CONFLICTS
  ↓
MISSING
  ↓
FINAL IMPLEMENTATION PLAN