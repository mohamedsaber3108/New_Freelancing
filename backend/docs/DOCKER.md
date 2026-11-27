# Running USAM with Docker

Full stack: **PostgreSQL 16 + Redis 7 + web (gunicorn) + Celery worker + Celery beat**.

## Quick start
```bash
# from the repo root (where docker-compose.yml lives)
cp .env.example .env               # then set POSTGRES_PASSWORD and SECRET_KEY (both required)
docker compose up --build
```
- Web API: http://localhost:8000/api/v1/
- OpenAPI docs: http://localhost:8000/api/docs/
- Admin: http://localhost:8000/<secret-admin-path>/

The `web` container runs migrations + collectstatic on boot (see `backend/entrypoint.sh`),
then serves via gunicorn. `worker` and `beat` run the same image with different roles.

## Services
| Service | Role | Notes |
|---------|------|-------|
| `db` | PostgreSQL 16 | volume `pgdata`; healthchecked |
| `redis` | Redis 7 | broker + cache + result backend |
| `web` | gunicorn `config.wsgi` | migrate + collectstatic on start |
| `worker` | `celery -A config worker` | background jobs |
| `beat` | `celery -A config beat` | scheduled billing/payouts/outbox |

## Configuration (env)
Set via a root `.env` (docker compose reads it) or your shell. Key vars:
- `POSTGRES_PASSWORD` and `SECRET_KEY` (both required: compose stops without them), `ALLOWED_HOSTS`, `DEBUG`
- `DATABASE_URL` (compose sets `postgres://usam:...@db:5432/usam`)
- `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`
- `CORS_ALLOWED_ORIGINS` (frontend origin, e.g. `http://localhost:5173`)
- Payments: `PAYMENT_GATEWAY` (`mock` default, or `stripe`), `STRIPE_SECRET_KEY`,
  `STRIPE_WEBHOOK_SECRET`
- AI: `AI_PROVIDER` (`deterministic` default, or `llm`), `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`

Payments and AI both default to no-external-dependency modes, so the stack is fully functional
out of the box without any third-party keys.

## Verifying migrations on real PostgreSQL
```bash
docker compose up -d db
docker compose run --rm web migrate      # applies all migrations against Postgres
```
This is the authoritative check that every migration runs clean on Postgres (the test suite
runs on SQLite for speed; production uses Postgres).

## One-off management commands
```bash
docker compose run --rm web python manage.py seed_demo     # demo data
docker compose run --rm web python manage.py createsuperuser
```
