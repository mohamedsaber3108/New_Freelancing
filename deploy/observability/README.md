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
5xx above 2%, p95 above 1.5 s, disk 85%, memory 90%, queue growth, burn rate), Grafana
provisioning (datasource, dashboard `usam-overview`, two alert rules). Alert delivery
(email, Telegram, WhatsApp) needs the owner's contact points in Grafana: not configured here.

Custom metrics from `apps/core/metrics.py`: `usam_celery_queue_depth{queue}`,
`usam_engine_runs_24h{engine,status}`, `usam_ai_cost_usd_24h`. WebSocket connection count is
not exported yet.

## pgbouncer (profile `pooling`)

`docker compose --profile pooling up -d pgbouncer`, then in `.env` point the app at it:
`DATABASE_URL=postgres://usam:<password>@pgbouncer:5432/usam` and `DB_USE_PGBOUNCER=true`
(turns off server-side cursors). Run migrations over a direct connection to `db`
(`DATABASE_URL` for that one command), because transaction pooling breaks advisory locks.

## Postgres tuning and slow-query report

`db-tuning.override.yml` (see its header). `python manage.py pg_slow_report` prints the top
queries; beat runs it weekly (`usam-weekly-slow-query-report`, logs the top 20).
