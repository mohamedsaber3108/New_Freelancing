# 13 — Testing, QA & Resilience Plan

Correctness is non-negotiable — especially finance, authorization, tenant isolation, and state
machines. A capability is not "done" until it is tested to the Definition of Done.

## Test architecture (layers)

Unit · Integration · API/contract · Database · Auth · Authorization · Permission · Workflow ·
State-machine · Financial · Payment · Payout · Refund · Dispute · Notification · Async/Celery ·
File-upload · Search · Matching · Recommendation · AI-contract · Enterprise-workflow · Security ·
Performance · Concurrency · Failure/recovery · End-to-end.

Backend tooling: `pytest`, `pytest-django`, `factory_boy`, `coverage`, DRF `APIClient`,
`freezegun`, `hypothesis` (where valuable). Frontend: Vitest + RTL + Playwright. Add no
unnecessary dependencies.

## Priority coverage (not a % target — these must be covered)

- **Financial invariants:** `sum(debits)==sum(credits)`; no double payment; webhook cannot
  double-credit; `refund ≤ refundable`; `payout ≤ eligible`; decimal precision/rounding; FX
  preserved; fee/tax/discount/credit correctness; idempotency; reconciliation.
- **State machines:** engagement/project/milestone/payment/payout/dispute/subscription/retainer/
  invoice/contract/provider/verification — valid transitions pass, invalid transitions rejected,
  duplicate/race/retry/timeout/rollback handled. No illegal transition reachable via API.
- **Authorization & tenancy:** Tenant A cannot access Tenant B; client cannot modify provider
  earnings; provider cannot modify ledger; unauthorized agent cannot execute privileged tool;
  completed engagement cannot be arbitrarily reopened; IDOR/BOLA; horizontal/vertical escalation.
- **Idempotency & webhooks:** duplicate payment/webhook/task produces same final state;
  signature/timestamp/replay verified.

## Security testing

OWASP Top 10 (SQLi, XSS, CSRF, SSRF, IDOR/BOLA, broken access control, mass assignment, insecure
upload, path traversal), secret/PII leakage, rate-limit bypass, brute force, privilege
escalation, webhook forgery/replay. Tooling: Bandit, pip-audit, Semgrep, Trivy, detect-secrets,
OWASP ZAP (evaluate before adding). Object-level authz tested, not just endpoint-level.

## AI safety testing

Model unavailable/timeout/malformed; hallucinated IDs; unauthorized action request; prompt
injection; tool abuse; excessive cost; infinite loops. AI respects identity/role/scope/perms/
approval thresholds; high-impact actions require approval.

## Resilience / chaos

Worker crash, queue restart, broker/DB temporary failure, external API outage, duplicate/delayed/
out-of-order delivery — platform recovers without state corruption. Circuit breakers + timeouts +
retries (transient only) + graceful degradation. Distributed locks for scheduled financial jobs.

## Performance

Identify critical journeys (bootstrap/login/dashboard/search/discovery/checkout/project/
messaging/finance/admin). Measure latency/throughput/DB queries/N+1/memory/cache/queue latency.
Load testing with k6 or Locust. Realistic targets, not invented numbers.

## Disaster recovery

Test DB restore + app startup + migration compatibility + critical data integrity + auth +
financial records + file access + background jobs. Documented RPO/RTO. A never-restored backup is
not verified.

## CI/CD quality gates

Deployment fails on: failing critical tests, migration issues, security scan findings above
threshold, API schema mismatch. No bypass except a controlled emergency procedure.

## Final QA verdict model

Per the final-pass spec: status is `PASS` / `CONDITIONAL` / `FAIL`. `PASS` requires no P0
blockers, verified critical workflows, verified financial integrity, verified security baseline,
verified FE↔BE contracts, passing tests, documented deployment/config requirements, and no
critical fake/demo implementation in production paths. Never "PASS because it compiles."

## Deliverables (backend repo)

`docs/testing/*` (TEST_STRATEGY, TEST_MATRIX, STATE_MACHINE_TESTS, SECURITY_TEST_PLAN,
PERFORMANCE_TEST_PLAN, RESILIENCE_TEST_PLAN, DISASTER_RECOVERY_TEST, PRODUCTION_READINESS_
CHECKLIST, KNOWN_FAILURES) + `docs/audit/PHASE_AUDIT.json` machine-readable findings.
