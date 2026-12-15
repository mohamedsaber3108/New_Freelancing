# Observability plan (config to add later)

Nothing here is deployed. The production host is a single small instance, so no service in
this plan was added to `docker-compose.yml`. Add each piece only after checking free RAM
(`free -m`) and disk. If the host has under 8 GB RAM, prefer hosted free tiers
(Grafana Cloud, Sentry/GlitchTip cloud) over local containers.

## Already in the code (cost nothing when off)

| Item | Where | Switch |
|------|-------|--------|
| Commit id in health responses | `/health/`, `/health/live/`, `/health/ready/` field `sha` | env `GIT_SHA` (default `unknown`) |
| JSON logs with `request_id` and `correlation_id` | `apps/core/logging.py`, `LOGGING` in base settings | env `LOG_FORMAT=json|verbose` |
| Sentry error reporting | `config/settings/production.py` (sentry-sdk is pinned in `requirements/production.txt`) | env `SENTRY_DSN`, ignored when empty |
| TLS expiry check | `manage.py check_tls_expiry`, beat entry `usam-check-tls-expiry` (seeded by engine migration 0003) | env `PUBLIC_DOMAIN` |
| Public catalog cache | `apps/core/catalog_cache.py` | env `CATALOG_CACHE_TTL` (0 = off) |

The `X-Request-ID` response header is set on every response, so a user-reported id can be
searched in the JSON logs.

## 4. Prometheus and exporters (not added)

Needs `django-prometheus` (not installed) plus containers. Add later:

```yaml
# docker-compose.override.observability.yml (do not merge into the main file until sized)
services:
  prometheus:
    image: prom/prometheus:v2.55.1
    volumes:
      - ./deploy/prometheus.yml:/etc/prometheus/prometheus.yml:ro
    mem_limit: 256m
  node-exporter:
    image: prom/node-exporter:v1.8.2
    mem_limit: 64m
  celery-exporter:
    image: danihodovic/celery-exporter:latest   # pin a version before use
    command: ["--broker-url=${CELERY_BROKER_URL}"]
    mem_limit: 128m
```

```yaml
# deploy/prometheus.yml
scrape_configs:
  - job_name: django
    metrics_path: /metrics
    static_configs: [{targets: ["backend:8000"]}]
  - job_name: node
    static_configs: [{targets: ["node-exporter:9100"]}]
  - job_name: celery
    static_configs: [{targets: ["celery-exporter:9808"]}]
```

Django side: add `django-prometheus` to requirements, add `django_prometheus` to
`INSTALLED_APPS`, wrap `MIDDLEWARE` with its Before/After middleware, route `/metrics`
behind nginx allow-list (internal network only, never public).

Suggested alerts: instance down 2 min, 5xx rate above 2% for 5 min, p95 latency above 1.5 s
for 10 min, disk above 85%, memory above 90%, Celery queue length growing 15 min.

## 6. Error tracking (Sentry or GlitchTip)

Backend: set `SENTRY_DSN` in the production env file. Nothing else to change.
Frontend: add `@sentry/react`, initialise once in the app entry with
`dsn: import.meta.env.VITE_SENTRY_DSN`, skip init when it is empty, and upload source maps
in the build step with an auth token held in CI secrets (name only: `SENTRY_AUTH_TOKEN`).
GlitchTip is Sentry-API compatible and can use the same DSN setting.

## 7. pgbouncer (not added)

Only needed when Postgres connections become the limit (watch `pg_stat_activity`).

```yaml
  pgbouncer:
    image: edoburu/pgbouncer:latest   # pin a version before use
    environment:
      DB_HOST: db
      DB_USER: ${POSTGRES_USER}
      DB_PASSWORD: ${POSTGRES_PASSWORD}
      POOL_MODE: transaction
      MAX_CLIENT_CONN: 200
      DEFAULT_POOL_SIZE: 20
    mem_limit: 64m
```

Django changes when switching: point `DB_HOST` at `pgbouncer`, set `DISABLE_SERVER_SIDE_CURSORS`
to true in `DATABASES["default"]`, keep `CONN_MAX_AGE` at 0 to 60, and run migrations over a
direct connection to Postgres (transaction pooling breaks advisory locks used by some tools).

## 10. Load tests (k6)

Script: `deploy/load/catalog.js`. Do not run it against the live site from the host that
serves it, and never above the agreed rate without the owner's approval. Run it against a
staging copy or a local stack:

```
k6 run -e BASE_URL=http://localhost:8000 deploy/load/catalog.js
```

Thresholds in the script: p95 under 800 ms, error rate under 1%. Record results as
markdown under `docs/perf/` with the date, commit sha and host size.

## Frontend error reports (built, off until a DSN is set)

`src/lib/sentry.ts` starts `@sentry/react` only when `VITE_SENTRY_DSN` is set at build time (loaded
with a dynamic import; a build without it carries no SDK code). `release` is the build's git sha
(`VITE_GIT_SHA`, else `GIT_SHA`, else `git rev-parse HEAD`), the same value the backend reports.
Errors reach Sentry from the route error boundary (`src/components/states/route-error.tsx`).
No user object, no personal data (`sendDefaultPii` false), no tracing. BLOCKED-OWNER: a Sentry project
and its DSN; a processor register row; the scrubbing rules in the Sentry project settings.
