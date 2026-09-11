# USAM Backend

Production platform backend for **USAM** — the AI-powered Talent, Services, Solutions &
Outcomes Platform. Django + DRF modular monolith. This is **not** an MVP; it is built to the
production Definition of Done, milestone by milestone (see `../USAM_IMPLEMENTATION_PLAN/`).

## Status
**M0 — Foundations: complete.** Project structure, settings split, custom identity + auth
(JWT + allauth), organizations/workspaces/memberships, RBAC/ABAC policy engine, multi-tenancy
context, API envelope + pagination + error contract (frontend-compatible), audit log,
idempotency store, transactional outbox + idempotent inbox, Celery/Redis foundation,
drf-spectacular OpenAPI, Unfold admin (Deep Teal), tests, and staging deploy files.

## Stack
Python 3.12 (dev verified on 3.14) · Django 5.1 · DRF 3.15 · SimpleJWT · django-allauth ·
PostgreSQL 16 (SQLite dev fallback) · Celery + Redis · OpenSearch (later) · drf-spectacular ·
django-unfold · WhiteNoise · python-decouple.

## Local setup
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |  *nix: source .venv/bin/activate
pip install -r requirements/test.txt
cp .env.example .env                 # defaults work out of the box (SQLite, console email, eager Celery)
python manage.py migrate
python manage.py seed_dev            # creates admin@usam.local / admin12345 (dev only)
python manage.py runserver
```

- API base: `http://127.0.0.1:8000/api/v1/`
- Swagger: `/api/docs/`  · ReDoc: `/api/redoc/`  · Admin: `/admin/` (set `ADMIN_URL` in prod)
- Health: `/api/v1/health/live/` and `/api/v1/health/ready/`

## Tests
```bash
pytest                # 21 tests (unit + integration + security)
pytest --cov          # with coverage
```

## API response contract (matches the existing frontend)
```jsonc
{ "success": true,  "data": {...}, "message": "OK", "errors": null }
{ "success": false, "data": null, "message": "...", "errors": {"field":["..."]},
  "code": "VALIDATION_ERROR", "request_id": "...", "timestamp": "..." }
// list data: { "count", "next", "previous", "results" }
```

## Environments
`config/settings/{base,development,production,test}.py`. Select via
`DJANGO_SETTINGS_MODULE` (defaults to development). Production enforces `DEBUG=False`, real
`SECRET_KEY`, secure cookies/HSTS, Redis cache, optional Sentry.

## Deploy (staging / first-live)
See `deploy/`: `ec2-setup.sh`, `nginx.conf`, `gunicorn.service`, `usam-worker.service`,
`usam-beat.service`, `ssl-setup.sh`, `deploy.sh`, `rollback.sh`. Production hardening
(RDS + managed Redis + S3 + scaled workers + observability + backups) is
`../USAM_IMPLEMENTATION_PLAN/12_OBSERVABILITY_SRE_DEVOPS_PLAN.md`.

## Next milestone
**M1** — deepen Identity/Org/Authorization (full role/permission tables, allauth email
verification + Google OAuth wiring, sessions/devices, step-up auth, agent-delegated
permissions) and connect the frontend transport (`src/services/api-client.ts` `resolveRequest`)
to this API. See `../USAM_IMPLEMENTATION_PLAN/14_MASTER_EXECUTION_ROADMAP.md`.
