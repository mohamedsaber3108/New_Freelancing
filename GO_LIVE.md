# USAM — Go-Live

The platform is code-complete and has been validated live on a containerized production stack
(Postgres 16 + Redis 7 + gunicorn + Celery worker/beat, `DEBUG=False`). This is the final
checklist. Everything except the two credential-bound steps is already done.

## Status snapshot
- Backend: M0–M9 complete + productionized (Stripe, LLM, Docker, CI, seeds, hardening).
- Quality: 156 tests pass · check clean · no migration drift · OpenAPI 0 errors ·
  black/isort/flake8 clean · bandit clean.
- Contract: **96/96** frontend endpoints resolve to backend routes (audited).
- Frontend `src/` never modified; real API is opt-in via env.

## Run it locally (one command)
```bash
bash scripts/quickstart.sh          # docker compose up + migrate + seed
```
Then browse http://localhost:8000/api/docs/ or connect the frontend
(`VITE_API_URL=http://localhost:8000`, see `backend/docs/FRONTEND_INTEGRATION.md`).

## The 2 steps that require YOUR credentials
These cannot be done for you (they need your GitHub login and your production secrets):

### 1. Push to your git remote
```bash
bash scripts/push-to-remote.sh https://github.com/<you>/<repo>.git
# or: git remote add origin <url> && git push -u origin main
```
CI (`.github/workflows/backend-ci.yml`) runs automatically on push.

### 2. Provision production secrets
Copy `backend/.env.production.example` → your host's `.env` (or secrets manager) and fill:
- `POSTGRES_PASSWORD` — required by `docker-compose.yml`; compose stops without it. Use a long random value.
- `SECRET_KEY` — required by `docker-compose.yml`; generate:
  `python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"`
- `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `DATABASE_URL`, `REDIS_URL`
- (optional) `PAYMENT_GATEWAY=stripe` + `STRIPE_SECRET_KEY`/`STRIPE_WEBHOOK_SECRET`
- (optional) `AI_PROVIDER=llm` + `AI_API_KEY`

Deploy: `docker compose up -d --build` on the host, or use `backend/deploy/` (systemd + nginx)
for a VM. See `backend/docs/DOCKER.md` and `backend/docs/OPS_RUNBOOK.md`.

Payments and AI run fully via mock/deterministic defaults with **no keys** — the platform is
functional the moment it boots; real providers are one env flag away.
