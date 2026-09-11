You are now implementing PHASE 10 — OBSERVABILITY / SRE / DEVOPS / PRODUCTION INFRASTRUCTURE for the USAM platform.

IMPORTANT PRODUCT CONTEXT

USAM is NOT an MVP, prototype, demo, proof of concept, or educational project.

It is a production-grade marketplace/platform intended for real users, real freelancers, real clients/companies, real projects, real financial transactions, and eventual public market launch.

The backend must therefore be designed and implemented as a serious production system.

DO NOT simplify production infrastructure merely because some features are not currently heavily used.

DO NOT create fake monitoring, placeholder observability, mock production infrastructure, or documentation-only implementations.

Your responsibility in this phase is to make the complete backend operationally observable, diagnosable, deployable, recoverable, secure, and maintainable.

==================================================
1. FIRST: FULL REPOSITORY + EXISTING IMPLEMENTATION AUDIT
==================================================

Before changing anything:

1. Read the complete backend repository.
2. Read all existing architecture/documentation/plan files.
3. Read the frontend integration contracts where relevant.
4. Inspect:
   - apps
   - services
   - models
   - serializers
   - views
   - APIs
   - permissions
   - authentication
   - background jobs
   - Celery
   - Redis
   - database configuration
   - storage
   - payment infrastructure
   - email infrastructure
   - notifications
   - search
   - AI integration placeholders
   - Docker configuration
   - deployment configuration
   - environment configuration
   - logging
   - tests
   - migrations
   - admin
   - scheduled jobs
   - external integrations
   - webhooks
   - file processing
   - security mechanisms

Do not assume anything is correct because it already exists.

Classify every relevant component:

- Correct and production-ready
- Correct but incomplete
- Functional but fragile
- Incorrect
- Duplicated
- Deprecated
- Unused
- Conflicting
- Missing
- Requires redesign
- Requires observability
- Requires security hardening

Preserve working functionality unless there is a concrete reason to modify it.

Do not create duplicate systems.

If two implementations perform the same responsibility, consolidate them into one clean canonical implementation.

==================================================
2. PRODUCTION ENVIRONMENT ARCHITECTURE
==================================================

Establish a clean environment strategy:

- local
- development
- staging
- production

The architecture must clearly separate:

- application configuration
- secrets
- database configuration
- cache
- queues
- object storage
- email
- external APIs
- payment providers
- monitoring
- logging

Never hardcode secrets.

Never commit production credentials.

Use environment variables / secret management.

Create a documented configuration contract covering:

- required variables
- optional variables
- defaults
- production requirements
- security sensitivity
- validation rules

The application must fail safely when required production configuration is missing.

==================================================
3. STRUCTURED LOGGING
==================================================

Implement centralized structured logging.

Logs must be machine-readable.

Prefer JSON structured logs in production.

Every relevant request/event should support:

- timestamp
- log level
- service
- environment
- request ID
- correlation ID
- user UUID where appropriate
- actor type
- endpoint
- HTTP method
- status code
- latency
- error type
- error code
- relevant resource ID
- trace ID where available

NEVER log:

- passwords
- JWTs
- refresh tokens
- API keys
- payment credentials
- card numbers
- CVVs
- secrets
- sensitive personal information unnecessarily

Implement appropriate log redaction.

==================================================
4. REQUEST CORRELATION
==================================================

Every incoming request must receive or propagate a correlation/request ID.

The ID must propagate through:

HTTP request
→ service layer
→ background task where possible
→ external service call
→ webhook processing
→ relevant logs

This must allow an administrator/developer to trace one user action across the system.

==================================================
5. ERROR TRACKING
==================================================

Implement production-grade error tracking.

Use an established open-source/self-hostable solution where appropriate.

Evaluate options such as:

- Sentry
- GlitchTip
- OpenTelemetry-compatible systems

Do not blindly add multiple overlapping systems.

Choose the appropriate architecture after evaluating the existing stack.

Capture:

- unhandled exceptions
- API errors
- background task failures
- scheduled task failures
- webhook failures
- integration failures
- database errors
- external service failures

Group duplicate errors intelligently.

Include:

- stack trace
- environment
- release/version
- request ID
- trace ID
- endpoint
- user context where safe

==================================================
6. DISTRIBUTED TRACING
==================================================

Implement OpenTelemetry where practical.

Instrument important paths:

API request
→ authentication
→ database
→ cache
→ Celery task
→ external API
→ payment provider
→ webhook
→ notification/email
→ storage

Use trace IDs to connect related operations.

Do not introduce tracing overhead that materially harms production performance.

Use sampling appropriately.

==================================================
7. METRICS
==================================================

Implement production metrics.

At minimum track:

APPLICATION

- request count
- request rate
- latency
- p50
- p95
- p99
- error rate
- HTTP status distribution

DATABASE

- connection count
- query latency
- slow queries
- transaction failures
- connection errors

CACHE

- hit rate
- miss rate
- memory usage
- connection errors
- eviction where available

CELERY

- queued tasks
- successful tasks
- failed tasks
- retry count
- execution latency
- task backlog
- worker health

PAYMENTS

- payment attempts
- successful payments
- failed payments
- refunds
- payout failures
- webhook failures

MARKETPLACE

- registrations
- active users
- job/service/solution creation
- project creation
- applications
- hires
- completed projects

SYSTEM

- CPU
- memory
- disk
- network
- container health
- worker health

==================================================
8. PROMETHEUS + GRAFANA
==================================================

Where compatible with the architecture, implement:

Prometheus
+
Grafana

Create dashboards for:

1. Platform Overview
2. API Health
3. Database
4. Redis/Cache
5. Celery
6. Payments
7. Background Jobs
8. Infrastructure
9. Errors
10. Business/Marketplace Health

Dashboards must be useful to an actual operator.

Do not create decorative dashboards with meaningless charts.

==================================================
9. HEALTH CHECKS
==================================================

Create production health endpoints.

Separate:

Liveness

from

Readiness

from

Dependency health.

Examples:

/health/live
/health/ready
/health/dependencies

Check appropriate dependencies:

- database
- Redis
- Celery
- object storage where appropriate
- required external dependencies

Do not make liveness depend on every external service.

A temporary external dependency failure should not necessarily cause the application container to restart endlessly.

==================================================
10. ALERTING
==================================================

Create actionable alerts.

Examples:

- high API error rate
- extreme latency
- database unavailable
- database connection exhaustion
- Redis unavailable
- Celery queue backlog
- repeated task failures
- payment failure spike
- webhook failure spike
- storage failure
- disk exhaustion
- memory exhaustion
- container crash loop
- certificate expiration where applicable
- suspicious authentication failures

Alerts must have:

- severity
- condition
- threshold
- description
- expected action
- escalation path

Avoid alert fatigue.

==================================================
11. SLA / SLO / SLI
==================================================

Define operational targets.

Examples:

SLIs:

- API availability
- API latency
- successful transaction rate
- background job success rate
- payment success processing
- webhook processing success

SLOs should be realistic for the actual deployment.

Do not invent impossible guarantees.

Document:

- SLI
- SLO
- measurement
- alert threshold
- error budget

==================================================
12. DATABASE PRODUCTION SAFETY
==================================================

Audit database production behavior.

Ensure:

- migrations are deterministic
- migrations are version controlled
- migration failures are visible
- indexes exist for important queries
- constraints protect financial/business invariants
- transactions are used correctly
- atomic operations protect critical workflows
- connection pooling is configured appropriately
- slow queries can be detected
- database backups exist
- restore procedures exist

Do not casually modify production schemas.

Financial and identity data require especially careful migration strategies.

==================================================
13. BACKUPS
==================================================

Design and document:

- database backups
- object/file backups where required
- backup frequency
- retention
- encryption
- storage location
- backup verification
- restore testing

A backup that has never been restored successfully must not be considered reliable.

Create a documented restore procedure.

==================================================
14. DISASTER RECOVERY
==================================================

Define:

RPO
Recovery Point Objective

RTO
Recovery Time Objective

For:

- database
- uploaded files
- financial records
- marketplace data
- authentication data
- configuration

Create disaster recovery procedures.

Cover:

- database corruption
- accidental deletion
- application failure
- infrastructure failure
- Redis failure
- worker failure
- external provider outage
- payment provider outage
- compromised credentials

==================================================
15. CELERY PRODUCTION ARCHITECTURE
==================================================

Audit all background jobs.

Categorize tasks:

- critical
- important
- normal
- low priority

Ensure appropriate queues.

For example:

critical
payments
webhooks

normal
notifications
matching

low
analytics
maintenance

Do not copy these categories blindly; derive them from actual workloads.

Implement:

- retries
- exponential backoff
- maximum retry limits
- dead-letter/error handling where appropriate
- idempotency
- task timeouts
- task monitoring
- task cancellation where safe

A task must not accidentally execute a financial operation twice.

==================================================
16. SCHEDULED JOBS
==================================================

Audit every scheduled job.

Document:

- purpose
- schedule
- queue
- retry strategy
- expected runtime
- failure behavior
- idempotency

Ensure scheduled tasks cannot accidentally run twice and duplicate:

- payments
- payouts
- emails
- notifications
- recommendations
- cleanup
- billing
- expiration

==================================================
17. WEBHOOK RELIABILITY
==================================================

All external webhooks must be treated as unreliable network events.

Implement:

- signature verification
- idempotency
- event IDs
- duplicate detection
- persistence of received events
- processing state
- retry mechanism
- failure visibility
- replay capability where appropriate

Never trust webhook delivery exactly once.

Webhook processing must survive:

- duplicate delivery
- out-of-order delivery
- delayed delivery
- temporary internal failure

==================================================
18. PAYMENT OBSERVABILITY
==================================================

Financial systems require enhanced observability.

Track:

payment intent
→ authorization
→ capture
→ settlement
→ refund
→ payout
→ reconciliation

Every financial event must be traceable.

Never log sensitive payment credentials.

Financial audit trails must remain immutable.

==================================================
19. SECURITY MONITORING
==================================================

Add monitoring for suspicious behavior:

- repeated failed login
- unusual authentication patterns
- token abuse
- brute force
- permission violations
- suspicious admin activity
- abnormal API usage
- excessive requests
- suspicious file uploads
- webhook signature failures

Implement rate limiting where appropriate.

Do not punish legitimate high-volume business usage without considering account tier and permissions.

==================================================
20. RATE LIMITING
==================================================

Implement layered rate limiting where required:

- anonymous
- authenticated
- endpoint-specific
- authentication endpoints
- password reset
- OTP/email verification
- search
- expensive operations
- file uploads
- AI endpoints
- admin endpoints

Rate limits must be configurable.

Avoid hardcoding arbitrary limits throughout the codebase.

==================================================
21. ADMIN OBSERVABILITY
==================================================

The platform owner must be able to understand platform health through the admin dashboard.

Provide operational sections for:

System Health
Infrastructure
API Health
Errors
Background Jobs
Payments
Webhooks
Users
Security Events
Integrations
Storage
Email
Search
Platform Metrics

The admin should be able to identify:

"What is broken?"

"Who is affected?"

"When did it start?"

"What dependency is failing?"

"Can it be retried?"

"Is money affected?"

"Is user data affected?"

Do not expose dangerous infrastructure controls to ordinary admin roles.

==================================================
22. ADMIN AUDIT LOGGING
==================================================

Every sensitive administrative action must be auditable.

Record:

- admin
- action
- target
- timestamp
- before state where appropriate
- after state where appropriate
- IP/device metadata where legally appropriate
- reason where required
- request/correlation ID

Examples:

- changing pricing
- changing fees
- changing currencies
- changing user roles
- suspending users
- modifying financial configuration
- refunds
- payout actions
- changing platform settings
- modifying permissions

Audit logs must not be casually editable/deletable.

==================================================
23. DEPLOYMENT PIPELINE
==================================================

Create a production-grade CI/CD pipeline.

Pipeline should include:

1. dependency installation
2. formatting
3. linting
4. type/static checks where applicable
5. unit tests
6. integration tests
7. security checks
8. migration checks
9. build
10. container build
11. image scanning
12. deployment
13. health verification
14. rollback capability

Never deploy code that has failed required production checks.

==================================================
24. DOCKER / CONTAINERIZATION
==================================================

Audit Docker configuration.

Ensure:

- minimal production images
- non-root execution where practical
- deterministic dependencies
- proper health checks
- correct signal handling
- environment-based configuration
- no secrets inside images
- multi-stage builds where appropriate
- reasonable image size

Separate:

web
worker
scheduler
monitoring components

where the architecture requires it.

==================================================
25. ZERO-DOWNTIME / SAFE DEPLOYMENTS
==================================================

Where infrastructure supports it, design safe deployment strategies:

- rolling deployment
- blue/green
- canary

Choose the approach appropriate to the actual infrastructure.

Handle database migrations carefully so old and new application versions do not break each other during deployment.

==================================================
26. ROLLBACK
==================================================

Every production release must have a rollback strategy.

Document:

- application rollback
- container rollback
- migration rollback limitations
- configuration rollback
- feature flag rollback

Never assume database migrations can always simply be reversed.

Use backward-compatible migration patterns where necessary.

==================================================
27. FEATURE FLAGS
==================================================

Implement feature flags where they provide meaningful production control.

Use them for:

- gradual rollout
- risky features
- experimental UI/backend behavior
- integrations
- expensive features
- emergency disablement

Feature flags must have:

- owner
- purpose
- default
- environment
- rollout state
- cleanup plan

Do not accumulate permanent dead flags.

==================================================
28. MAINTENANCE MODE
==================================================

Provide controlled maintenance functionality.

Support:

- global maintenance
- partial service maintenance
- read-only modes where appropriate

Do not unnecessarily take the entire platform offline for a localized dependency failure.

==================================================
29. EXTERNAL SERVICE FAILURE STRATEGY
==================================================

For every external integration determine:

- timeout
- retry
- backoff
- circuit breaker where appropriate
- fallback
- failure state
- observability
- user-facing behavior

External services include:

- payment providers
- email
- storage
- OAuth
- search
- AI providers
- messaging
- analytics

The platform must fail gracefully.

==================================================
30. CACHING STRATEGY
==================================================

Audit caching.

For every cache determine:

- key
- TTL
- invalidation
- ownership
- consistency requirements
- fallback behavior

Never use cache as the only source of truth for critical financial state.

==================================================
31. FILE/STORAGE OBSERVABILITY
==================================================

Monitor:

- upload failures
- processing failures
- file size violations
- invalid formats
- storage failures
- orphaned files
- processing queues

Ensure cleanup jobs exist for resources that become orphaned.

==================================================
32. EMAIL / NOTIFICATION OBSERVABILITY
==================================================

Track:

- queued
- sent
- delivered where provider supports it
- bounced
- failed
- retrying

Do not allow notification failures to crash critical business workflows unless notification delivery itself is the critical workflow.

==================================================
33. SEARCH OBSERVABILITY
==================================================

If the platform uses search infrastructure, monitor:

- indexing failures
- stale indexes
- indexing latency
- search latency
- query errors
- synchronization failures

The database must remain the source of truth.

==================================================
34. API OBSERVABILITY
==================================================

Every important API endpoint must be measurable.

Track:

- usage
- latency
- error rate
- authentication failures
- authorization failures
- rate limiting
- expensive queries

Identify high-cost endpoints.

==================================================
35. PRODUCTION SECURITY HARDENING
==================================================

Audit:

- CORS
- CSRF
- JWT configuration
- cookies
- secure headers
- HTTPS
- session security
- password policies
- brute-force protection
- rate limiting
- file upload security
- dependency vulnerabilities
- secret exposure
- permissions
- admin access
- database exposure
- debug settings

Production must never run with:

DEBUG=True

or development secrets.

==================================================
36. DEPENDENCY MANAGEMENT
==================================================

Audit all dependencies.

Identify:

- outdated dependencies
- vulnerable dependencies
- duplicate dependencies
- unnecessary dependencies
- abandoned packages

Prefer mature and maintained open-source solutions.

Do not add a library simply because it is popular.

Every new dependency must have a clear architectural reason.

==================================================
37. OPEN-SOURCE EVALUATION
==================================================

For missing infrastructure capabilities, evaluate mature open-source tools before implementing custom systems.

Potential categories:

Observability:
- OpenTelemetry
- Prometheus
- Grafana
- Loki
- Tempo
- Jaeger
- Sentry
- GlitchTip

Task monitoring:
- Flower
- Celery monitoring ecosystem

Security:
- OWASP-compatible tooling
- Trivy
- Semgrep
- Bandit where appropriate

Infrastructure:
- Docker
- Kubernetes if justified
- managed container orchestration if more appropriate

Do not install all of these automatically.

Compare the existing architecture and choose only what provides real value.

==================================================
38. COST / RESOURCE OBSERVABILITY
==================================================

Production monitoring must include resource efficiency.

Track:

- CPU
- memory
- storage
- bandwidth
- database utilization
- cache utilization
- worker utilization
- expensive background jobs
- external API usage

The system must make it possible to identify unnecessary infrastructure spending.

==================================================
39. BUSINESS + TECHNICAL INCIDENT CORRELATION
==================================================

Operational monitoring must connect technical failures with business impact.

Examples:

Payment provider failure
→ number of affected checkout attempts
→ affected transactions
→ affected users

Search outage
→ number of failed searches
→ marketplace discovery impact

Email outage
→ number of notifications affected

This is especially important for USAM because this is a marketplace with financial workflows.

==================================================
40. INCIDENT MANAGEMENT
==================================================

Create an incident workflow.

Severity examples:

SEV-1
critical platform/financial/security outage

SEV-2
major functionality unavailable

SEV-3
limited functionality degradation

SEV-4
minor/non-critical issue

Define:

- detection
- triage
- ownership
- mitigation
- communication
- resolution
- postmortem

==================================================
41. RUNBOOKS
==================================================

Create operational runbooks for important failures.

At minimum:

- database unavailable
- Redis unavailable
- Celery stopped
- payment provider unavailable
- webhook backlog
- email provider failure
- storage failure
- high CPU
- high memory
- database saturation
- deployment failure
- migration failure
- authentication outage
- suspicious security activity
- accidental data deletion
- backup restoration

Runbooks must contain actionable procedures, not generic statements.

==================================================
42. PRODUCTION DOCUMENTATION
==================================================

Create/update documentation covering:

- architecture
- deployment
- environments
- monitoring
- alerts
- backups
- recovery
- incident response
- security
- secrets
- infrastructure
- CI/CD
- rollback
- operational runbooks

Documentation must describe the actual implemented system.

Never document functionality that does not exist.

==================================================
43. FINAL PHASE-10 AUDIT
==================================================

After implementation, perform a second complete audit.

Verify:

[ ] production configuration
[ ] secrets management
[ ] structured logging
[ ] request correlation
[ ] error tracking
[ ] tracing
[ ] metrics
[ ] dashboards
[ ] health checks
[ ] alerting
[ ] SLO/SLI
[ ] database monitoring
[ ] Redis monitoring
[ ] Celery monitoring
[ ] webhook monitoring
[ ] payment monitoring
[ ] backup strategy
[ ] restore procedure
[ ] disaster recovery
[ ] CI/CD
[ ] Docker
[ ] deployment safety
[ ] rollback
[ ] feature flags
[ ] maintenance mode
[ ] rate limiting
[ ] security monitoring
[ ] admin audit logs
[ ] dependency scanning
[ ] infrastructure monitoring
[ ] cost monitoring
[ ] incident management
[ ] runbooks
[ ] documentation

==================================================
44. DO NOT STOP AT "IMPLEMENTED"
==================================================

For every item classify it:

IMPLEMENTED_CORRECTLY

IMPLEMENTED_BUT_INCOMPLETE

IMPLEMENTED_BUT_INCORRECT

PARTIALLY_IMPLEMENTED

MISSING

DUPLICATED

CONFLICTING

NOT_REQUIRED

REQUIRES_DECISION

Then fix everything that can safely be fixed during this phase.

Do not merely report problems.

==================================================
45. FINAL DELIVERABLE
==================================================

Create/update the following planning/audit files:

PHASE-10-IMPLEMENTATION.md

PHASE-10-AUDIT.md

PHASE-10-PRODUCTION-READINESS.md

PHASE-10-RUNBOOKS.md

PHASE-10-OBSERVABILITY-MAP.md

PHASE-10-REMAINING-GAPS.md

Each file must reflect the REAL current repository state.

The audit must explicitly identify:

1. what already existed
2. what was correct
3. what was wrong
4. what was missing
5. what was changed
6. what was added
7. what was removed
8. what remains
9. why something was intentionally not implemented
10. dependencies on later phases

==================================================
46. ABSOLUTE RULES
==================================================

DO NOT:

- build a demo
- build an MVP
- create fake monitoring
- create placeholder infrastructure
- duplicate existing systems
- rewrite working systems without justification
- expose secrets
- log sensitive financial credentials
- assume external services are reliable
- assume webhooks are delivered once
- assume background tasks execute once
- ignore rollback
- ignore backups
- ignore restore testing
- ignore production security
- create decorative dashboards
- add open-source libraries without evaluating them
- invent infrastructure that conflicts with the existing architecture

DO:

- inspect first
- compare
- research when necessary
- reuse
- consolidate
- harden
- instrument
- test
- document
- verify
- fix
- preserve compatibility
- keep the architecture clean

IMPORTANT:

If you discover a better production-grade architecture while researching, do not blindly implement it.

Compare it against the existing USAM architecture.

Explain the tradeoff.

Choose the architecture that provides the best combination of:

reliability
security
maintainability
cost
performance
simplicity
scalability
operational control

without creating unnecessary complexity.

FINAL REQUIREMENT:

When Phase 10 is complete, do NOT simply say "done".

Produce the complete Phase-10 audit and clearly identify whether the USAM backend is operationally ready for production or exactly what remains before production deployment.