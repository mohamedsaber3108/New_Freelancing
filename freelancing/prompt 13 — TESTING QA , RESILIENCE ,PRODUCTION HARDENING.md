PHASE 11 — COMPLETE TESTING, QA, SECURITY, RESILIENCE & PRODUCTION HARDENING

ROLE

You are now acting as a Principal Backend Engineer, Staff QA Engineer, Security Engineer, SRE, Reliability Engineer and Production Readiness Auditor.

This is NOT an MVP.
This is NOT a demo.
This is NOT a prototype.
This is NOT a proof of concept.

We are preparing a real production marketplace/platform that will have real users, real companies, real projects, real financial transactions, real provider payouts, real documents and real business-critical data.

Your objective is to make the existing backend production-safe, testable, resilient, observable and maintainable without breaking the existing frontend, APIs, database behavior or already-implemented features.

IMPORTANT:
DO NOT blindly rewrite existing code.
DO NOT replace working architecture just because you would personally design it differently.
FIRST inspect the repository and existing implementation.
Reuse what is correct.
Repair what is incorrect.
Complete what is missing.
Remove only genuinely obsolete/conflicting code.

==================================================
1. FULL REPOSITORY AUDIT
==================================================

Before implementing anything:

1. Inspect the COMPLETE backend repository.
2. Inspect:
   - apps
   - models
   - serializers
   - views
   - services
   - engines
   - repositories
   - permissions
   - authentication
   - middleware
   - signals
   - tasks
   - Celery
   - management commands
   - URLs
   - API versioning
   - schemas
   - migrations
   - database indexes
   - settings
   - environment configuration
   - Docker
   - CI/CD
   - infrastructure
   - logging
   - monitoring
   - tests
   - fixtures
   - seed data
   - integrations
   - payment providers
   - storage
   - email
   - notifications
   - AI abstraction
   - feature flags
   - admin
   - audit logs

3. Compare implementation against all previous platform architecture documents and phases.

4. Produce an internal matrix:

FEATURE / ENGINE
EXPECTED
EXISTS?
CORRECT?
COMPLETE?
TESTED?
INTEGRATED?
SECURE?
PRODUCTION READY?
ACTION REQUIRED

Do not assume that an existing implementation is correct simply because it exists.

==================================================
2. TEST ARCHITECTURE
==================================================

Build a complete testing architecture.

Required layers:

A. Unit Tests
B. Integration Tests
C. API Tests
D. Database Tests
E. Authentication Tests
F. Authorization Tests
G. Permission Tests
H. Workflow Tests
I. State-machine Tests
J. Financial Tests
K. Payment Tests
L. Payout Tests
M. Refund Tests
N. Dispute Tests
O. Notification Tests
P. Async/Celery Tests
Q. File Upload Tests
R. Search Tests
S. Matching Tests
T. Recommendation Tests
U. AI integration contract tests
V. Enterprise workflow tests
W. Security tests
X. Performance tests
Y. Concurrency tests
Z. Failure/recovery tests
AA. End-to-end tests

Use appropriate mature open-source testing tools where beneficial.

For Django:
- pytest
- pytest-django
- factory_boy
- coverage
- DRF APIClient / appropriate API testing
- freezegun where needed
- hypothesis/property-based testing where valuable

Do not introduce unnecessary dependencies.

==================================================
3. TEST ALL CORE DOMAIN ENGINES
==================================================

Create tests for every core engine, including but not limited to:

Identity Engine
Authentication Engine
Authorization Engine
Organization/Company Engine
Provider Engine
Talent Engine
Skill/Competency Engine
Verification Engine
Portfolio Engine
Proof-of-Work Engine
Service Engine
Solution Engine
Consultation Engine
Engagement Engine
Discovery Engine
Matching Engine
Solution Router
Solution Architect
Pricing Engine
Team Composer
Trust Engine
Risk Engine
Contract Engine
Project Engine
Execution Engine
Task Engine
Milestone Engine
Change Request Engine
Approval Engine
QA/Delivery Assurance Engine
Outcome Verification Engine
Reputation Engine
Communication Engine
Notification Engine
Calendar/Scheduling Engine
Document Engine
Search Engine
Recommendation Engine
Client CRM
Freelancer Business OS
Enterprise Workforce OS
Procurement Engine
Finance Engine
Ledger Engine
Payment Engine
Payout Engine
Refund Engine
Credit Engine
Invoice Engine
Subscription Engine
Retainer Engine
Dispute Engine
Reconciliation Engine
Tax Engine
Analytics Engine
Admin Control Engine
Audit Engine
AI Work Brain
AI Agent Governance
Feature Flag Engine
Localization Engine.

Every state transition must be tested.

==================================================
4. STATE MACHINE TESTING
==================================================

Identify every important state machine.

Examples:

User:
pending → active → suspended → deactivated

Provider:
draft → submitted → verification → approved → rejected → suspended

Service:
draft → review → published → paused → archived

Engagement:
draft → discovery → proposal → accepted → contracted → active → completed → cancelled/disputed

Project:
planning → active → blocked → review → completed → archived

Milestone:
pending → active → submitted → review → approved → rejected → paid

Payment:
initiated → pending → authorized → captured → held → released → refunded/failed/disputed

Payout:
pending → processing → paid → failed → reversed

Dispute:
opened → evidence → review → decision → resolved → appealed

Contract:
draft → sent → viewed → accepted → active → completed → terminated

Test:
- valid transitions
- invalid transitions
- duplicate transitions
- race conditions
- retries
- rollback
- cancellation
- timeout
- partial failure

No illegal state transition may be possible through the API.

==================================================
5. FINANCIAL TESTING
==================================================

Treat finance as critical infrastructure.

Test:

- Ledger entries
- Double-entry accounting
- Debit/credit consistency
- Transaction fee calculation
- Platform fee
- Provider earnings
- Taxes
- Discounts
- Credits
- Refunds
- Partial refunds
- Full refunds
- Failed payments
- Failed payouts
- Chargebacks
- Disputes
- Escrow/payment protection where applicable
- Milestones
- Retainers
- Subscriptions
- Invoices
- Currency conversion
- FX transparency
- Rounding
- Decimal precision
- Idempotency
- Reconciliation

ABSOLUTE RULE:

Never use floating-point arithmetic for financial amounts.

Use Decimal / integer minor units according to the established architecture.

Verify:

assets = liabilities + equity

or the equivalent ledger invariant used by the implementation.

Every money movement must be traceable.

==================================================
6. IDEMPOTENCY
==================================================

Implement and test idempotency for all operations where duplicate requests could cause damage.

Especially:

- payment creation
- checkout
- capture
- refund
- payout
- invoice creation
- contract acceptance
- milestone approval
- project completion
- account deletion
- webhook processing
- notification dispatch
- subscription changes

Repeated requests must not create duplicate financial or business events.

==================================================
7. WEBHOOK SECURITY
==================================================

Audit all third-party webhooks.

Required:

- signature verification
- timestamp validation
- replay protection
- idempotency
- event persistence
- processing status
- retry mechanism
- dead-letter behavior
- structured logging
- safe failure behavior

Never trust webhook payloads without verification.

==================================================
8. AUTHENTICATION & AUTHORIZATION TESTING
==================================================

Test:

- registration
- login
- logout
- refresh
- password reset
- email verification
- OAuth
- token expiration
- revoked tokens
- account suspension
- account deletion
- session behavior
- concurrent sessions
- rate limiting
- brute-force protection

Test authorization against every sensitive endpoint.

Verify:

- users cannot access other users' data
- freelancers cannot access company-only resources
- company members cannot exceed organization permissions
- enterprise users cannot access unrelated organizations
- admins have controlled privileges
- financial actions require appropriate permissions
- agent actions cannot bypass authorization.

==================================================
9. MULTI-TENANCY / DATA ISOLATION
==================================================

Test strict organization and tenant isolation.

A company must never access:

- another company's users
- another company's projects
- another company's financial data
- another company's documents
- another company's private talent pool
- another company's contracts
- another company's analytics

Test IDOR/BOLA vulnerabilities.

Test direct UUID/object manipulation.

==================================================
10. SECURITY TESTING
==================================================

Audit for:

- OWASP Top 10
- SQL injection
- XSS where relevant
- CSRF
- SSRF
- IDOR/BOLA
- insecure direct object references
- broken access control
- mass assignment
- insecure file upload
- path traversal
- malicious filenames
- oversized uploads
- malicious documents
- unsafe deserialization
- secret leakage
- PII leakage
- log injection
- rate-limit bypass
- brute force
- credential stuffing
- privilege escalation

Use mature open-source security tooling where appropriate.

Examples:

- Bandit
- pip-audit
- Safety where appropriate
- Semgrep
- OWASP ZAP
- Trivy
- detect-secrets
- dependency scanners

Do not add tools blindly.
Evaluate existing CI/CD first.

==================================================
11. FILE SECURITY
==================================================

Audit every upload.

Implement/test:

- MIME validation
- extension validation
- file signature validation
- maximum size
- filename sanitization
- storage isolation
- authorization
- virus/malware scanning architecture if required
- private vs public storage
- signed URLs
- expiration
- deletion
- orphan cleanup

Never expose private files through predictable public URLs.

==================================================
12. RATE LIMITING & ABUSE PROTECTION
==================================================

Implement appropriate rate limits for:

- login
- registration
- password reset
- verification
- search
- messaging
- proposals
- project creation
- file uploads
- AI calls
- financial actions
- public endpoints
- webhooks

Differentiate anonymous, authenticated, provider, company and admin usage where appropriate.

==================================================
13. CONCURRENCY & RACE CONDITIONS
==================================================

Test concurrent:

- payments
- refunds
- payouts
- milestone approval
- booking
- contract acceptance
- inventory/resource allocation where applicable
- provider availability
- project state transitions

Use:

- database transactions
- select_for_update where required
- unique constraints
- optimistic locking/versioning where appropriate
- idempotency keys

Do not rely only on application-level checks.

==================================================
14. DATABASE INTEGRITY
==================================================

Audit:

- foreign keys
- unique constraints
- check constraints
- indexes
- nullable fields
- cascade behavior
- soft deletion
- timestamps
- audit fields
- tenant isolation
- transaction boundaries

Find duplicate indexes and useless indexes.

Find missing indexes for:

- foreign keys
- filtering
- ordering
- search
- status
- tenant
- timestamps
- financial queries.

Do not over-index.

==================================================
15. ASYNC / CELERY RESILIENCE
==================================================

Test:

- retries
- exponential backoff
- max retries
- dead-letter behavior
- duplicate task execution
- task idempotency
- task timeout
- worker crash
- Redis/broker failure
- database temporary failure
- external API failure

Critical jobs must not silently disappear.

Implement appropriate monitoring and recovery behavior.

==================================================
16. EXTERNAL INTEGRATION RESILIENCE
==================================================

Every external integration must have:

- timeout
- retry policy
- circuit breaker where justified
- graceful degradation
- structured error mapping
- logging
- monitoring
- fallback where appropriate

Do not allow an external provider outage to take down the entire platform.

==================================================
17. SEARCH & MATCHING
==================================================

Test:

- empty search
- invalid filters
- pagination
- sorting
- permissions
- private data exclusion
- semantic search
- ranking
- matching
- duplicate results
- stale indexes
- deleted entities
- provider visibility
- company privacy.

==================================================
18. AI SAFETY & FAILURE TESTING
==================================================

AI is NOT allowed to become an uncontrolled authority.

Test:

- model unavailable
- timeout
- malformed response
- hallucinated IDs
- unauthorized action request
- prompt injection
- malicious user input
- sensitive information request
- tool abuse
- excessive cost
- infinite loops
- repeated agent execution
- unsafe financial action
- unsafe contract action
- unsafe account action

AI must respect:

identity
role
scope
permissions
approval thresholds
audit trail.

High-impact actions require explicit approval.

The existing architecture already requires governed agents with scoped tools, permissions, approval thresholds, audit trails, versioning and rollback. Maintain that principle. :contentReference[oaicite:1]{index=1}

==================================================
19. PERFORMANCE TESTING
==================================================

Identify critical user journeys:

- landing/API bootstrap
- login
- dashboard
- search
- talent discovery
- service discovery
- AI discovery
- checkout
- project workspace
- messaging
- notifications
- finance
- admin dashboard

Measure:

- latency
- throughput
- DB queries
- N+1 queries
- memory
- CPU
- cache hit rate
- queue latency.

Use load testing tools such as k6 or Locust where appropriate.

Do not invent capacity numbers.
Establish realistic targets from architecture and expected traffic.

==================================================
20. DISASTER RECOVERY
==================================================

Verify:

- database backup
- restore
- point-in-time recovery
- media backup
- secrets recovery
- deployment rollback
- database migration rollback strategy
- queue recovery
- worker recovery
- application recovery

Actually test restore procedures.

A backup that has never been restored is not considered verified.

==================================================
21. PRODUCTION READINESS
==================================================

Create a production readiness checklist covering:

Security
Availability
Scalability
Backups
Recovery
Monitoring
Alerting
Logging
Tracing
CI/CD
Rollback
Secrets
Database
Payments
Financial integrity
Privacy
Compliance
Performance
Testing
Documentation.

The production architecture should avoid single points of failure and should support controlled rollback and recovery. Existing architecture work specifically identifies application, database, Redis, routing and AZ single points of failure as risks. :contentReference[oaicite:2]{index=2}

==================================================
22. TEST COVERAGE
==================================================

Generate coverage reports.

Do NOT optimize only for a percentage.

Prioritize coverage of:

- financial logic
- authorization
- state machines
- permissions
- tenant isolation
- payment flows
- payouts
- refunds
- contracts
- project lifecycle
- critical business rules.

==================================================
23. CI/CD QUALITY GATES
==================================================

Production deployment must fail if critical checks fail.

Pipeline should include where appropriate:

- formatting
- lint
- type/static checks
- unit tests
- integration tests
- migration checks
- security scans
- dependency audit
- container scan
- API schema validation
- critical E2E tests.

Do not allow bypassing mandatory checks without explicit controlled emergency procedure.

==================================================
24. OUTPUT FILES
==================================================

Create/update documentation files:

/docs/testing/TEST_STRATEGY.md
/docs/testing/TEST_MATRIX.md
/docs/testing/STATE_MACHINE_TESTS.md
/docs/testing/SECURITY_TEST_PLAN.md
/docs/testing/PERFORMANCE_TEST_PLAN.md
/docs/testing/RESILIENCE_TEST_PLAN.md
/docs/testing/DISASTER_RECOVERY_TEST.md
/docs/testing/PRODUCTION_READINESS_CHECKLIST.md
/docs/testing/KNOWN_FAILURES.md

Also create a final machine-readable gap report:

/docs/audit/PHASE_11_AUDIT.json

Each finding must contain:

id
severity
domain
feature
current_state
expected_state
evidence
risk
recommended_action
implementation_status
test_status
production_blocker

==================================================
25. FINAL PHASE 11 VERDICT
==================================================

At the end produce:

A. PASS
B. PASS WITH WARNINGS
C. BLOCKED

Do not mark PASS if a critical production blocker remains.

Clearly separate:

BLOCKER
CRITICAL
HIGH
MEDIUM
LOW
OPTIONAL

Then list exactly what must be fixed before Phase 12.

DO NOT STOP AFTER WRITING THE AUDIT.

Actually implement the required fixes and tests where they belong.

Phase 11 is complete only when the implementation and tests are updated.