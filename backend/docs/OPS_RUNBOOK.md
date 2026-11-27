# USAM — Operations Runbook

Operational guide for running, deploying, and maintaining the USAM backend. Pairs with
`DOCKER.md` (containers) and `FRONTEND_INTEGRATION.md` (connecting the UI).

## 1. Prerequisites
- Python 3.12 (dev works on 3.13/3.14), or Docker + Docker Compose.
- PostgreSQL 16 and Redis 7 for production (SQLite + eager Celery work for local dev).

## 2. Environment
All config is env-driven (`backend/.env`, copied from `.env.example`). Critical vars:

| Var | Purpose | Prod requirement |
|-----|---------|------------------|
| `DJANGO_SETTINGS_MODULE` | `config.settings.production` in prod | required |
| `SECRET_KEY` | signing key | **must be a real value** (prod boot fails otherwise) |
| `ALLOWED_HOSTS` | comma list of hostnames | required |
| `DATABASE_URL` | `postgres://user:pass@host:5432/db` | required |
| `REDIS_URL` / `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` | Redis endpoints | required |
| `CORS_ALLOWED_ORIGINS` | frontend origin(s) | required |
| `NUM_PROXIES` | trusted reverse proxies in front of Django (compose nginx = `1`; default `0` trusts no `X-Forwarded-For`) | set before first deploy, or all users share one throttle bucket |
| `ADMIN_URL` | secret admin path (never `admin/` in prod) | recommended |
| `PAYMENT_GATEWAY` | `mock` (default) or `stripe` | set `stripe` + keys to take payments |
| `STRIPE_SECRET_KEY` / `STRIPE_WEBHOOK_SECRET` | Stripe creds | if `stripe` |
| `AI_PROVIDER` | `deterministic` (default) or `llm` | set `llm` + key for real AI |
| `AI_API_KEY` / `AI_BASE_URL` / `AI_MODEL` | LLM creds | if `llm` |
| `SENTRY_DSN` | error tracking | optional |

Defaults keep payments (`mock`) and AI (`deterministic`) fully functional with **no external
keys**, so the platform boots and works out of the box.

## 3. First boot
```bash
# bare-metal
pip install -r requirements/production.txt   # or test.txt for dev
python manage.py migrate
python manage.py seed_dev          # admin@usam.local / admin12345 (dev only — change in prod)
python manage.py seed_taxonomy     # skills ontology
python manage.py seed_catalog      # marketplace categories
python manage.py seed_demo         # optional: rich cross-domain demo data
python manage.py createsuperuser   # real admin for production
python manage.py collectstatic --noinput
```

## 4. Running
### Docker (recommended)
```bash
# first set POSTGRES_PASSWORD and SECRET_KEY in the root .env (see .env.example); both are required
docker compose up --build          # web:8000 + worker + beat + postgres + redis
```
### Bare-metal (systemd units in backend/deploy/)
- Web: `gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3`
- Worker: `celery -A config worker -l info`
- Beat: `celery -A config beat -l info`
`backend/deploy/` ships `gunicorn.service`, `usam-worker.service`, `usam-beat.service`,
`nginx.conf`, and `deploy.sh` / `rollback.sh` / `ssl-setup.sh` for a VM deploy.

## 5. Health & readiness
- Liveness: `GET /health/live/` (process up).
- Readiness: `GET /health/ready/` (DB reachable) — use for load-balancer health checks.
- Also mirrored under `/api/v1/health/…`.

## 6. Scheduled jobs (Celery beat)
Registered in `CELERY_BEAT_SCHEDULE`:
- `usam.core.publish_outbox` — every 30s (domain event delivery).
- `usam.billing.run_billing_cycle` — daily (bill due subscriptions + retainers, dunning).
- `usam.billing.process_payouts` — weekly (pay out eligible provider earnings).
Run them manually: `python manage.py shell -c "from apps.billing.tasks import run_billing_cycle; run_billing_cycle()"`.

## 7. Payments (Stripe) enablement
1. Set `PAYMENT_GATEWAY=stripe`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`.
2. Point a Stripe webhook at `POST /api/v1/webhooks/stripe` (events:
   `payment_intent.succeeded`, `payment_intent.payment_failed`).
3. Async payments stay `PROCESSING` until the webhook settles them — the ledger only records
   money on confirmed success. To revert, set `PAYMENT_GATEWAY=mock`.

## 8. AI enablement
Set `AI_PROVIDER=llm` + `AI_API_KEY` (+ `AI_BASE_URL`/`AI_MODEL` for non-OpenAI). Any LLM error
falls back to deterministic output automatically — AI never blocks a request.

## 9. Backups
- **Database**: `pg_dump "$DATABASE_URL" > usam-$(date +%F).sql` on a schedule; test restores.
- **Media**: back up `MEDIA_ROOT` (or use S3 via `USE_S3=True` + bucket vars).
- The ledger is append-only and authoritative for money — never mutate it manually; correct via
  compensating transactions (refund/credit/compensation).

## 10. Scaling
- Web: increase gunicorn workers / add web replicas behind the LB (stateless; JWT auth).
- Workers: scale `celery worker` replicas; keep exactly **one** `beat` instance.
- DB: connection pooling (conn_max_age=600 already set); read replicas for heavy reads later.
- Search currently runs on the DB behind a stable interface; wire OpenSearch when needed.

## 11. Incident response & rollback
- Roll back a bad deploy: `backend/deploy/rollback.sh` (bare-metal) or redeploy the previous
  image tag (Docker).
- Migrations: forward-only in prod. To undo, ship a new corrective migration; avoid
  `migrate <app> <prev>` on shared data unless you understand the data impact.
- Payment disputes/incidents: mark an `Incident` (trust app), issue `Compensation` (billing) —
  both flow through the ledger and audit log.
- Every state change emits a domain event + `AuditLog` row; use these for forensics.

## 12. Post-deploy smoke checklist
```bash
curl -fsS http://HOST/health/ready/
# login (expects data.accessToken)
curl -fsS -X POST http://HOST/api/v1/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"admin@usam.local","password":"<pw>"}'
curl -fsS http://HOST/api/v1/providers        # public catalog returns data
```
See `docs/api.http` for a full manual verification set.
```
python manage.py check --deploy   # confirms prod security settings
```
