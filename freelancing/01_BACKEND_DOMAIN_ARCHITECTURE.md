# 01_BACKEND_DOMAIN_ARCHITECTURE.md
# USAM — Production Backend Domain Architecture & Service Boundaries

ROLE
You are the Principal Backend Architect + Staff Engineer responsible for turning the existing USAM platform into a production-grade, market-ready system.

This is NOT an MVP.
This is NOT a demo.
This is NOT a prototype.
Do NOT create fake modules, fake endpoints, fake database tables, placeholder business logic, or disconnected pages.

Your job is to inspect the EXISTING backend/codebase first, understand what already exists, preserve working functionality, identify what is incomplete, and then implement the target architecture below without unnecessary rewrites.

==================================================
0. SOURCE OF TRUTH
==================================================

Before changing code:

1. Read the existing repository completely enough to understand:
   - backend framework
   - modules
   - services
   - controllers/routes
   - entities/models
   - database
   - migrations
   - authentication
   - authorization
   - queues/jobs
   - storage
   - notifications
   - existing frontend/backend contracts
   - environment/configuration
   - tests
   - deployment configuration
   - existing integrations

2. Read the canonical USAM Product Blueprint:
   - 42273de2-d19c-4a15-8249-1acf40b45025.docx
   - and any newer architecture/product files available in the project.

3. Compare:
   EXISTING IMPLEMENTATION
   vs
   TARGET ARCHITECTURE

4. Do NOT assume something is missing just because you cannot find it immediately.
   Search the entire repository.

5. Do NOT delete existing functionality simply because the architecture below is cleaner.

6. If an existing implementation is valid:
   preserve it and integrate it.

7. If the current implementation conflicts with the target architecture:
   document the conflict, design the migration path, and implement the safest production solution.

==================================================
1. CORE ARCHITECTURAL PRINCIPLE
==================================================

USAM is an AI-powered:

Talent + Services + Solutions + Outcomes + Work Execution Platform.

The backend must NOT be designed as:

"Freelancer marketplace + some AI features."

Instead:

USER / ORGANIZATION
        ↓
IDENTITY + CONTEXT
        ↓
DEMAND / PROBLEM
        ↓
DISCOVERY
        ↓
SOLUTION DESIGN
        ↓
PROVIDER / TALENT / TEAM SELECTION
        ↓
COMMERCIAL MODEL
        ↓
ENGAGEMENT
        ↓
EXECUTION
        ↓
QA / ACCEPTANCE
        ↓
OUTCOME VERIFICATION
        ↓
PAYMENT / ACCOUNTING
        ↓
PROOF OF WORK
        ↓
REPUTATION
        ↓
LEARNING / MATCHING / RECOMMENDATIONS
        ↓
REPEAT WORK / RETAINER / WORKFORCE

Everything must connect to the same platform core.

==================================================
2. IMPORTANT ARCHITECTURAL RULE
==================================================

DO NOT create 50–100 independent microservices just because there are many features.

Use:

MODULAR DOMAIN ARCHITECTURE

with clear bounded contexts.

A capability is NOT automatically a microservice.

Start with a modular monolith or a small number of deployable services unless the existing system already requires otherwise.

Every domain must have:

- domain models
- application services
- repositories
- policies
- authorization checks
- validation
- events
- API layer
- background jobs where required
- tests
- observability
- auditability

Domains must communicate through stable application interfaces and domain events.

Avoid uncontrolled direct database coupling between domains.

==================================================
3. FOUNDATIONAL LAYER
==================================================

Build / verify:

## 3.1 Identity Domain

Entities:

User
Account
Credential
Session
OAuthIdentity
EmailVerification
PasswordReset
MFA
SecurityEvent
Device
LoginAttempt

A User is NOT a Provider.

A User is NOT an Organization.

A User is NOT a Workspace.

A User may participate in many contexts.

Example:

USER
├── Personal Workspace
├── Freelancer Profile
├── Agency Membership
├── Company Membership
└── Enterprise Membership

One human identity must be able to operate across multiple contexts.

==================================================
4. ORGANIZATION DOMAIN
==================================================

Entities:

Organization
OrganizationType
Workspace
Membership
Role
Permission
Team
Department
Invitation
DelegatedAccess
ActingAsSession

Organization types:

- Personal
- Agency
- Company
- Enterprise
- Vendor

Support:

- multiple organizations per user
- multiple workspaces
- workspace switching
- role switching
- delegated access
- acting on behalf of organization
- organization ownership transfer
- invitations
- member lifecycle
- departments
- teams
- RBAC
- ABAC
- policy evaluation

Never duplicate a user account because the user has multiple roles.

==================================================
5. MULTI-TENANCY
==================================================

Tenant isolation must be explicit.

Architecture:

Tenant
  ↓
Organization
  ↓
Workspace
  ↓
Members
  ↓
Projects
  ↓
Data
  ↓
Finance
  ↓
Permissions

Every tenant-sensitive entity must have an explicit ownership/context strategy.

Implement:

- tenant isolation
- workspace isolation
- organization boundaries
- cross-workspace rules
- cross-organization rules
- service-level authorization
- object-level authorization
- audit logging

No endpoint should rely only on frontend authorization.

==================================================
6. AUTHORIZATION / POLICY DOMAIN
==================================================

Create a centralized Authorization / Policy Decision layer.

Support:

RBAC
ABAC
resource ownership
organization membership
workspace membership
role-based restrictions
status-based restrictions
financial approval thresholds
agent permissions
admin permissions
enterprise policies

Authorization must be evaluated server-side.

Example:

Can user X:

READ project Y?
EDIT project Y?
INVITE member?
APPROVE milestone?
RELEASE payment?
CHANGE organization billing?
MANAGE provider?
IMPERSONATE user?
RUN AI agent action?
EXPORT organization data?

Every sensitive operation requires a policy decision.

==================================================
7. PROVIDER DOMAIN
==================================================

Provider is a shared abstraction.

Provider types:

Individual
├── Freelancer
├── Specialist
├── Expert
└── Consultant

Team / Squad

Agency

Company / Vendor

All provider types share:

Profile
Verification
Skills
Evidence
Services
Pricing
Availability
Capacity
Reputation
Performance
Contracts
Delivery
Payouts

Provider type changes:

- permissions
- capabilities
- operating model
- commercial model

It must NOT create completely separate marketplace architectures.

==================================================
8. PROVIDER OPERATING SYSTEM
==================================================

For Team / Agency / Company providers support:

ProviderMembers
ProviderRoles
InternalPermissions
InternalTeams
InternalProjects
ProviderCRM
ProviderClients
ProviderCapacity
ProviderAssignments
ProviderAvailability
ProviderRevenueDistribution
ProviderPayoutRules
Subcontractors
ExternalCollaborators
ProviderAnalytics

Provider Admin is different from USAM Platform Admin.

A provider can operate its own business inside USAM.

==================================================
9. TALENT DOMAIN
==================================================

Build the Talent model around:

TalentProfile
Skill
SkillCluster
SkillEvidence
Assessment
Certification
Experience
ProjectExperience
IndustryExperience
TechnologyExperience
Availability
Capacity
Rate
Preference
Location
Timezone
Language
WorkPreference
CareerGoal

Do not rely on a simple:

skills = ["Python", "React"]

model.

Skills must support:

- normalization
- synonyms
- hierarchy
- related skills
- adjacent skills
- emerging skills
- evidence
- recency
- confidence
- project history

==================================================
10. SERVICE DOMAIN
==================================================

Service represents a defined deliverable.

Entities:

Service
ServiceCategory
ServicePackage
ServiceTier
ServiceDeliverable
ServiceAddOn
ServiceRequirement
ServiceExclusion
ServiceAcceptanceCriteria
ServicePrice
ServiceAvailability
ServiceVersion

Example:

Service:
"Build a Next.js Landing Page"

Package:

Basic
Standard
Premium

But DO NOT confuse:

Platform Plan
with
Customer Package
with
Solution Package
with
Engagement Type.

==================================================
11. SOLUTION DOMAIN
==================================================

Solution = multiple capabilities/services/providers assembled around a customer problem.

Entities:

Solution
SolutionTemplate
SolutionComponent
SolutionRole
SolutionDependency
SolutionRequirement
SolutionDeliverable
SolutionMilestone
SolutionAcceptanceCriteria
SolutionPrice
SolutionVersion

Examples:

E-commerce Launch
AI Support Automation
MVP Launch
Business Automation
Data Platform Implementation

Solutions may contain:

Talent
Services
Teams
Software
Milestones
QA
Managed Delivery

==================================================
12. OUTCOME DOMAIN
==================================================

Outcome represents measurable business/customer results.

Entities:

Outcome
OutcomeMetric
OutcomeTarget
OutcomeMeasurement
OutcomeEvidence
OutcomeVerification
OutcomeConfidence
OutcomeResponsibility
OutcomeStatus

Examples:

- reduce support response time
- launch an e-commerce store
- increase qualified leads
- automate reporting
- deliver a functioning AI assistant

Outcome must not simply be a text field.

It needs measurable state and evidence.

==================================================
13. DEMAND / PROBLEM DOMAIN
==================================================

Customers should be able to start with:

Problem
Goal
Need
Request
Desired Outcome

Entities:

Problem
Goal
Requirement
Constraint
Preference
Budget
Deadline
Priority
Risk
SuccessCriteria

Input may originate from:

- text
- structured form
- voice transcript
- AI conversation
- existing project
- enterprise request
- recurring requirement

This domain feeds:

Discovery
Solution Router
Matching
Pricing
Project Architect

==================================================
14. DISCOVERY DOMAIN
==================================================

Create a Discovery layer responsible for converting customer intent into structured demand.

Pipeline:

Raw Intent
↓
Intent Extraction
↓
Problem Classification
↓
Requirement Extraction
↓
Constraint Extraction
↓
Outcome Definition
↓
Solution Candidates
↓
Provider Candidates
↓
Commercial Options

Discovery must be usable with or without AI.

AI should enhance the process, not be the only source of truth.

==================================================
15. SOLUTION ROUTER
==================================================

The Solution Router determines:

WHO
WHAT
HOW
PRICE
DELIVERY MODEL

Possible result:

Individual
Freelancer
Expert
Consultant
Service
Solution
Team
Agency
Managed Outcome
Retainer
Existing Project Continuation

The router must support:

- confidence
- alternatives
- explanation
- missing information
- no-match result
- human escalation

==================================================
16. MATCHING DOMAIN
==================================================

Matching must combine:

Skill
Evidence
Recency
Experience
Industry
Technology
Availability
Capacity
Budget
Rate
Location
Timezone
Language
Reliability
Performance
Reputation
Project similarity
Outcome success
Client preferences

Return:

candidate
score
reasons
strengths
risks
missing requirements
confidence

Never expose raw internal scoring mechanics if doing so creates gaming/security risks.

==================================================
17. KNOWLEDGE GRAPH
==================================================

Build shared graph structures.

Required graphs:

Talent Graph
Skill Graph
Industry Graph
Technology Graph
Service Graph
Solution Graph
Project Graph
Outcome Graph
Provider Graph
Reputation Graph
Performance Graph
Availability / Capacity Graph

Relationships must support future recommendation and matching.

Example:

Provider
→ Skill
→ Evidence
→ Technology
→ Industry
→ Projects
→ Outcomes
→ Reputation

==================================================
18. CAPACITY + RESOURCE PLANNING
==================================================

Separate:

Calendar scheduling

from

Work capacity scheduling.

Calendar:

Meetings
Consultations
Interviews

Capacity:

Available Hours
Committed Hours
Utilization
Future Availability
Project Allocation
Team Capacity

Availability states:

AVAILABLE
TENTATIVE
COMMITTED
FULLY_BOOKED

Prevent double booking.

==================================================
19. WORKFORCE SCHEDULING
==================================================

Support:

Tasks
Milestones
Dependencies
Deadlines
Resources
Timezones
Capacity
Conflicts
Rescheduling
Allocation

Enterprise and team engagements must use the same scheduling foundations.

==================================================
20. ENGAGEMENT DOMAIN
==================================================

Engagement is the commercial + contractual relationship between customer and provider.

Engagement types:

Hire
Service
Consultation
Solution
Custom Project
Team
Managed Outcome
Retainer
Existing Project Continuation

Core entity:

Engagement

Related:

EngagementParty
EngagementScope
EngagementTerms
EngagementPrice
EngagementMilestone
EngagementContract
EngagementRequirement
EngagementApproval
EngagementChangeOrder

==================================================
21. ENGAGEMENT STATE MACHINE
==================================================

Implement explicit states.

Example:

DRAFT
↓
QUOTE
↓
ACCEPTED
↓
FUNDED
↓
ACTIVE
↓
REVIEW
↓
COMPLETED

Alternative terminal paths:

CANCELLED
DISPUTED
REFUNDED
FAILED

Every transition requires:

- allowed previous state
- authorization
- validation
- preconditions
- event
- audit entry
- notification
- compensation/rollback behavior where needed

No arbitrary status updates.

==================================================
22. SCOPE MANAGEMENT
==================================================

Support:

Scope
Deliverables
Requirements
Assumptions
Exclusions
Acceptance Criteria
Milestones
Dependencies
Change Requests
Change Orders
Approvals
Versioning

Prevent scope creep from being handled through chat only.

==================================================
23. PROJECT DOMAIN
==================================================

Project is the execution container.

Entities:

Project
ProjectMember
ProjectRole
ProjectPlan
Task
TaskDependency
Milestone
Deliverable
Requirement
Comment
Activity
Decision
Risk
Issue
ChangeRequest
ChangeOrder
Approval
Deadline
ProjectMetric

Support:

individual projects
team projects
agency projects
business projects
enterprise projects
managed outcomes
existing-project continuation

==================================================
24. EXECUTION DOMAIN
==================================================

Execution engine manages actual work.

Support:

Task lifecycle
Milestones
Deliverables
Files
Comments
Mentions
Activity feed
Approvals
Reviews
QA
Acceptance
Issues
Risks
Dependencies
Notifications

Execution state must be auditable.

==================================================
25. QA / DELIVERY ASSURANCE
==================================================

QA must support:

AI QA
automated validation
checklists
acceptance criteria
deliverable validation
human expert review
client review
rework
rejection
escalation

QA result:

PASS
PASS_WITH_NOTES
REWORK_REQUIRED
FAIL
ESCALATED

==================================================
26. OUTCOME VERIFICATION
==================================================

After project completion:

Project Completed
↓
Outcome Measurement
↓
Evidence
↓
Verification
↓
Outcome Confidence
↓
Proof of Work
↓
Reputation Update
↓
Matching Learning

Outcome verification must not simply trust provider self-reporting.

==================================================
27. TRUST + REPUTATION
==================================================

Trust must be decomposed.

Signals:

Identity
Verification
Skill Evidence
Delivery Reliability
On-Time Rate
Acceptance Rate
Dispute Rate
Outcome Success
Client Satisfaction
Repeat Work
Communication
Quality
Professional Experience

Reviews are only ONE signal.

Support:

contextual reputation
transaction-linked reviews
evidence-backed reputation
anti-review manipulation
fraud signals
reputation decay/recency

==================================================
28. FINANCE DOMAIN
==================================================

Finance must exist NOW architecturally even if external payment gateway integration comes later.

Core:

Pricing
Quotes
Fees
Commission
Credits
Refunds
Adjustments
Taxes
Provider Earnings
Platform Revenue
Payouts
Subscriptions
Retainers
Invoices
Ledger

Use an internal immutable financial ledger.

Payment gateway = execution layer.

Ledger = platform source of truth.

==================================================
29. PAYMENT ABSTRACTION
==================================================

DO NOT hard-code the platform around one payment provider.

Create:

PaymentProvider interface

Support future adapters:

Stripe
Paymob
Fawry
Other regional providers
Enterprise payment systems

Provider adapter must support:

Create Payment
Authorize
Capture
Refund
Partial Refund
Payout
Webhook
Payment Status
Failure
Reconciliation

Actual provider availability/capabilities must be verified before implementation.

==================================================
30. FINANCIAL LEDGER
==================================================

Ledger entries must capture:

Charge
Platform Fee
Provider Earnings
Commission
Tax
Refund
Credit
Adjustment
Payout
Subscription Revenue
Deferred Revenue
Managed Margin

Ledger records must be immutable.

Corrections happen through compensating entries.

Never mutate historical financial records.

==================================================
31. PRICING ENGINE
==================================================

Support:

Fixed Price
Hourly
Milestone
Package
Dynamic Quote
Retainer
Managed Outcome
Enterprise Rate Card

Pricing must consider:

scope
complexity
provider
capacity
urgency
market
currency
fees
taxes
enterprise contracts

Admin must be able to configure commercial rules without direct DB manipulation.

==================================================
32. CONTRACTS
==================================================

Support:

Contract
Terms
Scope
Milestones
Acceptance
Change Orders
Cancellation
Refund Policy
IP Terms
Confidentiality
Data Processing
Dispute Rules

Contracts must be versioned and auditable.

==================================================
33. RETAINER ENGINE
==================================================

Support:

Recurring engagement
Monthly scope
Hours
Deliverables
Usage
Renewal
Pause
Cancel
Rollover rules
Billing
Provider capacity reservation
Performance tracking

==================================================
34. EXISTING PROJECT CONTINUATION
==================================================

Customer may bring an existing project into USAM.

Support:

Project import
Existing scope
Current status
Existing files
Existing team
New provider
Replacement provider
Continuation contract
Remaining budget
Remaining milestones

==================================================
35. COMMUNICATION DOMAIN
==================================================

Support:

Messages
Threads
Project conversations
Client/provider communication
Organization communication
Mentions
Attachments
Notifications
System messages

Communication must be connected to domain context.

Do not make chat the only place where important business state exists.

==================================================
36. DOCUMENT / FILE DOMAIN
==================================================

Support:

Files
Folders
Project documents
Contracts
Deliverables
Proof
Evidence
Attachments

Requirements:

object storage
signed URLs
virus scanning
file metadata
ownership
access control
retention
versioning
audit logs

Never expose private files through predictable public URLs.

==================================================
37. NOTIFICATION DOMAIN
==================================================

Separate:

Notification Engine

from

Workflow Engine.

Support:

In-app
Email
Push
SMS/WhatsApp through external providers later
Digest
Preferences
Templates
Localization
Read/unread
Priority
Transactional vs marketing notifications

==================================================
38. WORKFLOW DOMAIN
==================================================

Workflow engine manages asynchronous business processes.

Examples:

User verification
Provider verification
Engagement transitions
Payment events
Project completion
Outcome verification
Payout processing
Reminder workflows
Retainer renewal
Enterprise approvals

Use durable workflows where appropriate.

==================================================
39. EVENT-DRIVEN ARCHITECTURE
==================================================

Important domain events:

UserCreated
OrganizationCreated
ProviderVerified
SkillEvidenceAdded
EngagementCreated
QuoteAccepted
EngagementFunded
ProjectStarted
MilestoneSubmitted
MilestoneAccepted
ProjectCompleted
OutcomeMeasured
OutcomeVerified
PaymentReleased
PayoutCreated
ProofOfWorkCreated
ReputationUpdated
MatchingModelUpdated
RecommendationGenerated

Events must be:

versioned
structured
traceable
idempotent

==================================================
40. SEARCH DOMAIN
==================================================

Search must be a dedicated capability.

Support:

Talent
Services
Solutions
Teams
Projects
Skills
Industries
Technologies
Organizations

Architecture should allow:

full-text search
faceted search
semantic/vector search
ranking
filters
sorting
geo/timezone
availability
pricing

Search index must not become the primary transactional source of truth.

==================================================
41. ADMIN / CONTROL TOWER
==================================================

Platform Admin must be able to control:

Users
Organizations
Providers
Verification
Skills
Categories
Services
Solutions
Pricing
Fees
Packages
Plans
Promotions
Credits
Refund policies
Disputes
Trust
Fraud
Content
Search ranking
Feature flags
AI configuration
Agents
Models
Usage
Costs
Notifications
Templates
Localization
System configuration
Integrations
Webhooks
Audit logs
Support
Analytics

Admin actions must use application APIs/services.

Do NOT instruct admins to edit production DB directly.

==================================================
42. CONFIGURATION DOMAIN
==================================================

Centralize configurable business rules.

Support:

FeatureFlags
Configuration
PricingRules
FeeRules
PolicyRules
EligibilityRules
Limits
Quotas
Experimentation
Localization

Every important configuration should have:

version
effective date
creator
approval
audit trail
rollback

==================================================
43. SUPPORT / MODERATION
==================================================

Support:

Tickets
Disputes
Reports
Abuse
Fraud review
Content moderation
Account restrictions
Suspension
Appeals
Escalation
Internal notes

==================================================
44. AUDIT DOMAIN
==================================================

Audit every sensitive operation:

Authentication
Authorization
Role changes
Organization changes
Provider verification
Financial actions
Contract actions
Project actions
Admin actions
AI actions
Data exports
Security changes

Audit record:

actor
actor type
organization
workspace
action
resource
before
after
reason
timestamp
request ID
IP/device metadata where legally appropriate

==================================================
45. AI-READY ARCHITECTURE
==================================================

AI API integration may be added later.

DO NOT block current backend implementation waiting for AI providers.

Build AI abstraction now.

Required foundations:

Model Registry
Agent Registry
Prompt/Workflow Versioning
AI Request abstraction
Usage tracking
Token/cost tracking
AI data provenance
Tool permissions
Agent permissions
Approval gates
AI audit trail
Evaluation hooks

Agents must NOT have unrestricted platform access.

Each agent has:

Identity
Role
Tools
Scopes
Data permissions
Approval threshold
Version
Audit trail
Cost controls

==================================================
46. AGENT ACTION MODEL
==================================================

Represent AI actions as explicit commands.

Example:

Agent proposes:
CREATE_QUOTE

System evaluates:
permission
scope
risk
approval threshold

Then:

AUTO_EXECUTE

or

REQUIRE_HUMAN_APPROVAL

High-impact actions require approval.

Examples:

Financial
Contractual
Security
Reputation
Sensitive data
Account deletion
Provider suspension

==================================================
47. ANALYTICS
==================================================

Operational analytics:

Users
Providers
Demand
Search
Matching
Engagements
Projects
Payments
Revenue
GMV
Retention
Outcomes
AI usage
AI cost
Provider earnings
Client spend
Enterprise spend

Product analytics should be event-driven.

Do not couple analytics logic directly into every business rule.

==================================================
48. DATA PROVENANCE
==================================================

Every important generated/derived value should be traceable.

Examples:

Skill confidence
Match score
AI recommendation
Outcome confidence
Reputation signal
Pricing recommendation

Store:

source
version
timestamp
method
model/algorithm
inputs reference
confidence

==================================================
49. INTEGRATION FRAMEWORK
==================================================

Do NOT build integrations as isolated hacks.

Create a reusable integration framework supporting:

OAuth
API keys
Webhooks
Polling
Sync
Mapping
Retries
Rate limits
Error handling
Credential references
Permissions
Integration health

Future categories:

HRIS
ATS
ERP
CRM
Procurement
Accounting
Project Management
Calendar
Communication
Identity / SSO
Enterprise systems
Developer API

==================================================
50. API ARCHITECTURE
==================================================

All APIs must have:

consistent naming
authentication
authorization
validation
pagination
filtering
sorting
error format
request IDs
idempotency where needed
rate limits
versioning
auditability

Never expose internal database structure directly as public API contracts.

Separate:

Domain model

from

API DTO.

==================================================
51. DATABASE PRINCIPLES
==================================================

Use relational database for transactional truth.

Use separate systems for:

Search
Vector
Object storage
Cache
Queues/events
Analytics

Do NOT put everything into one database table structure.

Use:

normalization where transactional integrity matters
denormalization where read performance requires it
indexes based on real query patterns
foreign keys where appropriate
constraints
unique indexes
soft deletion where business-required
immutable financial records

==================================================
52. TRANSACTIONAL INTEGRITY
==================================================

Critical workflows require transactions.

Examples:

Accept engagement
Create contract
Fund milestone
Release payment
Create ledger entries
Complete project
Verify outcome

Avoid distributed partial updates.

Use transactional outbox / reliable event publishing where appropriate.

==================================================
53. IDEMPOTENCY
==================================================

Required for:

Payments
Webhooks
Financial operations
State transitions
Notifications
External integrations
Background jobs
Event consumers

A retried request must not duplicate money movement or business state.

==================================================
54. BACKGROUND PROCESSING
==================================================

Separate synchronous API requests from heavy processing.

Background jobs may handle:

Search indexing
Embeddings
Notifications
Analytics
AI processing
Document processing
Fraud checks
Verification
Reports
Recommendation generation
Scheduled reminders
Reconciliation

Jobs must support:

retry
backoff
dead-letter handling
idempotency
observability

==================================================
55. OBSERVABILITY
==================================================

Implement:

structured logs
metrics
traces
request IDs
correlation IDs
domain-event tracing
job monitoring
database monitoring
external integration monitoring
AI usage monitoring

Prepare for OpenTelemetry-compatible instrumentation.

==================================================
56. SECURITY
==================================================

Implement production security:

Input validation
Output encoding
SQL injection protection
CSRF where applicable
XSS protection
SSRF protection
Rate limiting
Brute-force protection
Session security
JWT security
OAuth security
Secret management
Encryption
Access control
File security
Webhook verification
Audit logging
Security headers
Dependency scanning

Never store:

passwords
API secrets
OAuth secrets
payment credentials

as plaintext.

==================================================
57. API SECURITY
==================================================

Every endpoint must explicitly define:

Authentication:
required / optional / public

Authorization:
role / permission / ownership / policy

Tenant scope

Rate limit

Input schema

Output schema

Audit requirement

Idempotency requirement

==================================================
58. ERROR HANDLING
==================================================

Use a consistent production error model.

Errors must contain:

code
message
details when safe
requestId
fieldErrors where applicable

Do NOT expose:

stack traces
database details
internal paths
secrets
provider credentials

==================================================
59. TESTING
==================================================

Required test levels:

Unit
Integration
Repository
API
Authorization
State machine
Financial
Event
Job
Security
End-to-end

Critical flows must have end-to-end tests.

Especially:

Signup
Login
Workspace switch
Provider onboarding
Service creation
Problem submission
Discovery
Matching
Quote
Engagement
Funding
Project
Milestone
Acceptance
Completion
Outcome verification
Ledger
Refund
Payout
Dispute
Retainer

==================================================
60. PRODUCTION ARCHITECTURE OUTPUT
==================================================

Before implementation, produce:

01_DOMAIN_MAP.md

Include:

Domain
Purpose
Entities
Responsibilities
Dependencies
Public interfaces
Events
Permissions
Database ownership

02_SERVICE_BOUNDARIES.md

For every domain:

- module
- service
- repository
- controller
- background workers
- events
- external dependencies

03_DEPENDENCY_GRAPH.md

Show:

who depends on whom

and identify circular dependencies.

04_STATE_MACHINES.md

Document:

Engagement
Project
Milestone
Payment
Provider
Verification
Dispute
Retainer

05_AUTHORIZATION_MATRIX.md

User × Role × Organization × Workspace × Resource × Action

06_EVENT_CATALOG.md

Event name
version
producer
consumer
payload
idempotency
retry behavior

07_BACKEND_GAP_ANALYSIS.md

For every capability:

[✓] Existing and production-ready
[~] Existing but incomplete
[+] Needs implementation
[→] Needs integration
[!] Conflict/risk
[?] Requires investigation

08_BACKEND_IMPLEMENTATION_PLAN.md

Order implementation by dependency.

==================================================
61. IMPLEMENTATION ORDER
==================================================

Recommended dependency order:

PHASE A
Identity
Organization
Workspace
Membership
Authorization
Multi-tenancy

PHASE B
Provider
Talent
Skill
Evidence
Verification
Availability
Capacity

PHASE C
Demand
Discovery
Service
Solution
Outcome
Search
Matching

PHASE D
Engagement
Scope
Quote
Contract
Pricing
Commercial rules

PHASE E
Project
Execution
Tasks
Milestones
Deliverables
QA
Acceptance

PHASE F
Finance
Ledger
Refunds
Credits
Invoices
Payment abstraction
Payout abstraction

PHASE G
Trust
Reputation
Disputes
Fraud
Proof of Work
Outcome verification

PHASE H
Notifications
Communication
Documents
Calendar
Workflows
Events

PHASE I
Business
Enterprise
Procurement
Vendor management
Approvals
Workforce

PHASE J
Admin Control Tower
Analytics
Configuration
Integrations
Audit

PHASE K
AI infrastructure
Agent registry
Model registry
AI permissions
AI provenance
AI usage/cost

AI MODEL PROVIDER INTEGRATION COMES LATER.

PAYMENT PROVIDER INTEGRATION MAY COME LATER.

THE ARCHITECTURE MUST BE READY FOR BOTH NOW.

==================================================
62. DO NOT DO THESE THINGS
==================================================

DO NOT:

- build an MVP
- create fake backend responses
- create disconnected modules
- create duplicate user systems
- create duplicate provider systems
- create separate marketplace architectures
- hard-code pricing
- hard-code payment provider logic
- hard-code AI provider logic
- put business rules in controllers
- expose database entities directly
- allow frontend-only authorization
- mutate immutable financial history
- create uncontrolled microservices
- let agents execute unrestricted actions
- bypass audit logging
- use chat as the source of business state
- create placeholder endpoints
- mark incomplete functionality as complete

==================================================
63. FINAL EXECUTION RULE
==================================================

DO NOT start by coding blindly.

First:

AUDIT
→ MAP
→ COMPARE
→ IDENTIFY GAPS
→ DEFINE BOUNDARIES
→ DEFINE DEPENDENCIES
→ DEFINE DATA OWNERSHIP
→ DEFINE EVENTS
→ DEFINE PERMISSIONS
→ IMPLEMENT
→ TEST
→ INTEGRATE
→ HARDEN
→ VERIFY

After every implementation batch update:

BACKEND_STATUS.md

with:

[✓] Complete
[~] Partial
[+] Missing
[→] Integration required
[!] Risk
[?] Investigation required

For each item include:

Current state
Target state
Files changed
Database changes
API changes
Events
Tests
Remaining work
Dependencies

==================================================
64. FINAL DEFINITION OF DONE
==================================================

A backend capability is NOT complete merely because:

- a table exists
- an endpoint exists
- a controller exists
- frontend can call it

It is complete only when:

Domain logic exists
+
Persistence exists
+
Authorization exists
+
Validation exists
+
API contract exists
+
Events/workflows exist where required
+
Error handling exists
+
Audit exists where required
+
Tests exist
+
Observability exists
+
Frontend integration exists where applicable
+
Admin control exists where applicable
+
Security is addressed
+
Production failure cases are handled

The final backend must behave as one coherent platform.

The goal is:

USAM PLATFORM CORE
+
IDENTITY
+
ORGANIZATIONS
+
PROVIDERS
+
TALENT
+
SERVICES
+
SOLUTIONS
+
OUTCOMES
+
DISCOVERY
+
MATCHING
+
ENGAGEMENT
+
EXECUTION
+
TRUST
+
FINANCE
+
WORKFORCE
+
ADMIN
+
ANALYTICS
+
AI-READY INFRASTRUCTURE

with all domains connected through explicit contracts and events.

Do not stop at architecture documents.

After producing the architecture audit, begin implementing the missing production capabilities in dependency order.