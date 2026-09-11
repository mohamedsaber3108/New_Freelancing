# 07 — Events & Workflows Plan

Domains communicate through domain events, not direct cross-domain DB coupling.

## Event model

- Naming: `<domain>.<entity>.<past_tense>` e.g. `engagement.completed`, `payment.released`.
- Envelope: `event_id, event_type, event_version, aggregate_type, aggregate_id, actor_type,
  actor_id, tenant_id, organization_id, workspace_id, correlation_id, causation_id, trace_id,
  occurred_at, published_at, payload, metadata, schema_version`.
- Payload = IDs + minimal immutable facts, not full objects.
- Delivery is **at-least-once** → all consumers idempotent. Never assume exactly-once.

## Reliability patterns

- **Transactional outbox:** DB mutation + `outbox_event` insert in one transaction; a publisher
  (Celery beat, every few min) drains it with backoff/jitter → event bus. Never publish before
  commit.
- **Inbox / idempotent consumer:** unique `(event_id, consumer_name)`; duplicate events do not
  re-run side effects.
- **DLQ + replay:** failed events quarantined; admin can inspect/retry/replay. Each consumer
  declares REPLAYABLE vs NON_REPLAYABLE. `payment.released` side effect is **NON-replayable**;
  search indexing / analytics / recommendation are replayable.
- **Ordering:** per-aggregate sequence numbers where order matters (engagement, project,
  milestone). No reliance on global order.
- **Versioning:** events are contracts; additive changes only; `event_version` bumped for
  breaking changes with dual-read during migration.
- **Correlation/causation:** trace a user action across problem→discovery→match→engagement→
  payment→proof→reputation.
- **Circular-event protection:** detect loops (e.g. profile.updated→recommend→profile.updated),
  debounce/throttle, source tagging, event-storm backpressure.

## Core event chain (the product loop as events)

```
engagement.funded → project.started → milestone.submitted → qa.completed →
milestone.accepted → engagement.completed → outcome.verification.requested →
outcome.verified → payment.released → proof.created → reputation.updated →
matching.signals.updated → recommendation.generated
```

## Async job system (Celery)

- Priority queues: CRITICAL (payments, webhooks, reconciliation) / HIGH (user-triggered AI,
  matching, notifications) / NORMAL (indexing, analytics) / LOW (recompute, maintenance).
- Every task: retry policy, exponential backoff + jitter, max attempts, timeout, idempotency,
  DLQ/failure handling, observability. Distributed locks (Redis) only where DB constraints are
  insufficient (scheduled billing, reconciliation).
- Celery Beat scheduled jobs: outbox publisher, queue health, subscription/retainer billing,
  payment retry/dunning, trial/quote expiry, reconciliation, search reindex, recommendation
  refresh, capacity refresh, cleanup, analytics aggregation, data-quality checks.

## Workflow catalog (durable; state persisted, survives restarts)

40 workflows (full catalog in `backend/docs/WORKFLOW_CATALOG.md`). Key ones:

1. User registration · 2. Email verification · 3. Organization creation · 4. Provider
onboarding · 5. Provider verification · 6. Service publishing · 7. Problem intake · 8. Dalel
discovery · 9. Matching · 10. Solution composition · 11. Team composition · 12. Quote creation
· 13. Quote acceptance · 14. Contract activation · 15. Funding · 16. Project start · 17.
Milestone submission · 18. QA · 19. Client acceptance · 20. Outcome verification · 21.
Proof-of-work · 22. Reputation update · 23. Payment release · 24. Provider payout · 25. Dispute
· 26. Refund · 27. Retainer billing · 28. Subscription billing · 29. Existing-project
continuation · 30. Notification · 31. Search indexing · 32. AI task · 33. AI approval (human-in-
the-loop) · 34. Recommendation refresh · 35. Integration sync · 36. Webhook processing · 37.
Financial reconciliation · 38. Enterprise workforce assignment · 39. Procurement approval · 40.
Enterprise compliance review.

Each workflow documents: trigger, states, commands, events, timers, dependencies,
compensation (saga), retry, timeout, approval gates, failure behavior, observability, permissions.

## Sagas / compensation

Distributed flows (e.g. funded→assign provider→activate project) use explicit compensation on
failure: release assignment, reverse reservations, initiate refund if required, record incident,
preserve audit trail. Never pretend distributed ops are atomic.

## Human-in-the-loop

`NEEDS_HUMAN_REVIEW` / `WAITING_FOR_APPROVAL` are first-class workflow states for fraud,
disputes, AI uncertainty, high-risk/high-value actions, payment anomalies. Agent state persists
while waiting; agents never bypass approval gates.

## Deliverables (backend repo)

`EVENT_REGISTRY.md`, `EVENT_DEPENDENCY_GRAPH.md`, `WORKFLOW_CATALOG.md`,
`WORKFLOW_STATE_MACHINES.md`, `EVENT_SCHEMA_CATALOG.md`, `ASYNC_IDEMPOTENCY_MATRIX.md`,
`ASYNC_FAILURE_MATRIX.md`, `RETRY_POLICY.md`, `DLQ_AND_REPLAY.md`, `ASYNC_OBSERVABILITY.md`.
