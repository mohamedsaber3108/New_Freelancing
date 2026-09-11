# 03_DATA_MODEL_DATABASE.md

# USAM — COMPLETE PRODUCTION DATA MODEL & DATABASE ARCHITECTURE

You are now responsible for designing and implementing the COMPLETE production-grade database architecture for the USAM platform.

USAM is NOT a generic freelance marketplace.

It is an AI-powered Talent, Services, Solutions & Outcomes Platform where:

PROBLEM / GOAL
→ DISCOVERY
→ SOLUTION ROUTER
→ SCOPE
→ PRICE
→ PROVIDER / TEAM
→ ENGAGEMENT
→ CONTRACT
→ EXECUTION
→ QA
→ ACCEPTANCE
→ VERIFIED OUTCOME
→ PAYMENT / PAYOUT
→ PROOF-OF-WORK
→ REPUTATION
→ RE-MATCH / RETAINER / LEARNING

The database must support the complete platform architecture already defined in:

01_BACKEND_DOMAIN_ARCHITECTURE.md
02_ALL_ENGINES_AND_FEATURES.md

AND the canonical USAM Product Blueprint.

DO NOT create an MVP database.

DO NOT create a simplified demo schema.

DO NOT remove advanced capabilities because they may be implemented later.

The database architecture must be capable of supporting the full production product.

--------------------------------------------------
0. FIRST — READ EVERYTHING
--------------------------------------------------

Before modifying anything:

1. Read:
   - 01_BACKEND_DOMAIN_ARCHITECTURE.md
   - 02_ALL_ENGINES_AND_FEATURES.md
   - the canonical product blueprint
   - all existing backend/database/schema/migration files
   - ORM configuration
   - environment configuration
   - seed files
   - fixtures
   - repositories
   - services
   - controllers
   - DTOs
   - validators
   - existing API contracts
   - existing frontend service contracts where useful

2. Inspect the existing repository.

3. Determine:
   - database engine
   - ORM/query layer
   - existing schema
   - existing tables
   - existing relationships
   - existing migrations
   - existing indexes
   - existing constraints
   - existing enums
   - existing seed data
   - existing soft-delete behavior
   - existing audit behavior
   - existing tenant behavior
   - existing event storage
   - existing financial records

4. DO NOT blindly replace existing database structures.

5. Reuse existing working structures where they are architecturally correct.

6. If an existing structure conflicts with the canonical architecture:
   - document the conflict
   - determine the safest migration path
   - preserve backwards compatibility where practical
   - do not silently destroy existing data

7. Do not invent current repository behavior.

--------------------------------------------------
1. DATABASE DESIGN PRINCIPLES
--------------------------------------------------

The database must be:

- production-grade
- normalized where appropriate
- intentionally denormalized where required for performance
- multi-tenant
- auditable
- event-aware
- financially consistent
- AI-ready
- search-ready
- analytics-ready
- scalable
- secure
- migration-safe
- idempotent
- transaction-safe

Do NOT turn every capability into a separate database.

Prefer one coherent transactional database for transactional domain data.

Use external systems only where justified:

- relational database → source of truth
- object storage → files/assets
- search engine → search index
- vector infrastructure → embeddings/vector retrieval
- event broker/queue → asynchronous processing
- analytics warehouse → analytical workloads

Never make a search index, cache, vector database, or analytics warehouse the transactional source of truth.

--------------------------------------------------
2. DOMAIN → DATABASE BOUNDARY
--------------------------------------------------

Create an explicit mapping:

DOMAIN
→ MODULE
→ TABLES
→ PRIMARY RELATIONSHIPS
→ OWNERSHIP
→ EVENTS
→ INDEXES
→ SECURITY / TENANCY

At minimum cover:

1. Identity
2. Accounts
3. Organizations
4. Workspaces
5. Memberships
6. Roles
7. Permissions
8. Providers
9. Provider members
10. Provider capabilities
11. Talent
12. Skills
13. Skill evidence
14. Skill assessments
15. Skill recency
16. Industries
17. Technologies
18. Services
19. Service packages
20. Add-ons
21. Solutions
22. Solution components
23. Outcomes
24. Outcome metrics
25. Problems / Requests
26. Discovery
27. Search
28. Matching
29. Match explanations
30. Matching feedback
31. Pricing
32. Quotes
33. Teams
34. Team composition
35. Capacity
36. Availability
37. Scheduling
38. Engagements
39. Engagement state
40. Scope
41. Change orders
42. Contracts
43. Projects
44. Milestones
45. Tasks
46. Deliverables
47. Deliverable versions
48. Acceptance
49. QA
50. Incidents
51. Risks
52. Responsibilities
53. Dependencies
54. Outcome verification
55. Proof of Work
56. Reputation
57. Reviews
58. Trust
59. Verification
60. Fraud/risk signals
61. Disputes
62. Payments
63. Payouts
64. Fees
65. Credits
66. Refunds
67. Compensation
68. Financial Ledger
69. Invoices
70. Subscriptions
71. Retainers
72. Existing Project Continuation
73. Communications
74. Conversations
75. Messages
76. Notifications
77. Workflows
78. Calendar
79. Documents
80. Files
81. CRM
82. Talent Pools
83. Vendors
84. Procurement
85. Approvals
86. Enterprise compliance
87. Integrations
88. API keys
89. Webhooks
90. Events
91. Audit logs
92. Search indexing
93. Recommendations
94. Analytics
95. AI agents
96. Agent permissions
97. AI runs
98. AI memory
99. AI provenance
100. AI model registry
101. Configuration
102. Feature flags
103. Localization
104. Marketplace governance
105. Cold-start data
106. Anti-gaming signals
107. Support
108. Moderation

--------------------------------------------------
3. IDENTITY MODEL
--------------------------------------------------

Do NOT use:

User = Freelancer

or:

User = Client

or:

User = Company

Instead model identity separately from business roles.

Minimum conceptual model:

User
Account
Organization
Workspace
Membership
Role
Permission
Provider

A single User must be able to:

- work as freelancer
- belong to an agency
- belong to a company
- manage an organization
- hire providers
- participate in projects
- operate as enterprise admin

without duplicating identity.

Support:

- user status
- email verification
- phone verification
- authentication providers
- OAuth identities
- password credentials
- sessions
- refresh tokens
- MFA readiness
- security events

--------------------------------------------------
4. ORGANIZATION / WORKSPACE MODEL
--------------------------------------------------

Model:

Organization
→ Workspace
→ Members
→ Roles
→ Permissions

Support:

- multiple workspaces
- workspace switching
- departments
- teams
- delegated access
- invitations
- membership lifecycle
- ownership
- organization settings
- billing ownership
- project ownership
- data isolation

Enterprise must be able to operate multiple teams/departments without duplicating users.

--------------------------------------------------
5. MULTI-TENANCY
--------------------------------------------------

Define exactly where tenant isolation applies.

At minimum consider:

tenant_id / organization_id / workspace_id relationships for:

- projects
- engagements
- documents
- files
- conversations
- messages
- financial records
- procurement
- vendors
- talent pools
- AI context
- memory
- integrations
- analytics
- audit logs

Do not blindly add tenant_id to every global reference table.

Clearly classify:

GLOBAL DATA
vs
TENANT DATA
vs
USER DATA
vs
PROVIDER DATA
vs
WORKSPACE DATA.

Document every decision.

--------------------------------------------------
6. PROVIDER DATA MODEL
--------------------------------------------------

Provider is an abstraction.

Provider types:

- Freelancer
- Specialist
- Expert
- Consultant
- Team / Squad
- Agency
- Company / Vendor

Design a model where provider type does NOT require duplicated tables.

Support:

Provider
Provider Type
Provider Members
Provider Roles
Provider Profile
Provider Skills
Provider Services
Provider Availability
Provider Capacity
Provider Assignments
Provider Verification
Provider Performance
Provider Reputation
Provider Earnings
Provider Clients
Provider CRM
Provider Projects

Provider membership must support:

- owner
- admin
- manager
- delivery member
- finance
- sales
- subcontractor
- reviewer
- custom roles

--------------------------------------------------
7. SKILL ONTOLOGY
--------------------------------------------------

Do NOT store skills only as free-text strings.

Create:

Skill
Skill Alias
Skill Category
Skill Relationship
Skill Level
Skill Evidence
Skill Assessment
Skill Recency
Skill Verification
Skill Claim

Support relationships:

Skill
→ parent
→ child
→ related
→ prerequisite
→ substitute
→ technology
→ industry
→ service
→ project
→ outcome

Skill evidence must support:

- portfolio
- project
- assessment
- certification
- verified delivery
- client evidence
- work sample
- external evidence

Track:

evidence strength
evidence date
verification state
last used
confidence
source
recency

--------------------------------------------------
8. INDUSTRY / TECHNOLOGY GRAPH
--------------------------------------------------

Create structured entities for:

Industry
Industry Category
Technology
Technology Version
Technology Relationship

Support relationships between:

Industry ↔ Skill
Industry ↔ Technology
Technology ↔ Skill
Technology ↔ Service
Technology ↔ Solution
Technology ↔ Project
Technology ↔ Outcome

This must support future graph-based matching.

--------------------------------------------------
9. SERVICE MODEL
--------------------------------------------------

Service must be a structured commercial object.

Model:

Service
Service Version
Service Category
Service Package
Package Deliverable
Package Add-on
Pricing Rule
Delivery Rule
Service Availability

Support:

Basic
Standard
Premium

without hardcoding only three packages.

Allow future package structures.

Store:

- scope
- deliverables
- exclusions
- timeline
- revisions
- assumptions
- acceptance criteria
- SLA
- price
- currency
- availability
- provider
- version
- status

Never mutate historical service definitions used by completed engagements.

Use versioning.

--------------------------------------------------
10. SOLUTION MODEL
--------------------------------------------------

A Solution is NOT simply a Service.

Model:

Solution
Solution Version
Solution Component
Solution Role
Solution Service
Solution Dependency
Solution Pricing
Solution Outcome
Solution Risk

A solution can contain:

- multiple services
- multiple providers
- multiple roles
- multiple milestones
- multiple dependencies

Support:

solution templates
custom solutions
AI-generated solution drafts
human-approved solutions

--------------------------------------------------
11. OUTCOME MODEL
--------------------------------------------------

Outcome is the measurable result.

Model:

Outcome
Outcome Metric
Outcome Target
Outcome Baseline
Outcome Measurement
Outcome Verification
Outcome Benchmark
Outcome Responsibility

Store:

- metric
- baseline
- target
- measurement method
- measurement source
- measurement period
- confidence
- verification status

Do NOT store "successful = true" as the only outcome model.

--------------------------------------------------
12. PROBLEM / DEMAND MODEL
--------------------------------------------------

Create a first-class Problem / Request entity.

Support:

- text input
- voice transcription reference
- structured requirements
- goals
- constraints
- budget
- timeline
- industry
- technologies
- desired outcome
- urgency
- confidentiality
- location
- language
- engagement preference

A problem must be traceable through:

Problem
→ Discovery
→ Solution Recommendation
→ Scope
→ Quote
→ Engagement

--------------------------------------------------
13. DISCOVERY MODEL
--------------------------------------------------

Store discovery sessions.

Support:

Discovery Session
Discovery Input
Clarification
Constraint
Goal
Recommendation
Rejected Recommendation
User Override

The platform must remember:

What the user asked for
What AI inferred
What was recommended
Why it was recommended
What the user accepted/rejected

This is important for future matching improvement.

--------------------------------------------------
14. SEARCH MODEL
--------------------------------------------------

Transactional DB remains source of truth.

Create structures for:

Searchable Entity
Search Index State
Search Document Version
Embedding Reference
Indexing Job

Search entities include:

- Talent
- Services
- Solutions
- Teams
- Projects
- Proof of Work
- Outcomes

Track:

- indexed_at
- index_version
- embedding_version
- ranking_version
- indexing_status
- failure_reason

--------------------------------------------------
15. MATCHING MODEL
--------------------------------------------------

Matching must be persistent and explainable.

Model:

Match Request
Candidate Match
Match Score
Match Factor
Match Explanation
Match Decision
Match Feedback
Match Outcome

Store individual factors such as:

- skill fit
- evidence fit
- industry fit
- technology fit
- availability
- budget
- timeline
- location
- language
- reputation
- complexity
- past outcome similarity
- project similarity
- risk
- client preferences

Do NOT store only one opaque score.

Support score versioning.

--------------------------------------------------
16. TEAM COMPOSER
--------------------------------------------------

Teams may be:

- predefined
- dynamic
- AI-composed
- human-composed

Model:

Team
Team Member
Team Role
Team Skill Requirement
Team Composition
Composition Version
Composition Decision
Composition Change

Dynamic recomposition must preserve historical compositions.

If provider A was replaced by provider B:

DO NOT overwrite the original assignment.

Create an explicit composition change record.

--------------------------------------------------
17. CAPACITY / AVAILABILITY
--------------------------------------------------

Separate:

Calendar availability
from
Work capacity.

Model:

Availability
Capacity Commitment
Capacity Allocation
Assignment
Schedule Block

States:

AVAILABLE
TENTATIVE
COMMITTED
FULLY_BOOKED

Prevent double-booking at the database/application transaction level.

--------------------------------------------------
18. ENGAGEMENT MODEL
--------------------------------------------------

Create one unified Engagement entity.

Engagement types:

- Talent Hire
- Service
- Consultation
- Solution
- Custom Project
- Team
- Agency
- Managed Outcome
- Retainer
- Existing Project Continuation

Do NOT create ten independent project systems.

Use:

Engagement
Engagement Type
Engagement Participant
Engagement Scope
Engagement Commercial Terms
Engagement State

Historical terms must be immutable after acceptance unless changed through Change Order.

--------------------------------------------------
19. ENGAGEMENT STATE MACHINE
--------------------------------------------------

Persist state transitions.

Example:

DRAFT
→ QUOTED
→ ACCEPTED
→ FUNDED
→ ACTIVE
→ REVIEW
→ COMPLETED

Alternative:

CANCELLED
DISPUTED
PAUSED
SUSPENDED

Create:

Engagement State
State Transition
Transition Actor
Transition Reason
Transition Metadata

Every transition must be auditable.

Never update state without recording the transition.

--------------------------------------------------
20. SCOPE + CHANGE ORDERS
--------------------------------------------------

Model:

Scope
Scope Version
Deliverable
Acceptance Criterion
Change Request
Change Order
Change Order Item
Change Order Approval

Scope changes must preserve history.

Support:

- client requested change
- provider requested change
- AI suggested change
- approved
- rejected
- pricing impact
- timeline impact
- resource impact

--------------------------------------------------
21. CONTRACT MODEL
--------------------------------------------------

Create:

Contract
Contract Version
Contract Party
Contract Clause
Contract Signature
Contract Event

Support:

- provider agreement
- client agreement
- enterprise procurement agreement
- retainer
- managed outcome
- NDA
- IP ownership
- confidentiality
- SLA
- acceptance rules
- payment rules

Never mutate signed historical contracts.

--------------------------------------------------
22. PROJECT MODEL
--------------------------------------------------

Project is execution context.

Model:

Project
Project Member
Project Role
Milestone
Task
Task Dependency
Deliverable
Deliverable Version
Review
Comment
Approval

Support:

Kanban/list/timeline/calendar views without duplicating execution data.

--------------------------------------------------
23. DELIVERABLE MODEL
--------------------------------------------------

Deliverable must be versioned.

Model:

Deliverable
Deliverable Version
Submission
Review
Review Comment
Acceptance

Store:

- version
- submitted_by
- submitted_at
- file references
- links
- status
- review result
- acceptance status

Never destroy previous versions.

--------------------------------------------------
24. QA MODEL
--------------------------------------------------

Support:

QA Plan
QA Check
QA Result
QA Reviewer
QA Evidence
QA Issue
QA Resolution

QA can be:

- AI QA
- provider self-QA
- peer QA
- human expert QA
- client review

Track confidence and source.

--------------------------------------------------
25. INCIDENT / RISK / RESPONSIBILITY
--------------------------------------------------

Create:

Incident
Risk
Risk Signal
Risk Assessment
Mitigation
Escalation
Responsibility Assignment
Dependency

Responsibility must distinguish:

Platform
Provider
Client
External Dependency

Never assign blame based only on a single event.

Store evidence.

--------------------------------------------------
26. ACCEPTANCE
--------------------------------------------------

Create explicit acceptance records.

Support:

- milestone acceptance
- deliverable acceptance
- rejection
- revision request
- timeout
- auto-escalation
- dispute trigger

Store:

accepted_by
accepted_at
criteria
evidence
decision
reason

--------------------------------------------------
27. OUTCOME VERIFICATION
--------------------------------------------------

Model:

Outcome Verification
Outcome Measurement
Outcome Evidence
Outcome Benchmark
Outcome Confidence

Verification can be:

- automatic
- AI-assisted
- provider-submitted
- client-confirmed
- human-reviewed

Track:

verification method
verification actor
confidence
measurement source
timestamp

--------------------------------------------------
28. PROOF OF WORK
--------------------------------------------------

Proof of Work is a first-class entity.

Model:

ProofOfWork
ProofVersion
ProofEvidence
ProofMetric
ProofProject
ProofOutcome
ProofVisibility

Support:

- public
- private
- anonymized
- client-only
- enterprise-confidential

Never expose confidential project information automatically.

--------------------------------------------------
29. REPUTATION MODEL
--------------------------------------------------

Do NOT reduce reputation to:

rating = 4.9

Create decomposed reputation.

Model:

Reputation Profile
Reputation Dimension
Reputation Event
Review
Review Dimension
Verified Review
Performance Record

Dimensions can include:

- reliability
- quality
- communication
- delivery
- outcome success
- complexity-adjusted performance
- repeat work
- responsiveness
- professionalism

Support context:

industry
service
technology
project complexity
engagement type

Reputation must be versionable.

--------------------------------------------------
30. VERIFICATION
--------------------------------------------------

Create:

Verification Case
Verification Type
Verification Evidence
Verification Result
Verification Level
Verification Reviewer

Support:

Identity
Email
Phone
Professional
Skill
Company
Business
Portfolio
Certification

Verification levels must be explicit.

--------------------------------------------------
31. TRUST / FRAUD / RISK
--------------------------------------------------

Create:

Risk Profile
Risk Signal
Fraud Signal
Trust Event
Device Reference
Behavior Signal
Account Risk State

Do not store sensitive raw device data unnecessarily.

Store minimum necessary signals and references.

Support:

risk scoring
manual review
automated review
appeals
suspension
reinstatement

--------------------------------------------------
32. DISPUTES
--------------------------------------------------

Model:

Dispute
Dispute Party
Dispute Claim
Dispute Evidence
Dispute Event
Dispute Resolution
Refund Decision
Compensation Decision

Disputes must link to:

engagement
scope
deliverable
payment
contract
acceptance

--------------------------------------------------
33. FINANCIAL LEDGER
--------------------------------------------------

THIS IS CRITICAL.

Create an immutable internal financial ledger.

Do NOT treat Stripe/Paymob/etc. as the only source of financial truth.

Model:

Ledger
Ledger Account
Ledger Entry
Ledger Transaction
Ledger Line
Fee
Commission
Credit
Refund
Adjustment
Provider Earning
Platform Revenue
Tax
Payout Liability

Every financial mutation must create immutable ledger records.

Support:

GMV
platform fees
provider payouts
managed margin
refunds
credits
taxes
adjustments
deferred revenue
subscription revenue

Use decimal / numeric types.

NEVER use floating point for money.

Store:

amount
currency
exchange rate where applicable
source
reference
created_at

--------------------------------------------------
34. PAYMENT ABSTRACTION
--------------------------------------------------

Create:

Payment
Payment Attempt
Payment Provider
Payment Method Reference
Payment Intent
Payment Event

Payment provider is execution infrastructure.

The internal ledger remains the financial source of truth.

Support future providers without redesigning the financial model.

--------------------------------------------------
35. PAYOUTS
--------------------------------------------------

Model:

Payout Account
Payout
Payout Attempt
Payout Event
Payout Hold
Payout Release

Support:

pending
eligible
processing
paid
failed
held
reversed

--------------------------------------------------
36. REFUNDS / CREDITS / COMPENSATION
--------------------------------------------------

Create policy-aware records.

Flow:

Cancellation
→ Policy Evaluation
→ Refund / Partial Refund / Credit / Provider Compensation
→ Ledger Entry

Different engagement types may have different policies.

Do not hardcode refund logic into payment controllers.

--------------------------------------------------
37. INVOICES
--------------------------------------------------

Model:

Invoice
Invoice Line
Invoice Adjustment
Invoice Payment
Invoice Status

Support:

client invoices
enterprise invoices
provider invoices where applicable
taxes
credits
refunds
currency
billing periods

--------------------------------------------------
38. RETAINERS
--------------------------------------------------

Retainer is an operating relationship.

Model:

Retainer
Retainer Scope
Retainer Capacity
Retainer Deliverable
Retainer Usage
Retainer SLA
Retainer Renewal
Retainer Overage
Retainer Pause
Retainer Termination
Retainer Billing Period

Do not model retainer as merely recurring payment.

--------------------------------------------------
39. EXISTING PROJECT CONTINUATION
--------------------------------------------------

Support clients who bring an existing project.

Model:

Continuation Request
Imported Project
Imported Task
Imported Deliverable
Imported Context
Continuation Mapping

AI may analyze imported context but must not automatically expose confidential information.

--------------------------------------------------
40. COMMUNICATION
--------------------------------------------------

Model:

Conversation
Conversation Participant
Message
Message Attachment
Message Reaction
Message Read State
Message Edit History

Support:

client-provider
team
enterprise
support
AI-assisted conversations

AI-generated messages must be identifiable internally.

--------------------------------------------------
41. NOTIFICATIONS
--------------------------------------------------

Create:

Notification
Notification Preference
Notification Delivery
Notification Template

Channels:

- in-app
- email
- push
- future SMS/WhatsApp if integrated

Separate business workflow decisions from notification delivery.

--------------------------------------------------
42. WORKFLOW
--------------------------------------------------

Model:

Workflow
Workflow Version
Workflow Trigger
Workflow Step
Workflow Execution
Workflow Action
Workflow Failure

Workflow decides WHAT happens.

Notification decides HOW the user is informed.

--------------------------------------------------
43. EVENTS
--------------------------------------------------

Create durable domain event storage.

Model:

Event
Event Type
Aggregate
Aggregate ID
Payload
Version
Correlation ID
Causation ID
Actor
Tenant
Timestamp

Examples:

ProjectCompleted
OutcomeVerified
PaymentReleased
ProofOfWorkCreated
ReputationUpdated
MatchingModelUpdated
RecommendationGenerated

Events must support:

idempotency
replay
audit
debugging
event versioning

--------------------------------------------------
44. AUDIT LOG
--------------------------------------------------

Create immutable audit logs.

Track:

- authentication
- permission changes
- organization changes
- financial operations
- contract changes
- scope changes
- AI actions
- admin actions
- security events
- data exports
- sensitive access

Store:

actor
action
resource
resource_id
before
after
reason
timestamp
request/correlation ID

Be careful with sensitive data in before/after snapshots.

--------------------------------------------------
45. DOCUMENTS / FILES
--------------------------------------------------

Database stores metadata.

Object storage stores actual files.

Model:

Document
File
File Version
File Access
File Permission
File Scan
File Classification
File Relationship

Support:

- project files
- portfolio
- contracts
- invoices
- proof
- enterprise documents
- secure data room

Never store large binary files directly inside transactional tables unless explicitly justified.

--------------------------------------------------
46. SECURE DATA ROOM
--------------------------------------------------

Model:

DataRoom
DataRoom Member
DataRoom Permission
DataRoom File
DataRoom Access Event

Support:

- confidential projects
- enterprise procurement
- NDA-protected documents
- restricted proof-of-work

Access must be auditable.

--------------------------------------------------
47. CRM
--------------------------------------------------

Provider CRM:

Lead
Contact
Company
Opportunity
Interaction
FollowUp
CRM Note
CRM Task

Client CRM:

Provider Relationship
Favorite
Past Engagement
Rehire Signal
Relationship Score

Do not duplicate the identity system.

--------------------------------------------------
48. TALENT POOLS
--------------------------------------------------

Model:

TalentPool
TalentPool Member
TalentPool Rule
TalentPool Permission
TalentPool Event

Support:

- personal pools
- company pools
- enterprise private talent clouds
- role-based access
- private providers
- saved candidates
- rehire pools

--------------------------------------------------
49. VENDOR MANAGEMENT
--------------------------------------------------

Enterprise vendor model:

Vendor
Vendor Profile
Vendor Verification
Vendor Contract
Vendor Risk
Vendor Performance
Vendor Rate Card
Vendor Relationship

A Vendor may be:

Agency
Company
Team
Individual where appropriate

--------------------------------------------------
50. PROCUREMENT
--------------------------------------------------

Model:

Procurement Request
Purchase Request
Budget
Budget Allocation
Approval
Approval Step
Approval Decision
Purchase Order
Vendor Selection

Support enterprise procurement workflows without coupling them to consumer checkout.

--------------------------------------------------
51. AI DATA MODEL
--------------------------------------------------

AI is infrastructure across the platform.

Create:

AI Agent
Agent Version
Agent Permission
Agent Tool
Agent Run
Agent Step
Agent Action
Agent Approval
AI Model
AI Model Version
Model Provider
Model Routing Rule
AI Cost Record
AI Evaluation
AI Feedback

Every AI agent must have:

identity
role
permissions
scope
tools
data access
approval thresholds
audit trail

--------------------------------------------------
52. AI MEMORY
--------------------------------------------------

Create memory layers:

User Memory
Client Memory
Provider Memory
Project Memory
Workspace Memory
Organization Memory

Each memory item must have:

owner
scope
source
confidence
created_at
updated_at
expires_at where appropriate
visibility
permission
provenance

Do NOT create unrestricted global AI memory.

--------------------------------------------------
53. AI PROVENANCE
--------------------------------------------------

Track:

AI output
source documents
retrieved context
model
model version
prompt version
agent version
tools used
human approval
input references
output references

This is required for debugging and trust.

--------------------------------------------------
54. EMBEDDINGS / VECTOR REFERENCES
--------------------------------------------------

Do not necessarily store vectors in the primary relational schema unless the selected database architecture justifies it.

At minimum create:

Embedding Reference
Entity Type
Entity ID
Embedding Model
Embedding Version
Vector Store Reference
Created At

Allow re-embedding when model versions change.

--------------------------------------------------
55. MODEL REGISTRY
--------------------------------------------------

Model:

AI Model
Model Version
Provider
Capability
Context Limit
Cost Profile
Availability
Status
Evaluation Score
Risk Classification

Support:

active
deprecated
suspended

Never hardcode one model throughout the backend.

--------------------------------------------------
56. AGENT REGISTRY
--------------------------------------------------

Model:

Agent
Agent Version
Agent Capability
Agent Tool
Agent Permission
Agent Scope
Agent Status
Agent Evaluation

Support rollback and versioning.

--------------------------------------------------
57. CONFIGURATION
--------------------------------------------------

Create centralized configuration entities.

Support:

Country
Region
Currency
Timezone
Feature Flag
Configuration
Policy Version
Pricing Configuration
Verification Configuration
Payment Configuration

Architecture:

Country
→ Configuration
→ Features
→ Policies
→ Pricing
→ Payment Methods
→ Verification Requirements

Do NOT hardcode country-specific logic throughout services.

--------------------------------------------------
58. LOCALIZATION
--------------------------------------------------

Support:

Language
Translation Key
Translation
Locale
Currency
Timezone
Country Policy

Localization includes more than text.

--------------------------------------------------
59. MARKETPLACE GOVERNANCE
--------------------------------------------------

Model:

Ranking Version
Ranking Rule
Ranking Feature
Experiment
Experiment Variant
ColdStart Rule
AntiGaming Rule
Fairness Policy
AI Disclosure Policy

Store enough metadata to explain why an item was ranked.

--------------------------------------------------
60. RECOMMENDATION SYSTEM
--------------------------------------------------

Model:

Recommendation
Recommendation Context
Recommendation Candidate
Recommendation Decision
Recommendation Feedback

Track:

shown
clicked
accepted
rejected
converted
successful

This creates the learning loop:

Recommendation
→ Action
→ Engagement
→ Outcome
→ Feedback
→ Model Improvement

--------------------------------------------------
61. ANALYTICS
--------------------------------------------------

Transactional database must not become the primary analytics warehouse.

Create only operational analytics references where necessary.

Support event-based analytics export.

Metrics include:

- GMV
- take rate
- revenue
- provider earnings
- utilization
- conversion
- match success
- outcome success
- repeat clients
- retainer conversion
- AI cost
- AI success
- marketplace liquidity
- supply/demand balance

--------------------------------------------------
62. API / INTEGRATION MODEL
--------------------------------------------------

Model:

Integration
Integration Credential Reference
API Key
Webhook Endpoint
Webhook Delivery
Webhook Event
External Account
External Object Mapping

Never store raw credentials in ordinary tables.

Use secret management references.

--------------------------------------------------
63. DATA SECURITY
--------------------------------------------------

For every table classify:

PUBLIC
INTERNAL
CONFIDENTIAL
RESTRICTED
SENSITIVE

Define:

- who can read
- who can write
- who can export
- retention
- deletion
- audit requirement

Avoid storing unnecessary PII.

--------------------------------------------------
64. SOFT DELETE / RETENTION
--------------------------------------------------

Define where soft delete is appropriate.

Not every table should use soft delete.

Historical financial, audit, contract, event, and legal records generally require immutability/retention rather than deletion.

Create explicit:

deleted_at
archived_at
retention_policy

only where appropriate.

--------------------------------------------------
65. DATABASE CONSTRAINTS
--------------------------------------------------

Define:

PRIMARY KEYS
FOREIGN KEYS
UNIQUE CONSTRAINTS
CHECK CONSTRAINTS
NOT NULL RULES
ENUMS / STATUS TYPES
COMPOSITE UNIQUE KEYS

Prevent invalid states at database level where possible.

Do not rely entirely on application validation.

--------------------------------------------------
66. INDEXING STRATEGY
--------------------------------------------------

For every important table define indexes based on real access patterns.

Consider:

- tenant_id
- workspace_id
- organization_id
- provider_id
- client_id
- engagement_id
- project_id
- status
- created_at
- updated_at
- foreign keys
- unique business identifiers

For high-volume tables consider:

- composite indexes
- partial indexes
- covering indexes
- time-based partitioning where justified

Do not create indexes blindly.

Every non-trivial index must have a reason.

--------------------------------------------------
67. HIGH-VOLUME TABLES
--------------------------------------------------

Identify expected high-growth tables:

- events
- audit logs
- messages
- notifications
- AI runs
- AI steps
- ledger entries
- payment events
- webhook deliveries
- analytics events
- search indexing jobs

Design retention, partitioning, indexing and archival strategy.

--------------------------------------------------
68. TRANSACTIONS
--------------------------------------------------

Define transaction boundaries for:

- engagement acceptance
- funding
- milestone acceptance
- payment release
- payout creation
- refund
- change order approval
- contract acceptance
- provider assignment
- capacity reservation

Avoid distributed transactions where possible.

Use:

transactional outbox
idempotency keys
optimistic locking
unique constraints

where appropriate.

--------------------------------------------------
69. IDEMPOTENCY
--------------------------------------------------

Every externally-triggered financial or state-changing operation must support idempotency.

Model:

Idempotency Key
Request Hash
Actor
Operation
Response Reference
Created At
Expires At

Prevent:

duplicate payments
duplicate payouts
duplicate ledger entries
duplicate webhook processing
duplicate state transitions

--------------------------------------------------
70. CONCURRENCY
--------------------------------------------------

Explicitly handle:

- two clients booking same provider
- two users editing same scope
- simultaneous milestone approval
- duplicate payment webhooks
- concurrent change orders
- provider capacity race conditions

Define locking / optimistic concurrency strategy.

--------------------------------------------------
71. VERSIONING
--------------------------------------------------

Version where historical correctness matters:

- services
- packages
- solutions
- scopes
- contracts
- deliverables
- team compositions
- rankings
- AI models
- agents
- policies
- pricing
- outcome definitions

Never rewrite historical business facts.

--------------------------------------------------
72. DATABASE NAMING STANDARD
--------------------------------------------------

Choose one naming convention and apply it consistently.

Examples:

snake_case table names
plural table names
uuid primary keys
created_at
updated_at
deleted_at

OR preserve the repository's established convention if already valid.

Do not mix naming styles.

--------------------------------------------------
73. DATABASE MIGRATION STRATEGY
--------------------------------------------------

Generate migrations safely.

Requirements:

- forward migration
- rollback where practical
- zero/low downtime strategy for production
- backfill strategy
- index creation strategy
- large-table migration strategy
- compatibility with existing records

Never delete or rename production columns blindly.

--------------------------------------------------
74. SEED DATA
--------------------------------------------------

Create deterministic seed data for:

- roles
- permissions
- provider types
- engagement types
- skills
- categories
- industries
- technologies
- configuration
- system policies

Seed data must be idempotent.

Do NOT create fake production users or fake financial transactions.

--------------------------------------------------
75. DATABASE DIAGRAM
--------------------------------------------------

Produce:

1. high-level ERD
2. identity/org ERD
3. marketplace ERD
4. engagement/project ERD
5. finance ERD
6. AI ERD
7. enterprise/procurement ERD
8. trust/reputation ERD

Use Mermaid where appropriate.

--------------------------------------------------
76. COMPLETE TABLE CATALOG
--------------------------------------------------

Create a definitive table catalog.

For every table provide:

TABLE
PURPOSE
DOMAIN
TENANCY
PRIMARY KEY
IMPORTANT FOREIGN KEYS
IMPORTANT COLUMNS
STATUS ENUMS
UNIQUE CONSTRAINTS
INDEXES
SOFT DELETE?
AUDIT REQUIRED?
EVENTS
RETENTION
SECURITY CLASSIFICATION

No undocumented production table.

--------------------------------------------------
77. RELATIONSHIP MATRIX
--------------------------------------------------

Produce:

ENTITY A
RELATIONSHIP
ENTITY B
CARDINALITY
OWNERSHIP
DELETE BEHAVIOR
TENANCY RULE

Examples:

User → Membership → Workspace

Provider → ProviderMember → User

Engagement → Participant → Provider

Engagement → Project

Project → Milestone

Milestone → Deliverable

Deliverable → Acceptance

Engagement → Financial Transactions

Outcome → Verification

ProofOfWork → Reputation

--------------------------------------------------
78. DATA OWNERSHIP
--------------------------------------------------

Every major entity must have one clear owner domain.

For example:

Identity owns User.

Organization owns Workspace.

Provider domain owns Provider.

Engagement owns Engagement state.

Finance owns Ledger.

AI Platform owns Agent execution.

Do not allow multiple services to independently own the same source-of-truth record.

--------------------------------------------------
79. EVENT → DATA CONSISTENCY
--------------------------------------------------

For every critical event define:

EVENT
→ AGGREGATE
→ DATABASE MUTATION
→ OUTBOX EVENT
→ CONSUMERS

Example:

OutcomeVerified
→ OutcomeVerification
→ Engagement update
→ Payment workflow
→ Ledger
→ Proof of Work
→ Reputation
→ Recommendation learning

--------------------------------------------------
80. API → DATABASE CONTRACT
--------------------------------------------------

For every major API domain map:

API
→ Service
→ Domain
→ Tables
→ Transaction
→ Events

Ensure API DTOs do not expose raw database models blindly.

Do not couple frontend contracts directly to internal persistence structures.

--------------------------------------------------
81. PERFORMANCE
--------------------------------------------------

Define expected query patterns.

For major endpoints specify:

- primary query
- joins
- indexes
- pagination
- sorting
- filtering
- caching opportunity
- search-engine delegation where appropriate

Pagination must be scalable.

Avoid offset pagination for extremely high-volume event-like datasets where cursor pagination is more appropriate.

--------------------------------------------------
82. SEARCH / VECTOR / RELATIONAL CONSISTENCY
--------------------------------------------------

Define:

SOURCE OF TRUTH
→ CHANGE EVENT
→ INDEXING PIPELINE
→ SEARCH INDEX

and:

SOURCE OF TRUTH
→ EMBEDDING JOB
→ VECTOR INDEX

Search/vector systems must be rebuildable from transactional source data.

--------------------------------------------------
83. FINANCIAL CONSISTENCY
--------------------------------------------------

Define invariants such as:

sum(debits) = sum(credits)

where double-entry accounting is used.

A completed payment must reconcile with:

Payment
→ Ledger
→ Invoice
→ Provider earning
→ Platform revenue
→ Payout liability

No financial operation should depend solely on frontend state.

--------------------------------------------------
84. DATA QUALITY
--------------------------------------------------

Create database/data-quality checks for:

- orphan records
- invalid states
- duplicate identities
- duplicate ledger entries
- missing tenant ownership
- broken foreign references
- impossible engagement transitions
- negative/invalid financial states
- duplicate provider assignments
- capacity conflicts
- invalid verification states

--------------------------------------------------
85. BACKUP / RECOVERY
--------------------------------------------------

Define:

- backup frequency
- point-in-time recovery
- retention
- restore testing
- disaster recovery
- RPO
- RTO

These are architecture requirements, not optional future notes.

--------------------------------------------------
86. PRIVACY / DATA LIFECYCLE
--------------------------------------------------

Define lifecycle:

COLLECT
→ STORE
→ USE
→ SHARE
→ ARCHIVE
→ DELETE / ANONYMIZE

Support:

- user data export
- account deletion
- anonymization
- enterprise retention
- legal hold

Financial/audit/legal records must follow their own retention policies.

--------------------------------------------------
87. DATABASE OBSERVABILITY
--------------------------------------------------

Monitor:

- slow queries
- connection pool
- locks
- deadlocks
- replication lag if applicable
- storage growth
- index health
- failed migrations
- transaction failures
- high-volume table growth

--------------------------------------------------
88. TESTING
--------------------------------------------------

Create tests for:

- constraints
- foreign keys
- tenant isolation
- permission boundaries
- transaction integrity
- idempotency
- concurrency
- state transitions
- financial invariants
- migration correctness
- seed idempotency

Especially test:

Tenant A cannot access Tenant B data.

User A cannot access restricted project data.

Provider cannot modify client-owned financial records.

AI agent cannot exceed delegated permissions.

--------------------------------------------------
89. IMPLEMENTATION
--------------------------------------------------

After designing the model:

1. Compare against existing repository.
2. Identify reusable structures.
3. Identify missing structures.
4. Identify conflicting structures.
5. Implement schema changes.
6. Implement migrations.
7. Implement constraints.
8. Implement indexes.
9. Implement seed data.
10. Implement repositories/entities/models.
11. Implement transaction boundaries.
12. Implement outbox/idempotency mechanisms where required.
13. Run tests.
14. Validate existing APIs.
15. Validate existing frontend contracts.

Do NOT stop after producing documentation.

The task is:

DESIGN + IMPLEMENT + VALIDATE.

--------------------------------------------------
90. NO FAKE COMPLETION
--------------------------------------------------

Never say:

"Database ready"

unless:

- schema implemented
- migrations created
- migrations successfully applied/tested
- constraints verified
- indexes verified
- existing data compatibility checked
- tests pass
- API integration checked
- tenant isolation checked
- financial invariants checked

If something cannot be implemented because repository context is missing:

state exactly what is missing.

Do not fabricate success.

--------------------------------------------------
91. REQUIRED FINAL DELIVERABLES
--------------------------------------------------

Create/update:

03_DATA_MODEL_DATABASE.md

Also produce, where appropriate:

/docs/database/
  ├── ERD.md
  ├── TABLE_CATALOG.md
  ├── RELATIONSHIP_MATRIX.md
  ├── INDEX_STRATEGY.md
  ├── TENANCY_MODEL.md
  ├── FINANCIAL_DATA_MODEL.md
  ├── EVENT_DATA_MODEL.md
  ├── AI_DATA_MODEL.md
  ├── DATA_SECURITY_CLASSIFICATION.md
  ├── DATA_RETENTION.md
  └── MIGRATION_STRATEGY.md

And implementation artifacts:

- migrations
- schema/models/entities
- repositories
- seed scripts
- tests

ONLY create files that fit the repository's existing architecture.

--------------------------------------------------
92. FINAL AUDIT
--------------------------------------------------

At the end produce:

A. IMPLEMENTED
B. EXISTING & REUSED
C. MIGRATED
D. MISSING
E. CONFLICTING
F. BLOCKED
G. RISKS
H. TEST RESULTS

Then explicitly answer:

1. Does every major engine from 02 have a persistent data model?
2. Does every major relationship have an explicit FK or justified external reference?
3. Is multi-tenancy enforced?
4. Is financial data immutable and auditable?
5. Are historical business facts versioned?
6. Are state transitions persistent and auditable?
7. Are AI actions attributable and permission-scoped?
8. Can search/vector indexes be rebuilt?
9. Can events be replayed safely?
10. Can the platform scale without redesigning the core schema?
11. Can Egypt → GCC → MENA → Africa → Global expansion happen through configuration rather than hardcoded schema changes?
12. Can Enterprise tenants safely coexist with individual users?
13. Can the database support Talent + Services + Solutions + Outcomes without separate duplicated marketplace systems?
14. Can Managed Outcomes and Retainers be operated correctly?
15. Can Proof-of-Work and Reputation be linked to verified work?
16. Can the platform learn from successful/failed matches?
17. Can the financial ledger reconcile independently of payment providers?
18. Can confidential enterprise/project data remain isolated?
19. Can future AI agents operate through controlled data access?
20. Is the resulting database production-ready rather than MVP-ready?

FINAL RULE:

Do not optimize for having fewer tables.

Optimize for:

CORRECT OWNERSHIP
+
DATA INTEGRITY
+
HISTORICAL CORRECTNESS
+
TENANT ISOLATION
+
AUDITABILITY
+
SCALABILITY
+
AI READINESS
+
FINANCIAL SAFETY
+
REAL PRODUCTION OPERATIONS.

The database is the foundation of the platform.

Do it completely.