# Observability stack (compose profiles)

Nothing here starts with a plain `docker compose up`. Both profiles are off until the owner
turns them on. Check `free -m` first: the stack needs about 700 MB RAM. On a host under 8 GB
prefer hosted Grafana Cloud and skip the local containers.

## Turn on metrics (profile `observability`)

1. In `.env` set `METRICS_ENABLED=true`, `GRAFANA_ADMIN_PASSWORD=<long random value>`.
   Optional: `METRICS_TOKEN=<random>` (then add `authorization` with that token to the
   `django` job in `prometheus.yml`).
2. `docker compose --profile observability up -d`
3. Grafana listens on `127.0.0.1:3001` only. Reach it through an SSH tunnel:
   `ssh -L 3001:127.0.0.1:3001 <host>`. Prometheus has no published port.
4. Django `/metrics` is refused for any request that carries `X-Forwarded-For` (everything that
   came through nginx) and for non-private callers. nginx does not route `/metrics` anyway.

Contents: `prometheus.yml` (scrape jobs), `alerts.yml` (Prometheus rules: instance down,
5xx above 2%, p95 above 1.5 s, disk 85%, memory 90%, queue growth, fast and slow burn rate,
SQL statements per request), Grafana
provisioning (datasource, dashboard `usam-overview`, two alert rules). Alert delivery
(email, Telegram, WhatsApp) needs the owner's contact points in Grafana: not configured here.

Custom metrics from `apps/core/metrics.py`: `usam_celery_queue_depth{queue}`,
`usam_engine_runs_24h{engine,status}`, `usam_ai_cost_usd_24h`, `usam_websocket_connections`,
`usam_celery_task_seconds{queue}` (histogram), `usam_db_queries_per_request{view}` (histogram),
and the SLO gauges `usam_slo_availability_target` (setting `SLO_AVAILABILITY_TARGET`, default 0.999)
and `usam_slo_api_read_p95_seconds` (`SLO_API_READ_P95_SECONDS`, default 0.25). The values are
from `00_ANALYSIS/06` section 5.1. The burn-rate alerts use `1 - usam_slo_availability_target`, so
changing the setting changes the alert; no number is repeated in `alerts.yml`.
The last three are written to Redis by the asgi, worker and web processes (`apps/core/telemetry.py`)
because only web serves `/metrics`; they are written only while `METRICS_ENABLED=true`.

## Logs: Vector and Loki (profile `observability`)

`vector.toml` reads the app containers and `loki.yml` stores their JSON lines for
`LOG_RETENTION_DAYS` days (default 14). Grafana has a `Loki` data source. Steps and queries:
`docs/ops/log-shipping.md`. The image tags (`grafana/loki:3.5.0`, `timberio/vector:0.47.0-alpine`)
were not pulled or started on the build host (no Docker there): run the profile once on staging
and check `docker compose --profile observability ps` before relying on it.

## pgbouncer (profile `pooling`)

`docker compose --profile pooling up -d pgbouncer`, then in `.env` point the app at it:
`DATABASE_URL=postgres://usam:<password>@pgbouncer:5432/usam` and `DB_USE_PGBOUNCER=true`
(turns off server-side cursors). Run migrations over a direct connection to `db`
(`DATABASE_URL` for that one command), because transaction pooling breaks advisory locks.

## Postgres tuning and slow-query report

`db-tuning.override.yml` (see its header). `python manage.py pg_slow_report` prints the top
queries; beat runs it weekly (`usam-weekly-slow-query-report`, logs the top 20).
