# 05 — EVENT BUS + ASYNC + WORKFLOW ARCHITECTURE
## USAM — Production-Grade Event-Driven / Async / Workflow System

You are continuing the implementation of the USAM platform.

This is NOT an MVP.
This is NOT a demo.
This is NOT a prototype.

The objective is to build the production architecture for the complete USAM platform.

You MUST inspect the existing repository and all previous architecture/planning files before implementing anything.

Previous required architecture documents:

01_BACKEND_DOMAIN_ARCHITECTURE.md
02_ALL_ENGINES_AND_FEATURES.md
03_DATA_MODEL_DATABASE.md
04_API_ARCHITECTURE_CONTRACTS.md

Treat those documents as architectural source of truth.

Do NOT redesign previous decisions casually.
Do NOT duplicate engines.
Do NOT create random microservices.
Do NOT replace working business logic unnecessarily.

---

# 1. PRIMARY OBJECTIVE

Design and implement the complete:

- Domain Event Architecture
- Event Bus
- Event Producers
- Event Consumers
- Transactional Outbox
- Inbox / Idempotent Consumer Pattern
- Async Job Processing
- Background Workers
- Workflow Engine
- Workflow State Management
- Scheduled Jobs
- Delayed Jobs
- Retry / Backoff
- Dead Letter Queues
- Event Replay
- Event Versioning
- Event Ordering
- Event Correlation
- Event Causality
- Saga / Compensation
- Long-Running Workflows
- Notification Workflows
- Financial Workflows
- Engagement Workflows
- AI Workflows
- Search Indexing Workflows
- Analytics Pipelines
- Audit Events
- Integration Webhooks
- External Event Synchronization
- Operational Monitoring

The system must support reliable asynchronous execution at scale.

---

# 2. IMPORTANT ARCHITECTURAL PRINCIPLE

Do NOT confuse:

Capability
≠
Domain
≠
Application Service
≠
Worker
≠
Queue
≠
Event
≠
Workflow
≠
Microservice

A single domain may produce many events.

A single event may trigger multiple consumers.

A workflow may consume many events.

A worker may execute multiple job types.

A queue is infrastructure, not a business domain.

Do not create a separate microservice for every feature.

Follow the domain architecture defined in previous documents.

---

# 3. EVENT-DRIVEN PLATFORM MODEL

Implement this conceptual pipeline:

COMMAND
→ APPLICATION SERVICE
→ DOMAIN LOGIC
→ DATABASE TRANSACTION
→ OUTBOX EVENT
→ EVENT BUS
→ CONSUMERS
→ ASYNC JOBS / WORKFLOWS
→ SIDE EFFECTS
→ NEW DOMAIN EVENTS

Example:

ProjectCompleted
→ OutcomeVerificationRequested
→ OutcomeVerified
→ PaymentReleaseRequested
→ PaymentReleased
→ ProofOfWorkCreated
→ ReputationUpdated
→ MatchingSignalsUpdated
→ RecommendationGenerated
→ ClientRetentionSignalUpdated

This must be implemented as reliable event-driven behavior.

---

# 4. DOMAIN EVENT MODEL

Create a standardized domain event structure.

Every event must contain at minimum:

- event_id
- event_type
- event_version
- aggregate_type
- aggregate_id
- actor_type
- actor_id
- tenant_id
- organization_id
- workspace_id
- correlation_id
- causation_id
- trace_id
- occurred_at
- published_at
- payload
- metadata
- schema_version

Optional:

- request_id
- idempotency_key
- source
- environment
- region

Example:

{
  "event_id": "...",
  "event_type": "engagement.completed",
  "event_version": 1,
  "aggregate_type": "engagement",
  "aggregate_id": "...",
  "actor_type": "user",
  "actor_id": "...",
  "tenant_id": "...",
  "organization_id": "...",
  "workspace_id": "...",
  "correlation_id": "...",
  "causation_id": "...",
  "trace_id": "...",
  "occurred_at": "...",
  "payload": {},
  "metadata": {}
}

Do not create inconsistent event shapes.

---

# 5. EVENT NAMING CONVENTION

Define one canonical event naming convention.

Recommended style:

<domain>.<entity>.<past_tense_action>

Examples:

identity.user.created
identity.user.verified

organization.created
organization.member.added

provider.profile.created
provider.verification.completed

service.created
service.published
service.package.updated

solution.created
solution.accepted

outcome.created
outcome.verified
outcome.failed

problem.created
problem.scoped

discovery.requested
discovery.completed

match.generated
match.accepted
match.rejected

team.composition.requested
team.composed

engagement.created
engagement.quote.accepted
engagement.funded
engagement.started
engagement.completed
engagement.cancelled
engagement.disputed

project.created
project.started
project.completed

milestone.created
milestone.submitted
milestone.accepted
milestone.rejected

deliverable.submitted
deliverable.accepted
deliverable.rejected

qa.requested
qa.completed
qa.failed

outcome.verification.requested
outcome.verified

proof.created

reputation.updated

payment.authorized
payment.captured
payment.released
payment.failed

payout.requested
payout.completed
payout.failed

invoice.created
invoice.paid
invoice.overdue

retainer.started
retainer.renewed
retainer.paused
retainer.cancelled

dispute.opened
dispute.resolved

notification.requested
notification.sent
notification.failed

search.index.requested
search.indexed

recommendation.requested
recommendation.generated

ai.run.requested
ai.run.completed
ai.run.failed

agent.task.requested
agent.task.completed
agent.task.failed

integration.webhook.received
integration.sync.requested
integration.sync.completed

analytics.event.recorded

Do not randomly invent event names.

Create an event registry.

---

# 6. EVENT REGISTRY

Create a centralized registry defining:

- event type
- version
- producer
- aggregate
- payload schema
- consumers
- retry policy
- priority
- ordering requirements
- sensitivity
- retention
- replay policy
- idempotency requirements

Example:

Event:
engagement.completed

Producer:
Engagement Domain

Consumers:

- Outcome Verification
- Finance
- Proof of Work
- Reputation
- Analytics
- Recommendation
- Retention
- Notifications

Document all dependencies.

---

# 7. TRANSACTIONAL OUTBOX

Implement the Transactional Outbox Pattern.

Critical rule:

A business transaction and its event creation must be atomic.

Example:

BEGIN TRANSACTION

update engagement

insert engagement.completed into outbox

COMMIT

Only after commit may the event publisher publish the event.

Never:

DB update succeeds
event publish fails
system loses business event

Never publish an event first and then assume DB transaction will succeed.

---

# 8. OUTBOX MODEL

Create an outbox structure containing:

- id
- event_id
- event_type
- event_version
- aggregate_type
- aggregate_id
- tenant_id
- payload
- headers
- status
- attempts
- available_at
- published_at
- last_error
- created_at
- updated_at

Statuses may include:

PENDING
PUBLISHING
PUBLISHED
FAILED
DEAD_LETTER

Implement safe transitions.

---

# 9. EVENT PUBLISHER

Create a reliable publisher responsible for:

- reading pending outbox records
- publishing events
- marking successful publication
- retrying failures
- exponential backoff
- jitter
- dead-lettering
- metrics
- structured logging
- tracing

Must avoid duplicate publication as much as practically possible.

Consumers must still be idempotent.

Do NOT assume exactly-once delivery.

Design for:

AT-LEAST-ONCE DELIVERY.

---

# 10. INBOX / CONSUMER IDEMPOTENCY

Every important consumer must be idempotent.

Implement an Inbox / Processed Event mechanism.

Store:

- event_id
- consumer_name
- processed_at
- status
- attempts
- error
- result metadata

Unique constraint:

(event_id, consumer_name)

If the same event arrives twice:

DO NOT execute the business side effect twice.

Example:

PaymentReleased event arrives twice.

The payment consumer must not release funds twice.

ProofOfWorkCreated must not create duplicate proof records.

ReputationUpdated must not double-apply reputation changes.

---

# 11. EVENT ORDERING

Define ordering requirements per aggregate.

Examples:

Engagement:

created
→ quote.accepted
→ funded
→ started
→ completed

Project:

created
→ started
→ completed

Milestone:

created
→ submitted
→ accepted/rejected

Do not rely on global event ordering.

Use:

aggregate_id
+
sequence number

where ordering is required.

Support:

aggregate_sequence

and reject or delay out-of-order events where necessary.

---

# 12. EVENT VERSIONING

Events are contracts.

Never silently change an existing event payload in a breaking way.

Support:

event_type
event_version
schema_version

Example:

engagement.completed v1
engagement.completed v2

Define compatibility rules.

Document:

- additive changes
- breaking changes
- deprecated events
- migration strategy

Consumers should be able to safely process supported versions.

---

# 13. CORRELATION + CAUSATION

Implement:

correlation_id

and:

causation_id

Example:

Client creates problem

problem.created
correlation_id = X

Discovery triggered:

discovery.requested
correlation_id = X
causation_id = problem.created.event_id

Matching:

match.generated
correlation_id = X
causation_id = discovery.requested.event_id

Engagement:

engagement.created
correlation_id = X

This enables complete lifecycle tracing.

---

# 14. WORKFLOW ENGINE

Create a production workflow architecture.

A workflow is NOT simply a queue job.

A workflow represents a business process that may:

- span multiple steps
- wait for events
- wait for users
- wait for external systems
- wait for payment
- wait for approval
- retry
- timeout
- compensate
- resume after restart

Examples:

Client Hiring Workflow

Problem
→ Discovery
→ Matching
→ Shortlist
→ Interview
→ Quote
→ Contract
→ Funding
→ Assignment
→ Execution
→ QA
→ Acceptance
→ Outcome Verification
→ Payment
→ Proof
→ Reputation
→ Retention

---

# 15. WORKFLOW STATE

Every long-running workflow must have durable state.

Store:

- workflow_id
- workflow_type
- version
- tenant_id
- aggregate_id
- current_state
- previous_state
- correlation_id
- started_at
- updated_at
- completed_at
- failed_at
- retry_count
- timeout_at
- metadata
- state_data

Never store critical workflow state only in process memory.

The system must recover after:

- worker crash
- deployment
- restart
- machine failure
- queue failure

---

# 16. WORKFLOW STATE MACHINE

Implement explicit state transitions.

Each transition must define:

- current state
- command/event
- authorization
- preconditions
- next state
- side effects
- emitted events
- compensating action
- timeout
- retry policy

Example:

FUNDED
→ STARTED

Requirements:

- payment confirmed
- contract active
- provider assigned

Effects:

- project activated
- provider capacity committed
- notifications sent
- engagement.started event emitted

---

# 17. SAGA / COMPENSATION

For distributed workflows, implement compensation.

Example:

Engagement funded
→ provider assignment
→ project activation

If project activation fails:

Do not simply mark system as broken.

Trigger compensation:

- release provider assignment
- reverse temporary reservations
- initiate refund if required
- notify client
- notify provider
- record incident
- preserve audit trail

Compensation must be explicit.

Never pretend distributed transactions are atomic.

---

# 18. RETRY STRATEGY

Implement retry policies by failure category.

Transient:

- network failure
- temporary database unavailable
- provider API timeout
- queue failure
- temporary rate limit

Retry.

Permanent:

- invalid payload
- authorization failure
- entity deleted
- invalid state transition

Do not blindly retry.

Define:

- max attempts
- backoff
- jitter
- retryable errors
- non-retryable errors
- dead-letter behavior

---

# 19. EXPONENTIAL BACKOFF

Implement controlled backoff.

Example:

1st retry
2s

2nd
5s

3rd
15s

4th
30s

5th
60s

Use jitter.

Make policies configurable.

Do not hardcode retry behavior in dozens of workers.

---

# 20. DEAD LETTER QUEUE

Every async system needs failure isolation.

Implement:

DLQ / Dead Letter mechanism.

Record:

- event/job
- original queue
- consumer
- attempts
- error
- stack/diagnostic metadata
- timestamps
- correlation_id
- tenant
- aggregate

Admin must be able to:

- inspect
- retry
- replay
- discard
- quarantine

Dangerous operations must require authorization.

---

# 21. EVENT REPLAY

Implement replay architecture.

Use cases:

- rebuilding search index
- rebuilding analytics
- repairing derived data
- onboarding a new consumer
- fixing failed projection
- recovering from bugs

Replay must NOT blindly repeat financial side effects.

Each consumer must define:

REPLAYABLE
or
NON_REPLAYABLE

Example:

Search indexing:
REPLAYABLE

Analytics:
REPLAYABLE

Recommendation:
REPLAYABLE

Reputation projection:
Potentially replayable from source-of-truth events

Payment release:
NON-REPLAYABLE as a side effect

---

# 22. EVENT STORE VS EVENT BUS

Do NOT automatically turn the entire system into Event Sourcing.

Primary source of truth remains the domain database unless explicitly defined otherwise.

Use:

Database
+
Outbox
+
Event Bus
+
Consumers
+
Projections

Event history should support audit/replay where appropriate.

Do not introduce full Event Sourcing just because events exist.

---

# 23. ASYNC JOB SYSTEM

Implement a unified background job architecture.

Job categories:

- notifications
- emails
- search indexing
- embeddings
- AI execution
- file processing
- document extraction
- analytics
- recommendation
- matching refresh
- reputation recalculation
- scheduled maintenance
- URL verification
- integration synchronization
- webhook processing
- report generation
- exports
- cleanup
- reconciliation
- fraud analysis
- capacity recalculation

Every job must support:

- job_id
- job_type
- tenant_id
- correlation_id
- priority
- payload
- attempts
- status
- scheduled_at
- started_at
- completed_at
- failed_at
- error
- retry policy

---

# 24. PRIORITY QUEUES

Support priorities.

Example:

CRITICAL
HIGH
NORMAL
LOW
BATCH

Critical:

- security
- payment reconciliation
- contract failures
- production incidents

High:

- user-triggered AI task
- matching
- notifications

Normal:

- indexing
- analytics

Low:

- historical recomputation
- maintenance

Do not allow low-priority workloads to starve critical operations.

---

# 25. SCHEDULED JOBS

Create a centralized scheduler.

Examples:

Every 5 minutes:
- outbox publisher
- queue health

Every 15 minutes:
- delayed job processing

Hourly:
- recommendation refresh
- capacity refresh

Every 6 hours:
- discovery refresh
- external job/source refresh where applicable

Daily:
- stale data detection
- reconciliation
- reputation recalculation where required
- cleanup
- analytics aggregation

Weekly:
- deep data quality checks
- marketplace health reports

Schedules must be configurable.

Do not scatter cron logic across random modules.

---

# 26. NOTIFICATION WORKFLOW

Notifications must be event-driven.

Example:

milestone.submitted

Consumers:

- client notification
- provider notification
- dashboard notification
- email
- push
- in-app

Respect:

- notification preferences
- localization
- quiet hours
- channel availability
- tenant policies
- user opt-outs

Avoid sending duplicates.

---

# 27. EMAIL ARCHITECTURE

Email sending must be asynchronous.

Never block a critical HTTP request waiting for email delivery.

Flow:

domain event
→ notification requested
→ email job
→ provider
→ delivery status
→ email.sent / email.failed

Support:

- templates
- localization
- provider fallback
- retries
- unsubscribe
- transactional vs marketing classification
- delivery tracking

---

# 28. SEARCH INDEXING PIPELINE

Search must not depend on synchronous DB writes.

Example:

service.updated

→ search.index.requested

→ indexing worker

→ OpenSearch

→ search.indexed

If indexing fails:

business transaction remains successful.

Retry indexing asynchronously.

Search index is derived data.

Database remains source of truth.

---

# 29. VECTOR / EMBEDDING PIPELINE

AI/search embeddings should also be asynchronous.

Example:

provider.profile.updated

→ embedding.requested

→ embedding worker

→ embedding generated

→ vector index updated

Support:

- embedding model version
- embedding timestamp
- source content hash
- dimensions
- model identifier
- re-embedding
- invalidation

Avoid stale embeddings.

---

# 30. AI WORKFLOW ARCHITECTURE

AI API execution must be isolated behind an AI execution layer.

Example:

agent.task.requested
→ AI orchestration
→ model routing
→ tool execution
→ validation
→ result
→ agent.task.completed

or:

agent.task.failed

AI execution must support:

- model selection
- provider selection
- fallback
- timeout
- token/usage tracking
- cost tracking
- structured output validation
- safety checks
- tool permissions
- approval gates
- retry policy
- observability
- evaluation hooks

AI API integration must NOT leak directly into every domain.

---

# 31. DALEL WORKFLOW

Dalel is not a generic chat endpoint.

Its workflow may be:

User Goal
→ Problem Understanding
→ Clarification
→ Intent Classification
→ Solution Routing
→ Search / Matching / Solution Composition
→ Structured Recommendation
→ User Confirmation
→ Action

Actions may include:

- find talent
- find service
- build solution
- create request
- compare providers
- create project
- continue existing project
- explain platform
- recommend engagement type

Each action must have:

- authorization
- audit trail
- confidence
- approval requirement where needed

---

# 32. AI AGENT ASYNC TASKS

Agents must not perform unlimited synchronous operations.

Long tasks should become durable jobs.

Example:

Dalel:
"Find me a team to build this product."

Workflow:

agent.task.requested

→ problem analysis

→ solution architecture

→ search

→ matching

→ team composition

→ ranking

→ recommendation

→ user confirmation

Each major stage should be observable.

---

# 33. HUMAN APPROVAL WORKFLOW

Implement explicit approval checkpoints.

Examples:

- spending money
- accepting quote
- signing contract
- releasing funds
- changing organization permissions
- publishing enterprise solution
- changing reputation
- taking sensitive external action

Workflow state:

WAITING_FOR_APPROVAL

Store:

- approver
- approval scope
- requested action
- expiration
- decision
- reason
- timestamp

Never let an AI agent bypass approval gates.

---

# 34. FINANCIAL WORKFLOWS

Financial workflows require special treatment.

Examples:

Quote Accepted
→ Payment Requested
→ Payment Authorized
→ Payment Confirmed
→ Funds Reserved
→ Work Started
→ Milestone Accepted
→ Payment Released
→ Provider Payout

Every financial transition must be:

- idempotent
- auditable
- ledger-backed
- reconciliation-safe

Never use events as the sole source of financial truth.

The financial ledger remains authoritative.

---

# 35. PAYMENT IDEMPOTENCY

Payment operations must have unique idempotency keys.

Examples:

payment.authorization:<engagement_id>
payment.capture:<milestone_id>
payment.release:<milestone_id>
payout:<provider_earning_id>

Duplicate event/job must not cause duplicate money movement.

---

# 36. RECONCILIATION WORKFLOWS

Implement scheduled financial reconciliation.

Compare:

Internal Ledger
vs
Payment Provider

Detect:

- missing transaction
- duplicate transaction
- amount mismatch
- currency mismatch
- payout mismatch
- refund mismatch
- webhook mismatch

Create reconciliation incidents.

Never silently mutate financial records to "make numbers match".

Preserve immutable history.

---

# 37. CONTRACT / ENGAGEMENT WORKFLOWS

Implement workflows for:

- quote expiration
- contract activation
- start deadline
- milestone deadlines
- overdue delivery
- acceptance timeout
- cancellation
- dispute
- refund
- completion
- outcome verification

Timers must be durable.

Do not depend on application memory.

---

# 38. RETAINER WORKFLOWS

Retainers require recurring workflow execution.

Support:

- period start
- recurring charge
- allocation
- usage tracking
- rollover rules
- renewal
- pause
- cancellation
- failed payment
- service continuation

A failed recurring payment must trigger a controlled recovery workflow.

---

# 39. CAPACITY WORKFLOWS

Capacity changes should emit events.

Examples:

provider.assignment.created
provider.assignment.completed
provider.availability.changed

Consumers update:

- capacity
- scheduling
- matching
- recommendations
- provider dashboard

Prevent stale capacity from causing overbooking.

---

# 40. REPUTATION WORKFLOW

Reputation should update from verified signals.

Example:

OutcomeVerified
→ ProofOfWorkCreated
→ ReputationSignalCreated
→ ReputationUpdated

Do not let arbitrary frontend events directly mutate reputation.

Use authoritative domain events.

---

# 41. MATCHING / RECOMMENDATION REFRESH

Matching and recommendations are derived systems.

Trigger from:

- profile changes
- skills changes
- evidence changes
- service updates
- completed projects
- verified outcomes
- availability changes
- client preferences
- market signals

Use asynchronous recalculation.

Do not block core transactions unnecessarily.

---

# 42. ANALYTICS PIPELINE

Business events should feed analytics asynchronously.

Example:

project.completed
→ analytics.event.recorded

Metrics include:

- GMV
- revenue
- take rate
- provider earnings
- successful outcomes
- repeat clients
- retention
- match acceptance
- time-to-hire
- time-to-value
- on-time delivery
- AI success rate
- AI cost
- recommendation acceptance
- marketplace liquidity

Analytics failures must not break marketplace transactions.

---

# 43. WEBHOOK PROCESSING

Incoming external webhooks must be treated as asynchronous events.

Flow:

HTTP webhook
→ authenticate
→ validate
→ persist raw event
→ acknowledge quickly
→ queue processing
→ idempotency check
→ business processing
→ internal event

Never perform long business processing directly inside the webhook HTTP request.

Support:

- signature verification
- replay protection
- idempotency
- ordering where possible
- retries
- dead letters
- audit

---

# 44. EXTERNAL INTEGRATIONS

Examples:

Payment providers
Email providers
Calendar providers
Identity providers
Enterprise systems
ATS systems
Storage
AI providers

Every integration should have:

- adapter
- event ingestion
- outbound commands
- retries
- circuit breaker where appropriate
- timeout
- observability
- credential isolation
- versioning

Do not leak provider-specific implementation into domain logic.

---

# 45. CIRCUIT BREAKERS

For external dependencies implement controlled failure behavior.

Example:

Payment provider unavailable.

Do not repeatedly hammer the provider.

Use:

- timeout
- retry
- exponential backoff
- circuit breaker
- fallback
- incident creation

Do not hide external dependency failures.

---

# 46. WORKFLOW TIMEOUTS

Every long-running workflow must define timeout behavior.

Examples:

Quote:
expires after configured period

Approval:
expires after configured period

Milestone acceptance:
escalates after configured period

Payment:
timeout after provider-defined threshold

Dispute:
escalation SLA

Outcome verification:
timeout + human review

Timeouts must emit events.

Example:

approval.expired
milestone.acceptance.overdue
quote.expired

---

# 47. ESCALATION ENGINE

Implement escalation workflows.

Example:

Milestone submitted
→ waiting for client

No action after threshold
→ reminder

Still no action
→ escalation

Still no action
→ policy-defined resolution

Store complete escalation history.

---

# 48. WORKFLOW RECOVERY

A worker crash must not lose work.

Implement:

- durable job state
- visibility timeout / lease
- heartbeat where needed
- retry
- recovery scanner
- stale execution detection

Example:

job status = PROCESSING

worker dies

lease expires

recovery process requeues job.

---

# 49. CONCURRENCY CONTROL

Protect against:

- duplicate workers
- race conditions
- double payment
- duplicate project creation
- duplicate notifications
- conflicting state transitions

Use appropriate:

- database transactions
- optimistic locking
- row locks
- unique constraints
- idempotency keys
- leases

Do not solve concurrency with arbitrary sleeps.

---

# 50. EVENT SECURITY

Events may contain sensitive information.

Implement:

- tenant isolation
- authorization-aware consumers
- sensitive payload classification
- encryption where needed
- secret redaction
- PII minimization
- access logging
- retention policy

Never put:

- passwords
- raw credentials
- access tokens
- payment secrets

inside events.

---

# 51. MULTI-TENANCY

Every event and async job must preserve tenant context.

At minimum where applicable:

- tenant_id
- organization_id
- workspace_id

Consumers must validate tenant scope.

Never process an event under the wrong tenant context.

---

# 52. AUDIT EVENTS

Separate:

Domain Events
from
Audit Events.

Domain event:

engagement.completed

Audit event:

USER X completed engagement Y

Audit must capture:

- actor
- action
- target
- timestamp
- tenant
- request
- IP/device metadata where policy permits
- before/after where appropriate
- reason
- authorization context

Audit records must be append-only.

---

# 53. OBSERVABILITY

Every event/job/workflow must be traceable.

Implement:

OpenTelemetry-compatible tracing.

Track:

- trace_id
- span_id
- correlation_id
- event_id
- job_id
- workflow_id

Metrics:

- event throughput
- event lag
- queue depth
- job latency
- retry count
- failure rate
- DLQ size
- workflow duration
- workflow failure rate
- consumer latency
- outbox backlog

---

# 54. OPERATIONAL DASHBOARD

Admin Control Tower must expose:

EVENTS

- throughput
- failed events
- event lag
- top event types

QUEUES

- queue depth
- oldest job
- worker health
- retry rate

WORKFLOWS

- running
- completed
- failed
- waiting
- timed out

DLQ

- count
- source
- consumer
- error
- retry/replay controls

OUTBOX

- pending
- published
- failed
- backlog age

Integrations:

- webhook failures
- provider outages
- sync status

---

# 55. EVENT HEALTH RULES

Create alerts for:

- outbox backlog exceeds threshold
- DLQ exceeds threshold
- event lag exceeds threshold
- worker unavailable
- queue starvation
- repeated consumer failures
- workflow stuck
- financial reconciliation mismatch
- payment webhook failure
- search indexing lag
- AI task failure spike

Thresholds must be configurable.

---

# 56. DATA RETENTION

Define retention per category.

Examples:

Operational jobs:
short retention

Events:
longer retention

Audit:
policy-driven retention

Financial:
jurisdiction/policy-driven retention

AI traces:
configurable retention

Sensitive payloads:
minimize and expire where possible

Do not keep everything forever by default.

---

# 57. EVENT PAYLOAD DESIGN

Events should contain enough information for consumers without becoming massive data dumps.

Prefer:

IDs
+
minimal immutable facts

rather than entire database objects.

Example:

engagement.completed

Should contain:

engagement_id
client_id
provider_id
organization_id
completed_at
outcome_id

Consumers can retrieve additional authorized data when necessary.

---

# 58. DOMAIN EVENT MATRIX

Create a complete matrix:

| Event | Producer | Consumers | Sync/Async | Retry | Replay | Financial Risk |
|---|---|---|---|---|---|---|

Cover ALL major domains.

Minimum:

Identity
Organization
Provider
Talent
Skills
Services
Solutions
Outcomes
Problems
Discovery
Matching
Teams
Capacity
Engagement
Projects
Milestones
Deliverables
QA
Trust
Verification
Proof
Reputation
Finance
Payments
Payouts
Invoices
Retainers
Disputes
Communication
Notifications
Search
Recommendations
AI
Agents
Integrations
Analytics
Enterprise
Admin

Do not leave domains undocumented.

---

# 59. WORKFLOW CATALOG

Create:

`WORKFLOW_CATALOG.md`

For every workflow document:

- workflow name
- purpose
- trigger
- states
- commands
- events
- timers
- dependencies
- compensation
- retry
- timeout
- approval
- failure behavior
- observability
- permissions

Minimum workflows:

1. User Registration
2. Email Verification
3. Organization Creation
4. Provider Onboarding
5. Provider Verification
6. Service Publishing
7. Problem Intake
8. Dalel Discovery
9. Matching
10. Solution Composition
11. Team Composition
12. Quote Creation
13. Quote Acceptance
14. Contract Activation
15. Funding
16. Project Start
17. Milestone Submission
18. QA
19. Client Acceptance
20. Outcome Verification
21. Proof of Work
22. Reputation Update
23. Payment Release
24. Provider Payout
25. Dispute
26. Refund
27. Retainer
28. Existing Project Continuation
29. Notification
30. Search Indexing
31. AI Task
32. AI Approval
33. Recommendation Refresh
34. External Integration Sync
35. Webhook Processing
36. Financial Reconciliation
37. Enterprise Workforce Assignment
38. Vendor Lifecycle
39. Procurement Approval
40. Enterprise Compliance Review

---

# 60. EVENT DEPENDENCY GRAPH

Generate a dependency graph showing:

Event
→ Consumer
→ Side Effect
→ New Event

Example:

outcome.verified
→ payment release
→ payment.released

outcome.verified
→ proof creation
→ proof.created

outcome.verified
→ reputation
→ reputation.updated

reputation.updated
→ matching
→ recommendation.generated

This graph must expose circular dependencies.

Detect cycles.

---

# 61. CIRCULAR EVENT DEPENDENCY PROTECTION

Detect dangerous loops.

Example:

profile.updated
→ recommendation.refresh
→ profile.updated
→ recommendation.refresh

Prevent event storms.

Implement:

- source tagging
- event causality
- deduplication
- throttling
- debounce where appropriate

---

# 62. EVENT STORM PROTECTION

Protect the system from cascading events.

Examples:

Bulk profile update
Bulk import
Large enterprise migration
Large search reindex
Mass recommendation refresh

Support:

- batching
- throttling
- backpressure
- priority
- rate limits

---

# 63. BACKPRESSURE

Consumers must not blindly process unlimited traffic.

Implement:

- queue limits
- concurrency limits
- consumer scaling
- batch processing
- retry delay
- load shedding for non-critical workloads

Critical workflows must remain protected.

---

# 64. BATCH PROCESSING

Support batch jobs for:

- indexing
- embeddings
- analytics
- recommendation
- migration
- imports
- exports
- reconciliation

Batch jobs must still be:

- resumable
- observable
- idempotent
- cancellable

---

# 65. CANCELLATION

Long-running jobs/workflows should support cancellation where safe.

Cancellation must define:

- who can cancel
- when cancellation is allowed
- cleanup
- compensation
- emitted events
- audit

Never abruptly kill a financial operation without controlled recovery.

---

# 66. PAUSE / RESUME

Workflows such as:

- disputes
- retainers
- enterprise approvals
- AI tasks
- external integrations

may need:

PAUSE
RESUME

Persist the reason and actor.

---

# 67. HUMAN-IN-THE-LOOP

Human intervention must be a first-class workflow state.

Examples:

NEEDS_HUMAN_REVIEW

Used for:

- fraud
- dispute
- AI uncertainty
- high-risk action
- compliance
- payment anomalies
- outcome verification ambiguity

Admin/operator must be able to resume the workflow safely.

---

# 68. AI AGENT GOVERNANCE IN WORKFLOWS

Every agent-triggered workflow must respect:

Agent Identity
Agent Role
Tool Permissions
Data Permissions
Approval Threshold
Audit Trail
Budget
Rate Limits
Model Version
Agent Version

Agent actions must be attributable.

Example:

actor_type = agent

actor_id = dalel_agent_v3

Never record an AI action as if it was performed by a human.

---

# 69. AI COST CONTROL

Async AI workflows must track:

- model
- provider
- input tokens
- output tokens
- estimated cost
- actual cost where available
- latency
- retries
- cache usage

Support:

- budget limits
- per-agent budgets
- tenant AI budgets
- per-task limits

---

# 70. IDEMPOTENCY MATRIX

Create:

`ASYNC_IDEMPOTENCY_MATRIX.md`

Document idempotency strategy for:

- event consumers
- jobs
- payments
- payouts
- notifications
- webhooks
- AI tasks
- indexing
- recommendation refresh
- imports
- exports
- scheduled jobs
- reconciliation

---

# 71. FAILURE MATRIX

Create:

`ASYNC_FAILURE_MATRIX.md`

For each async component:

| Component | Failure | Detection | Retry | Compensation | DLQ | Human Action |
|---|---|---|---|---|---|---|

Cover all critical systems.

---

# 72. IMPLEMENTATION

After architecture design:

1. Inspect repository.
2. Identify existing queue/event/workflow implementation.
3. Reuse working infrastructure.
4. Refactor only where required.
5. Implement shared abstractions.
6. Implement domain events.
7. Implement outbox.
8. Implement consumers.
9. Implement jobs.
10. Implement workflow state.
11. Implement retry.
12. Implement DLQ.
13. Implement observability.
14. Add tests.

Do NOT create duplicate queue systems.

Do NOT create duplicate event systems.

Do NOT create duplicate workflow engines.

---

# 73. TECHNOLOGY SELECTION

Before introducing infrastructure:

Inspect existing dependencies.

Prefer open-source production-grade infrastructure where appropriate.

Possible categories include:

- message broker
- job queue
- workflow engine
- scheduler
- event store
- observability
- tracing

Evaluate existing stack first.

Do not add multiple overlapping technologies.

For example:

Do NOT simultaneously introduce:

RabbitMQ
+
Kafka
+
BullMQ
+
Temporal

without a clear architectural reason.

Choose a coherent architecture.

If Temporal is used, clearly define what belongs in Temporal versus application queues.

If BullMQ is used, clearly define where it ends and where durable workflows begin.

---

# 74. API INTEGRATION

Connect API commands to events correctly.

Example:

POST /engagements

→ application service

→ database transaction

→ outbox

→ engagement.created

Do not publish events directly from controllers.

Controllers must not own business events.

---

# 75. DATABASE INTEGRATION

Respect the schema from:

03_DATA_MODEL_DATABASE.md

Add only necessary infrastructure tables such as:

- outbox_events
- inbox_events
- jobs
- job_attempts
- workflow_instances
- workflow_transitions
- dead_letter_events
- scheduler_jobs
- event_subscriptions
- event_replay_runs

Avoid unnecessary duplication.

---

# 76. TESTING

Create:

UNIT TESTS

- event creation
- state transitions
- retry rules
- idempotency

INTEGRATION TESTS

- transaction + outbox
- event publishing
- consumer processing
- database consistency

WORKFLOW TESTS

- happy path
- timeout
- retry
- worker crash
- duplicate event
- out-of-order event
- compensation
- human approval

FAILURE TESTS

- broker unavailable
- DB unavailable
- external API unavailable
- worker crash
- duplicate webhook
- duplicate payment event

---

# 77. CHAOS / RESILIENCE TESTS

Where infrastructure supports it, test:

- worker crash
- queue restart
- network interruption
- consumer timeout
- duplicate delivery
- delayed delivery
- out-of-order delivery

The platform must recover without corrupting state.

---

# 78. PRODUCTION READINESS CHECKLIST

Verify:

[ ] Transactional outbox
[ ] Idempotent consumers
[ ] Durable jobs
[ ] Durable workflows
[ ] Retry policy
[ ] Backoff
[ ] Dead letters
[ ] Replay
[ ] Event versioning
[ ] Event registry
[ ] Event correlation
[ ] Causation
[ ] Ordering
[ ] Backpressure
[ ] Priority queues
[ ] Timeouts
[ ] Compensation
[ ] Human approval
[ ] Financial idempotency
[ ] Reconciliation
[ ] Webhook idempotency
[ ] Search indexing
[ ] AI async execution
[ ] AI cost tracking
[ ] Notification async
[ ] Audit
[ ] OpenTelemetry
[ ] Queue metrics
[ ] Workflow metrics
[ ] DLQ monitoring
[ ] Failure alerts
[ ] Multi-tenant context
[ ] Security
[ ] Data retention
[ ] Testing
[ ] Recovery

---

# 79. FINAL DELIVERABLES

Create/update:

1. `05_EVENT_BUS_ASYNC_WORKFLOW_ARCHITECTURE.md`

2. `EVENT_REGISTRY.md`

3. `EVENT_DEPENDENCY_GRAPH.md`

4. `WORKFLOW_CATALOG.md`

5. `ASYNC_IDEMPOTENCY_MATRIX.md`

6. `ASYNC_FAILURE_MATRIX.md`

7. `RETRY_POLICY.md`

8. `DLQ_AND_REPLAY.md`

9. `ASYNC_OBSERVABILITY.md`

10. `WORKFLOW_STATE_MACHINES.md`

11. `EVENT_SCHEMA_CATALOG.md`

12. `ASYNC_IMPLEMENTATION_STATUS.md`

---

# 80. FINAL AUDIT

At the end, report:

A. What already existed
B. What was reused
C. What was missing
D. What was implemented
E. What was refactored
F. What remains
G. Any architectural conflicts
H. Any duplicated infrastructure
I. Any risky assumptions
J. Any migration requirements
K. Any database migrations
L. Any API changes
M. Any frontend implications
N. Any environment variables
O. Any worker processes
P. Any scheduler processes
Q. Any infrastructure requirements

---

# 81. ABSOLUTE RULES

Do NOT:

- build an MVP
- create fake workflows
- create fake queues
- create placeholder implementations
- silently skip failure handling
- assume exactly-once delivery
- put critical workflow state in memory
- put payment truth in events
- publish before DB commit
- duplicate infrastructure
- bypass authorization
- allow AI to bypass approval gates
- silently swallow async failures
- silently mutate financial records
- create random microservices
- break existing APIs
- break existing frontend contracts
- remove working functionality

The result must be a production-grade asynchronous architecture capable of supporting the full USAM platform.

---

# 82. FINAL COMPLETENESS VERDICT

At the end explicitly answer:

1. Is the event architecture complete?
2. Is the async architecture complete?
3. Is the workflow architecture complete?
4. Are all major domains represented?
5. Are financial workflows protected?
6. Are AI workflows governed?
7. Are retries and failure recovery complete?
8. Is replay supported safely?
9. Is observability complete?
10. Are there any missing architectural capabilities?

If anything is missing, identify it explicitly and implement it where appropriate.