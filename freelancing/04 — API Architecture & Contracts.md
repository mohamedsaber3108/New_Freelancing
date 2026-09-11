# 04_API_ARCHITECTURE_CONTRACTS.md

# USAM — COMPLETE PRODUCTION API ARCHITECTURE & CONTRACTS

You are now responsible for designing and implementing the COMPLETE production-grade API architecture for USAM.

This is NOT an MVP API.

This is NOT a demo API.

This is NOT a collection of CRUD endpoints.

The API must expose the complete USAM platform architecture while preserving:

- domain ownership
- database integrity
- authorization
- multi-tenancy
- state machines
- financial safety
- event-driven workflows
- AI permissions
- backward compatibility
- frontend contracts
- external integrations
- enterprise requirements
- observability
- idempotency
- scalability

The canonical architecture is already defined in:

01_BACKEND_DOMAIN_ARCHITECTURE.md
02_ALL_ENGINES_AND_FEATURES.md
03_DATA_MODEL_DATABASE.md

AND the canonical USAM Product Blueprint.

--------------------------------------------------
0. READ BEFORE IMPLEMENTING
--------------------------------------------------

Read all of:

- 01_BACKEND_DOMAIN_ARCHITECTURE.md
- 02_ALL_ENGINES_AND_FEATURES.md
- 03_DATA_MODEL_DATABASE.md
- canonical product blueprint
- existing backend code
- controllers
- routes
- DTOs
- schemas
- validators
- services
- repositories
- guards/middleware
- authentication
- authorization
- frontend API services
- API clients
- existing documentation
- tests
- environment configuration

Inspect the actual repository before changing anything.

Determine:

- current API framework
- current route structure
- API versioning
- authentication strategy
- authorization strategy
- request validation
- response format
- pagination
- filtering
- sorting
- error handling
- rate limiting
- file upload behavior
- webhook behavior
- existing frontend contracts
- existing integrations

DO NOT invent repository behavior.

DO NOT break working APIs without a migration strategy.

--------------------------------------------------
1. API ARCHITECTURE PRINCIPLE
--------------------------------------------------

The API must represent BUSINESS CAPABILITIES, not database tables.

BAD:

GET /users
GET /projects_table
POST /ledger_entries

GOOD:

POST /engagements/:id/accept
POST /engagements/:id/fund
POST /engagements/:id/change-orders
POST /milestones/:id/accept
POST /deliverables/:id/submit
POST /outcomes/:id/verify

The API must protect domain invariants.

Clients must NOT directly mutate internal database state.

--------------------------------------------------
2. API LAYERS
--------------------------------------------------

Use a clear architecture:

HTTP / API Layer
↓
Authentication
↓
Authorization / Policy
↓
Validation
↓
Application Service
↓
Domain Logic
↓
Repository / Persistence
↓
Event / Outbox
↓
Async Consumers

Do not put business logic inside controllers.

Controllers should remain thin.

--------------------------------------------------
3. API VERSIONING
--------------------------------------------------

Define the versioning strategy.

Preferred structure:

/api/v1/...

Document:

- version policy
- breaking changes
- deprecation
- sunset
- compatibility
- migration strategy

Never silently change the meaning of an existing API response.

--------------------------------------------------
4. API RESPONSE ENVELOPE
--------------------------------------------------

Preserve the repository's existing response contract if one already exists.

If the current contract is:

{
  "success": true,
  "data": {},
  "message": null,
  "errors": []
}

then preserve it consistently.

Do NOT create different response envelopes for different modules.

--------------------------------------------------
5. ERROR CONTRACT
--------------------------------------------------

Create one standardized error model.

Example:

{
  "success": false,
  "data": null,
  "message": "Human readable message",
  "errors": [
    {
      "code": "ENGAGEMENT_INVALID_STATE",
      "field": null,
      "message": "..."
    }
  ],
  "request_id": "...",
  "timestamp": "..."
}

Errors must have stable machine-readable codes.

Define categories:

VALIDATION_ERROR
AUTHENTICATION_REQUIRED
AUTHORIZATION_DENIED
RESOURCE_NOT_FOUND
CONFLICT
INVALID_STATE
RATE_LIMITED
IDEMPOTENCY_CONFLICT
PAYMENT_ERROR
INTEGRATION_ERROR
AI_PERMISSION_REQUIRED
AI_EXECUTION_ERROR
INTERNAL_ERROR

Never expose stack traces or internal secrets.

--------------------------------------------------
6. HTTP STATUS STRATEGY
--------------------------------------------------

Define consistent use of:

200
201
202
204
400
401
403
404
409
422
429
500
502
503

Examples:

401 → not authenticated
403 → authenticated but unauthorized
404 → resource unavailable/not visible
409 → concurrency/state conflict
422 → semantically invalid request
429 → rate limit

Do not use 200 for failed business operations.

--------------------------------------------------
7. AUTHENTICATION API
--------------------------------------------------

Implement:

POST /auth/register
POST /auth/login
POST /auth/logout
POST /auth/refresh
POST /auth/verify-email
POST /auth/resend-verification
POST /auth/forgot-password
POST /auth/reset-password
POST /auth/change-password

Support:

- JWT access token
- refresh token
- Google OAuth
- session management
- account security
- future MFA

Never return passwords or secrets.

--------------------------------------------------
8. IDENTITY API
--------------------------------------------------

Implement APIs for:

User profile
Identity verification
Security settings
Sessions
Authentication providers
Account status

Example:

GET /me
PATCH /me
GET /me/sessions
DELETE /me/sessions/:id
GET /me/security
GET /me/verifications

--------------------------------------------------
9. ORGANIZATION API
--------------------------------------------------

Implement:

POST /organizations
GET /organizations
GET /organizations/:id
PATCH /organizations/:id

Members:

GET /organizations/:id/members
POST /organizations/:id/invitations
POST /organizations/:id/members
PATCH /organizations/:id/members/:memberId
DELETE /organizations/:id/members/:memberId

Roles:

GET /organizations/:id/roles
POST /organizations/:id/roles
PATCH /organizations/:id/roles/:id

Never expose another organization's records.

--------------------------------------------------
10. WORKSPACE API
--------------------------------------------------

Support:

POST /workspaces
GET /workspaces
GET /workspaces/:id
PATCH /workspaces/:id

Switching:

POST /workspaces/:id/switch

All workspace-scoped requests must enforce workspace authorization.

--------------------------------------------------
11. PROVIDER API
--------------------------------------------------

Provider lifecycle:

POST /providers
GET /providers/:id
PATCH /providers/:id

Provider types:

freelancer
specialist
expert
consultant
team
agency
company

Provider members:

GET /providers/:id/members
POST /providers/:id/members
PATCH /providers/:id/members/:memberId
DELETE /providers/:id/members/:memberId

Provider operations:

GET /providers/:id/capacity
GET /providers/:id/availability
GET /providers/:id/assignments
GET /providers/:id/performance
GET /providers/:id/earnings

--------------------------------------------------
12. TALENT API
--------------------------------------------------

Talent discovery:

GET /talent
GET /talent/:id

Filters:

- skills
- industry
- technology
- experience
- verification
- availability
- price
- geography
- language
- reputation
- outcome history

Never expose private provider information through public discovery.

--------------------------------------------------
13. SKILL API
--------------------------------------------------

Implement:

GET /skills
GET /skills/:id
GET /skills/:id/related

Provider skills:

GET /providers/:id/skills
POST /providers/:id/skills
PATCH /providers/:id/skills/:skillId
DELETE /providers/:id/skills/:skillId

Evidence:

GET /providers/:id/skills/:skillId/evidence
POST /providers/:id/skills/:skillId/evidence

Assessments:

POST /skills/:id/assessments
GET /skills/assessments/:id

--------------------------------------------------
14. SERVICE API
--------------------------------------------------

Implement:

POST /services
GET /services
GET /services/:id
PATCH /services/:id
ARCHIVE /services/:id

Packages:

GET /services/:id/packages
POST /services/:id/packages
PATCH /services/:id/packages/:packageId

Add-ons:

POST /services/:id/add-ons
PATCH /services/:id/add-ons/:id

Service versioning must preserve historical versions.

--------------------------------------------------
15. SOLUTION API
--------------------------------------------------

Implement:

POST /solutions
GET /solutions
GET /solutions/:id
PATCH /solutions/:id

Components:

GET /solutions/:id/components
POST /solutions/:id/components
PATCH /solutions/:id/components/:id
DELETE /solutions/:id/components/:id

Solution recommendations must never directly create a binding commercial engagement without user authorization.

--------------------------------------------------
16. OUTCOME API
--------------------------------------------------

Implement:

POST /outcomes
GET /outcomes/:id
PATCH /outcomes/:id

Metrics:

POST /outcomes/:id/metrics
PATCH /outcomes/:id/metrics/:metricId

Verification:

POST /outcomes/:id/verify
GET /outcomes/:id/verifications

Outcome verification must enforce permission and evidence requirements.

--------------------------------------------------
17. PROBLEM / REQUEST API
--------------------------------------------------

Problem-first discovery is a core platform capability.

Implement:

POST /requests
GET /requests
GET /requests/:id
PATCH /requests/:id

Support:

- goal
- problem
- constraints
- budget
- timeline
- urgency
- desired outcome
- industry
- technology
- geography
- language
- confidentiality

--------------------------------------------------
18. DISCOVERY API
--------------------------------------------------

Implement:

POST /discovery/sessions
GET /discovery/sessions/:id
POST /discovery/sessions/:id/messages
POST /discovery/sessions/:id/clarify
POST /discovery/sessions/:id/recommend

Store:

- user input
- AI interpretation
- clarification
- recommendation
- user override

--------------------------------------------------
19. SOLUTION ROUTER API
--------------------------------------------------

Implement:

POST /solution-router/analyze
POST /solution-router/recommend
POST /solution-router/compare
POST /solution-router/refine

Possible outputs:

consultation
service
talent
team
agency
solution
managed outcome
retainer

AI recommendations must be explainable.

--------------------------------------------------
20. SEARCH API
--------------------------------------------------

Implement unified search:

GET /search

Support:

- talent
- services
- solutions
- teams
- proof of work
- outcomes

Parameters:

q
type
skills
industry
technology
price
availability
verification
sort
page/cursor
limit

Search API should delegate to the search infrastructure when appropriate.

Never force expensive relational joins for every search request.

--------------------------------------------------
21. MATCHING API
--------------------------------------------------

Implement:

POST /matching/requests
GET /matching/requests/:id
GET /matching/requests/:id/candidates
GET /matching/requests/:id/explanations
POST /matching/candidates/:id/feedback

Expose structured match reasoning:

- skills
- evidence
- experience
- industry
- technology
- availability
- budget
- timeline
- reputation
- project similarity
- outcome similarity
- risk

Never expose proprietary model internals.

--------------------------------------------------
22. PRICING API
--------------------------------------------------

Implement:

POST /pricing/estimate
POST /pricing/quote
GET /quotes/:id
POST /quotes/:id/accept
POST /quotes/:id/reject

Dynamic Quote must produce:

- scope
- assumptions
- exclusions
- deliverables
- timeline
- price
- currency
- risks
- acceptance criteria

Quote must be versioned.

--------------------------------------------------
23. TEAM COMPOSER API
--------------------------------------------------

Implement:

POST /team-composer/analyze
POST /team-composer/compose
POST /team-composer/recompose
GET /team-compositions/:id

Store composition decisions.

Never overwrite historical team assignments.

--------------------------------------------------
24. CAPACITY / SCHEDULING API
--------------------------------------------------

Availability:

GET /providers/:id/availability
POST /providers/:id/availability
PATCH /providers/:id/availability/:id

Capacity:

GET /providers/:id/capacity
POST /providers/:id/capacity

Scheduling:

POST /schedules
PATCH /schedules/:id
DELETE /schedules/:id

Booking must use transactional concurrency control.

--------------------------------------------------
25. ENGAGEMENT API
--------------------------------------------------

One unified engagement API.

POST /engagements
GET /engagements
GET /engagements/:id
PATCH /engagements/:id

Actions:

POST /engagements/:id/accept
POST /engagements/:id/reject
POST /engagements/:id/fund
POST /engagements/:id/start
POST /engagements/:id/pause
POST /engagements/:id/resume
POST /engagements/:id/complete
POST /engagements/:id/cancel
POST /engagements/:id/dispute

Never allow arbitrary:

PATCH /engagements/:id {status:"completed"}

State changes must go through domain commands.

--------------------------------------------------
26. SCOPE API
--------------------------------------------------

Implement:

GET /engagements/:id/scope
POST /engagements/:id/scope
POST /engagements/:id/scope/versions
GET /engagements/:id/scope/versions

Change orders:

POST /engagements/:id/change-orders
GET /engagements/:id/change-orders
POST /change-orders/:id/approve
POST /change-orders/:id/reject

--------------------------------------------------
27. CONTRACT API
--------------------------------------------------

Implement:

POST /contracts
GET /contracts/:id
GET /contracts/:id/versions
POST /contracts/:id/sign
GET /contracts/:id/events

Signed contracts must be immutable.

Any modification requires a new version or change process.

--------------------------------------------------
28. PROJECT API
--------------------------------------------------

Implement:

POST /projects
GET /projects
GET /projects/:id
PATCH /projects/:id

Members:

POST /projects/:id/members
PATCH /projects/:id/members/:memberId
DELETE /projects/:id/members/:memberId

--------------------------------------------------
29. MILESTONE API
--------------------------------------------------

Implement:

POST /projects/:id/milestones
GET /projects/:id/milestones
PATCH /milestones/:id
POST /milestones/:id/submit
POST /milestones/:id/accept
POST /milestones/:id/reject

Acceptance must be explicit.

--------------------------------------------------
30. TASK API
--------------------------------------------------

Implement:

POST /projects/:id/tasks
GET /projects/:id/tasks
PATCH /tasks/:id
POST /tasks/:id/complete

Dependencies:

POST /tasks/:id/dependencies
DELETE /tasks/:id/dependencies/:dependencyId

--------------------------------------------------
31. DELIVERABLE API
--------------------------------------------------

Implement:

POST /milestones/:id/deliverables
GET /milestones/:id/deliverables
GET /deliverables/:id
POST /deliverables/:id/submit
GET /deliverables/:id/versions
POST /deliverables/:id/review
POST /deliverables/:id/accept
POST /deliverables/:id/request-revision

Never delete historical deliverable versions.

--------------------------------------------------
32. QA API
--------------------------------------------------

Implement:

POST /projects/:id/qa
GET /projects/:id/qa
POST /qa/:id/run
POST /qa/:id/review
POST /qa/:id/resolve

Support:

AI QA
human QA
peer QA
client QA

--------------------------------------------------
33. INCIDENT / RISK API
--------------------------------------------------

Incidents:

POST /projects/:id/incidents
GET /projects/:id/incidents
POST /incidents/:id/escalate
POST /incidents/:id/resolve

Risks:

POST /projects/:id/risks
GET /projects/:id/risks
PATCH /risks/:id

Responsibility:

GET /incidents/:id/responsibility
POST /incidents/:id/evidence

--------------------------------------------------
34. PROOF OF WORK API
--------------------------------------------------

Implement:

POST /proof-of-work
GET /proof-of-work
GET /proof-of-work/:id
PATCH /proof-of-work/:id
POST /proof-of-work/:id/publish
POST /proof-of-work/:id/unpublish

Visibility:

public
private
anonymized
client-only
enterprise-confidential

Confidential information must never be exposed accidentally.

--------------------------------------------------
35. REPUTATION API
--------------------------------------------------

Implement:

GET /providers/:id/reputation
GET /providers/:id/reputation/dimensions
GET /providers/:id/performance

Reviews:

POST /engagements/:id/review
GET /engagements/:id/reviews

Only legitimate transaction-linked reviews should influence verified reputation.

--------------------------------------------------
36. VERIFICATION API
--------------------------------------------------

Implement:

POST /verification/cases
GET /verification/cases/:id
POST /verification/cases/:id/submit
POST /verification/cases/:id/review
POST /verification/cases/:id/approve
POST /verification/cases/:id/reject

Do not expose verification evidence publicly.

--------------------------------------------------
37. DISPUTE API
--------------------------------------------------

Implement:

POST /disputes
GET /disputes/:id
POST /disputes/:id/evidence
POST /disputes/:id/respond
POST /disputes/:id/escalate
POST /disputes/:id/resolve

Dispute resolution must integrate with:

scope
acceptance
contract
payment
refund
compensation
ledger

--------------------------------------------------
38. FINANCE API
--------------------------------------------------

Implement read APIs:

GET /finance/balance
GET /finance/transactions
GET /finance/invoices
GET /finance/payouts

Financial mutations must be command-based.

Examples:

POST /payments/create
POST /payments/:id/confirm
POST /refunds
POST /payouts/:id/release

Do not expose direct ledger mutation endpoints to normal users.

--------------------------------------------------
39. LEDGER API
--------------------------------------------------

Ledger is primarily internal/admin/service-facing.

Example:

GET /internal/ledger/transactions/:id
GET /internal/ledger/reconciliation
GET /internal/ledger/accounts/:id

Never expose:

POST /ledger/entries

to normal clients.

Ledger writes happen through domain services.

--------------------------------------------------
40. RETAINER API
--------------------------------------------------

Implement:

POST /retainers
GET /retainers
GET /retainers/:id
POST /retainers/:id/activate
POST /retainers/:id/pause
POST /retainers/:id/resume
POST /retainers/:id/renew
POST /retainers/:id/terminate

Usage:

GET /retainers/:id/usage
POST /retainers/:id/usage

Overages must follow policy.

--------------------------------------------------
41. EXISTING PROJECT CONTINUATION API
--------------------------------------------------

Implement:

POST /continuations
GET /continuations/:id
POST /continuations/:id/import
POST /continuations/:id/analyze
POST /continuations/:id/approve

Imported data must respect source permissions.

--------------------------------------------------
42. COMMUNICATION API
--------------------------------------------------

Conversations:

POST /conversations
GET /conversations
GET /conversations/:id

Messages:

GET /conversations/:id/messages
POST /conversations/:id/messages
PATCH /messages/:id
DELETE /messages/:id

Message editing/deletion must respect audit rules.

--------------------------------------------------
43. NOTIFICATION API
--------------------------------------------------

Implement:

GET /notifications
POST /notifications/:id/read
POST /notifications/read-all

Preferences:

GET /notification-preferences
PATCH /notification-preferences

--------------------------------------------------
44. FILE / DOCUMENT API
--------------------------------------------------

Use signed upload/download flows.

Example:

POST /files/upload-url
POST /files/complete
GET /files/:id
POST /files/:id/download-url

Do NOT proxy huge files unnecessarily through the API server.

Support:

virus/malware scanning
classification
permissions
expiration
audit

--------------------------------------------------
45. DATA ROOM API
--------------------------------------------------

Implement:

POST /data-rooms
GET /data-rooms/:id
POST /data-rooms/:id/members
POST /data-rooms/:id/files
GET /data-rooms/:id/files
POST /data-rooms/:id/access

Every sensitive access must be auditable.

--------------------------------------------------
46. CRM API
--------------------------------------------------

Provider CRM:

GET /crm/leads
POST /crm/leads
PATCH /crm/leads/:id

Contacts
Opportunities
Follow-ups
Interactions

Do not duplicate users as CRM contacts.

--------------------------------------------------
47. TALENT POOL API
--------------------------------------------------

Implement:

POST /talent-pools
GET /talent-pools
GET /talent-pools/:id
POST /talent-pools/:id/members
DELETE /talent-pools/:id/members/:memberId

Enterprise private talent cloud must use tenant isolation.

--------------------------------------------------
48. VENDOR API
--------------------------------------------------

Implement:

POST /vendors
GET /vendors
GET /vendors/:id
PATCH /vendors/:id

Vendor verification
risk
performance
contracts
rate cards

--------------------------------------------------
49. PROCUREMENT API
--------------------------------------------------

Implement:

POST /procurement/requests
GET /procurement/requests
GET /procurement/requests/:id
POST /procurement/requests/:id/submit
POST /procurement/requests/:id/approve
POST /procurement/requests/:id/reject

Purchase orders:

POST /purchase-orders
GET /purchase-orders/:id
POST /purchase-orders/:id/approve

--------------------------------------------------
50. APPROVAL API
--------------------------------------------------

Generic approval engine:

POST /approvals
GET /approvals/:id
POST /approvals/:id/approve
POST /approvals/:id/reject
POST /approvals/:id/delegate

Approval permissions must be evaluated server-side.

--------------------------------------------------
51. ENTERPRISE API
--------------------------------------------------

Support:

GET /enterprise/workforce
GET /enterprise/talent-cloud
GET /enterprise/assignments
GET /enterprise/vendors
GET /enterprise/compliance
GET /enterprise/spend
GET /enterprise/integrations

Enterprise endpoints must enforce organization/workspace/department permissions.

--------------------------------------------------
52. AI API
--------------------------------------------------

AI is NOT a separate marketplace.

AI is platform infrastructure.

Create controlled APIs:

POST /ai/discovery
POST /ai/match
POST /ai/price
POST /ai/solution
POST /ai/project-summary
POST /ai/risk-analysis
POST /ai/qa
POST /ai/recommendations

Do not expose unrestricted "run arbitrary agent" endpoints.

--------------------------------------------------
53. DALEL API
--------------------------------------------------

Dalel is the user-facing AI guide.

Implement:

POST /dalel/sessions
GET /dalel/sessions/:id
POST /dalel/sessions/:id/messages
POST /dalel/sessions/:id/actions

Dalel must be context-aware.

It should understand:

- current user
- current workspace
- role
- permissions
- current page/context
- active project
- saved items
- previous discovery
- current request

BUT it must only access authorized data.

--------------------------------------------------
54. AI AGENT API
--------------------------------------------------

Agent execution must be permission-scoped.

Internal model:

Agent
→ Agent Version
→ Permission
→ Tool
→ Run
→ Step
→ Action
→ Approval
→ Result

Example:

POST /internal/agents/:id/runs

Never allow a client-side user to directly execute privileged agent tools.

--------------------------------------------------
55. AI APPROVALS
--------------------------------------------------

High-impact actions require approval.

Examples:

- financial transaction
- contract acceptance
- public reputation change
- sensitive data access
- organization permission changes
- external message sending
- destructive action

API must return a structured approval requirement.

Example:

{
  "status": "approval_required",
  "approval_id": "...",
  "action": "...",
  "expires_at": "..."
}

--------------------------------------------------
56. INTEGRATIONS API
--------------------------------------------------

Implement:

GET /integrations
POST /integrations/:provider/connect
POST /integrations/:provider/callback
DELETE /integrations/:provider

Support future:

- payment
- email
- calendar
- storage
- CRM
- enterprise SSO
- ATS
- communication

Never expose raw credentials.

--------------------------------------------------
57. WEBHOOK API
--------------------------------------------------

Implement secure webhook endpoints.

Requirements:

- signature verification
- timestamp validation
- replay protection
- idempotency
- event versioning
- retry handling
- dead-letter handling

Never trust webhook payloads without verification.

--------------------------------------------------
58. API KEYS
--------------------------------------------------

Support platform/API consumers.

Model:

API Key
API Client
Scopes
Rate Limit
Expiration
Revocation

Never store raw API keys.

Store hashes/references.

--------------------------------------------------
59. PAGINATION
--------------------------------------------------

Support consistent pagination.

For ordinary resources preserve existing repository contract where applicable:

{
  "count": 0,
  "next": null,
  "previous": null,
  "results": []
}

For high-volume/event streams support cursor pagination.

Document which resources use which strategy.

--------------------------------------------------
60. FILTERING
--------------------------------------------------

Use standardized query parameters.

Examples:

?status=active
?provider_type=freelancer
?skill=python
?industry=fintech
?sort=-created_at
?limit=20

Validate every filter.

Never allow arbitrary SQL/order injection through query parameters.

--------------------------------------------------
61. IDEMPOTENCY
--------------------------------------------------

Require idempotency for:

- payments
- payouts
- refunds
- engagement commands
- change order approvals
- contract signing
- external side effects
- webhook processing

Support:

Idempotency-Key

Store result references.

--------------------------------------------------
62. CONCURRENCY
--------------------------------------------------

API must protect against:

double booking
double payment
duplicate approval
duplicate milestone acceptance
duplicate webhook
simultaneous state transition

Use:

- optimistic locking
- version fields
- database constraints
- transactions
- idempotency

where appropriate.

--------------------------------------------------
63. AUTHORIZATION
--------------------------------------------------

Every protected endpoint must answer:

WHO
CAN
DO WHAT
TO WHICH RESOURCE
UNDER WHICH TENANT
UNDER WHICH STATE
WITH WHICH CONDITIONS

Support:

RBAC
ABAC
resource-level permissions
workspace permissions
organization permissions
delegated permissions
agent permissions

Do not rely on frontend authorization.

--------------------------------------------------
64. TENANT ISOLATION
--------------------------------------------------

Every tenant-scoped request must derive tenant/workspace context from authenticated server-side identity.

NEVER trust:

tenant_id
organization_id
workspace_id

sent by the frontend as authorization proof.

If provided by the client, validate it against authenticated memberships.

--------------------------------------------------
65. API SECURITY
--------------------------------------------------

Implement:

- rate limiting
- request size limits
- validation
- sanitization
- CORS
- CSRF strategy where applicable
- secure headers
- authentication protection
- authorization
- audit logging
- secret protection
- SSRF protection where URLs are accepted
- upload security
- webhook security

--------------------------------------------------
66. API OBSERVABILITY
--------------------------------------------------

Every request should have:

request_id
correlation_id
trace_id

Log:

- route
- method
- status
- latency
- actor
- tenant
- workspace
- service
- error code

Never log:

passwords
tokens
API secrets
full payment credentials
sensitive private content unnecessarily

--------------------------------------------------
67. API → EVENT CONTRACT
--------------------------------------------------

For every state-changing command define:

COMMAND
→ DATABASE MUTATION
→ DOMAIN EVENT
→ EVENT PAYLOAD
→ CONSUMERS

Example:

POST /engagements/:id/complete

→ EngagementService.complete()
→ Engagement state update
→ EngagementCompleted event
→ Workflow
→ Outcome Verification
→ Payment
→ Proof of Work
→ Reputation
→ Recommendation Learning

--------------------------------------------------
68. OUTBOX
--------------------------------------------------

Use transactional outbox where appropriate.

Pattern:

DB TRANSACTION
{
  domain mutation
  +
  outbox event
}

COMMIT

then:

OUTBOX
→ EVENT BUS
→ CONSUMERS

Never publish an event that claims a transaction succeeded before the transaction is durable.

--------------------------------------------------
69. API CONTRACT DOCUMENTATION
--------------------------------------------------

Generate OpenAPI specification.

Must include:

- endpoints
- parameters
- request schemas
- response schemas
- errors
- authentication
- authorization notes
- pagination
- examples
- idempotency requirements
- webhook schemas

OpenAPI must reflect actual implementation.

Do not create fake documentation.

--------------------------------------------------
70. DTO / SCHEMA RULES
--------------------------------------------------

Never expose database entities directly.

Create explicit:

Request DTO
Response DTO
Command DTO
Query DTO
Event DTO

Validate all external input.

Do not let internal columns leak accidentally.

--------------------------------------------------
71. API DEPRECATION
--------------------------------------------------

Define:

deprecated
sunset date
replacement endpoint
migration documentation

Never silently remove a public API.

--------------------------------------------------
72. API TESTING
--------------------------------------------------

Create:

unit tests
integration tests
contract tests
authorization tests
tenant isolation tests
state transition tests
idempotency tests
concurrency tests
financial API tests
webhook tests
AI permission tests

Critical tests:

Tenant A cannot access Tenant B.

Client cannot modify provider earnings.

Provider cannot modify ledger.

Unauthorized agent cannot execute privileged tool.

Completed engagement cannot be arbitrarily reopened.

Duplicate payment request cannot create duplicate ledger entries.

--------------------------------------------------
73. PERFORMANCE
--------------------------------------------------

Define expected performance targets.

Identify:

- high-frequency endpoints
- expensive endpoints
- async endpoints
- search endpoints
- AI endpoints
- financial endpoints

Do not perform expensive AI/search/analytics work synchronously when unnecessary.

Use:

202 Accepted

for genuinely asynchronous long-running operations where appropriate.

--------------------------------------------------
74. RATE LIMITING
--------------------------------------------------

Define rate limits by:

- anonymous user
- authenticated user
- provider
- organization
- enterprise tenant
- API key
- AI endpoint
- search endpoint
- authentication endpoint
- webhook endpoint

AI endpoints should have separate cost-aware controls.

--------------------------------------------------
75. ASYNC OPERATIONS
--------------------------------------------------

Create operation tracking for long-running jobs.

Example:

POST /ai/analysis

Response:

{
  "operation_id": "...",
  "status": "queued"
}

Then:

GET /operations/:id

Support:

queued
running
completed
failed
cancelled

--------------------------------------------------
76. BULK APIs
--------------------------------------------------

Enterprise workflows may require bulk operations.

Implement only where justified:

POST /bulk/...

Every bulk operation must:

- validate authorization
- validate each item
- support partial failure reporting
- support idempotency
- create audit events

--------------------------------------------------
77. API GOVERNANCE
--------------------------------------------------

Create API governance rules:

- naming
- versioning
- authentication
- authorization
- validation
- error codes
- pagination
- filtering
- sorting
- idempotency
- rate limiting
- observability
- documentation

Every new endpoint must follow these rules.

--------------------------------------------------
78. NO CRUD SPRAWL
--------------------------------------------------

Do NOT generate hundreds of meaningless CRUD endpoints simply because there are many tables.

The API should expose:

RESOURCES
+
DOMAIN QUERIES
+
DOMAIN COMMANDS
+
WORKFLOWS

not raw persistence.

--------------------------------------------------
79. FRONTEND COMPATIBILITY
--------------------------------------------------

Audit all existing frontend API usage.

For every existing API:

- preserve working contract where possible
- identify incompatible behavior
- update frontend service layer only when required
- avoid direct database assumptions
- preserve loading/error/empty/success states

Do not break existing UI business logic.

--------------------------------------------------
80. ADMIN / CONTROL TOWER APIs
--------------------------------------------------

Create protected internal/admin APIs for:

- users
- organizations
- providers
- engagements
- disputes
- verification
- fraud/risk
- payments
- refunds
- ledger
- marketplace health
- ranking
- moderation
- support
- AI agents
- AI runs
- system health
- configuration
- feature flags

Admin APIs must have stronger authorization and complete audit logging.

--------------------------------------------------
81. INTERNAL VS PUBLIC API
--------------------------------------------------

Clearly separate:

PUBLIC API
AUTHENTICATED USER API
ORGANIZATION API
ENTERPRISE API
ADMIN API
INTERNAL SERVICE API
WEBHOOK API

Do not accidentally expose internal endpoints publicly.

--------------------------------------------------
82. API CONTRACT MATRIX
--------------------------------------------------

Create:

API DOMAIN
→ ENDPOINT
→ METHOD
→ AUTH
→ ROLE
→ TENANT SCOPE
→ REQUEST
→ RESPONSE
→ ERROR CODES
→ STATE REQUIREMENTS
→ IDEMPOTENCY
→ EVENTS

Every major domain must appear.

--------------------------------------------------
83. DOMAIN COMMAND MATRIX
--------------------------------------------------

Create a command matrix:

COMMAND
ACTOR
PRECONDITIONS
MUTATION
EVENT
SIDE EFFECTS
AUDIT

Examples:

Accept Engagement
Fund Engagement
Start Engagement
Submit Deliverable
Accept Milestone
Approve Change Order
Verify Outcome
Release Payment
Create Proof
Update Reputation

--------------------------------------------------
84. EVENT CONTRACT MATRIX
--------------------------------------------------

Create:

EVENT
VERSION
AGGREGATE
PAYLOAD
PRODUCER
CONSUMERS
IDEMPOTENCY
RETRY
DLQ
PII CLASSIFICATION

--------------------------------------------------
85. API DEPENDENCY MAP
--------------------------------------------------

Create:

Frontend
↓
API Gateway / Backend
↓
Domains
↓
Database
↓
Event Bus
↓
Async Workers
↓
Search
↓
AI
↓
External Integrations

Clearly identify synchronous vs asynchronous flows.

--------------------------------------------------
86. IMPLEMENTATION
--------------------------------------------------

After architecture design:

1. Inspect repository.
2. Map existing endpoints.
3. Identify conflicts.
4. Define canonical contracts.
5. Implement missing endpoints.
6. Refactor unsafe endpoints.
7. Add DTOs.
8. Add validation.
9. Add authorization.
10. Add tenant enforcement.
11. Add idempotency.
12. Add concurrency controls.
13. Add event/outbox integration.
14. Add OpenAPI.
15. Add tests.
16. Run existing tests.
17. Run new tests.
18. Validate frontend integration.

Do not stop at documentation.

--------------------------------------------------
87. REQUIRED FILES
--------------------------------------------------

Create/update:

04_API_ARCHITECTURE_CONTRACTS.md

Also where appropriate:

/docs/api/
  ├── API_OVERVIEW.md
  ├── API_CONTRACT_MATRIX.md
  ├── DOMAIN_COMMANDS.md
  ├── EVENT_CONTRACTS.md
  ├── AUTHORIZATION_MATRIX.md
  ├── ERROR_CATALOG.md
  ├── VERSIONING.md
  └── OPENAPI.md

Implementation:

- controllers/routes
- DTOs
- schemas
- validators
- guards
- middleware
- application services
- integration tests
- contract tests

--------------------------------------------------
88. FINAL AUDIT
--------------------------------------------------

At the end report:

A. EXISTING APIs
B. REUSED APIs
C. NEW APIs
D. REFACTORED APIs
E. DEPRECATED APIs
F. MISSING APIs
G. CONFLICTS
H. SECURITY RISKS
I. PERFORMANCE RISKS
J. TEST RESULTS

Then answer:

1. Does every major domain have an API contract?
2. Are APIs domain-oriented rather than table-oriented?
3. Is authentication centralized?
4. Is authorization enforced server-side?
5. Is tenant isolation enforced?
6. Are state changes command-based?
7. Are financial operations protected?
8. Is idempotency implemented?
9. Is concurrency handled?
10. Are domain events connected to mutations?
11. Is the outbox pattern used where required?
12. Are AI agents permission-scoped?
13. Are internal APIs separated from public APIs?
14. Is OpenAPI accurate?
15. Are frontend contracts preserved?
16. Are long-running AI/search operations asynchronous where necessary?
17. Are webhooks secure and idempotent?
18. Can new countries/payment providers/integrations be added without redesigning the API?
19. Can Enterprise tenants safely use the same platform?
20. Is this production-ready rather than MVP-ready?

FINAL RULE:

DO NOT optimize for fewer endpoints.

Optimize for:

CLEAR DOMAIN OWNERSHIP
+
SAFE COMMANDS
+
CONSISTENT CONTRACTS
+
STRICT AUTHORIZATION
+
TENANT ISOLATION
+
FINANCIAL SAFETY
+
EVENT CONSISTENCY
+
IDEMPOTENCY
+
OBSERVABILITY
+
BACKWARD COMPATIBILITY
+
AI GOVERNANCE
+
REAL PRODUCTION OPERATIONS.

Do the complete implementation and validation.