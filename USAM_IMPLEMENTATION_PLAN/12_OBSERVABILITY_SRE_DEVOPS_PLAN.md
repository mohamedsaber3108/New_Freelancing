# 12 — Observability, SRE & DevOps Plan

Consolidates the two observability specs (see `01` C-6). Django-specific details preferred.

## Environments & config

- `local / development / staging / production / test`. Strongly validated env config; fail-fast
  when required production config is missing. No secrets in source control; no dev defaults
  silently used in prod; `DEBUG=False` in production (validated at startup).

## Structured logging

- JSON logs in production with: timestamp, level, service, environment, request_id,
  correlation_id, trace_id, method, endpoint, status, latency, user UUID (safe), actor type,
  resource id, error code/type. **Redact** passwords/JWT/refresh/API keys/card data/secrets/PII.

## Request correlation & tracing

- Every request gets/propagates `X-Request-ID`; returned in response; present in all logs and
  propagated into Celery tasks. OpenTelemetry tracing across HTTP→service→DB→Redis→Celery→
  external provider (payment/webhook especially), with sampling.

## Metrics & dashboards

- Prometheus metrics: HTTP (count/latency/p50/p95/p99/error rate/status dist), DB (connections/
  query latency/slow queries), Redis (hit/miss/latency), Celery (queued/success/failure/retry/
  backlog/worker health), payments (attempts/success/failure/refunds/payout failures/webhook
  failures), marketplace (registrations/active users/creation/hires/completions), system
  (CPU/mem/disk). Avoid high-cardinality labels.
- Grafana dashboards: Platform Overview, API Health, Database, Redis, Celery, Payments,
  Background Jobs, Infrastructure, Errors, Marketplace Health. No decorative/fake charts.

## Error tracking

- Sentry (or GlitchTip) via an adapter (not hard-coupled). Capture unhandled + important handled
  exceptions, task/webhook/payment/scheduled failures, with env/release/request_id/trace_id/user
  (safe) context. Never capture sensitive payloads.

## Health checks

- `GET /api/v1/health/live` (process alive), `/health/ready` (can serve — checks DB/Redis/Celery
  as appropriate), `/health/dependencies`. Liveness never depends on external services.

## Alerting & SLO

- Actionable alerts (severity + condition + threshold + expected action + escalation): API error
  rate, latency, DB/Redis down, Celery backlog, repeated task/payment/webhook failures,
  reconciliation mismatch, payout failure, storage/disk exhaustion, auth attack patterns, cert
  expiry, backup failure. SLIs/SLOs realistic (API availability/latency, job success, payment
  webhook processing, payout processing) with error budgets. Avoid alert fatigue.

## Data safety

- Backups (PostgreSQL PITR, object storage, config/secrets) with retention + encryption +
  off-site + **restore testing** (a never-restored backup is not verified). DR with RPO/RTO for
  DB/files/financial/identity/config. Graceful degradation: AI/email/analytics/recommendation
  failures never break core marketplace or corrupt orders/ledger; payment provider outage keeps
  orders recoverable.

## Deploy & delivery

- Docker: minimal, non-root, multi-stage, health checks, no secrets in images; separate `web` /
  `worker` / `beat` processes. CI/CD gates: format, lint, type checks, unit/integration tests,
  migration check, security scans (Bandit, pip-audit, Semgrep, Trivy, detect-secrets), container
  scan, API schema validation, critical E2E — deploy fails if critical checks fail. Zero-downtime
  (rolling/blue-green/canary as infra supports); backward-compatible migrations
  (expand→migrate→switch→contract). Rollback for app/container/config/feature-flags; DB rollback
  never assumed safe. Feature flags (owner/purpose/default/env/rollout/cleanup). Maintenance mode
  (global/partial/read-only). SBOM + supply-chain scanning.

## Admin system-health

- Admin control tower exposes application/API/DB/Redis/Celery/storage/payments/email/security
  health with Healthy/Warning/Critical; connects technical failures to business impact (payment
  provider outage → affected checkouts/transactions/users). Sensitive infra controls gated.
- Runbooks for: DB down, Redis down, Celery stopped, payment provider outage, webhook backlog,
  email failure, storage failure, high CPU/mem, DB saturation, deploy/migration failure, auth
  outage, suspicious activity, accidental deletion, backup restore.

## Deliverables (backend repo)

`docs/infrastructure/*` (production architecture, env config, observability, logging, metrics,
tracing, alerting, celery ops, DB ops, backup/restore, DR, deployment, rollback, security ops,
incident response, production readiness) + `docs/audit/production-readiness.md`.
