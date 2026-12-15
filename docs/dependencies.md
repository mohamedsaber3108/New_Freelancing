# Backend dependencies

Source of truth: `backend/requirements/*.txt`. Python 3.12 (Docker images use `python:3.12-slim`).
Versions below match the files at the time of the platform upgrade (spec 02). If they differ, the
requirements files win.

Upgrade rule: do not take a release younger than 7 days. Pick the newest release at least 7 days old
that is outside any security advisory range, then run the full backend test suite.

## base.txt (all environments)

| Package | Pin | Why |
|---|---|---|
| Django | 5.2.20 | Web framework. 5.2 is the LTS line (security fixes into 2028). |
| djangorestframework | 3.18.3 | REST API layer. Supports Django 5.2. |
| djangorestframework-simplejwt | 5.5.1 | JWT access and refresh tokens. |
| django-allauth | 65.23.1 | Registration, email verification, password reset, Google sign-in. Uses `ACCOUNT_LOGIN_METHODS` and `ACCOUNT_SIGNUP_FIELDS`; the old `ACCOUNT_*_REQUIRED` keys are removed. |
| cryptography | 44.0.0 | Needed by allauth Google sign-in to verify JWTs. |
| PyJWT | 2.13.0 | JWT handling for allauth social login. |
| drf-spectacular | 0.30.0 | OpenAPI 3 schema and Swagger at `/api/docs/`. |
| drf-spectacular-sidecar | 2026.10.1 | Swagger and Redoc assets bundled with the app (no CDN). |
| django-filter | 26.2 | List filtering on API views. |
| django-cors-headers | 4.9.0 | CORS allow-list from env. |
| python-decouple | 3.8 | Reads settings from environment variables. |
| dj-database-url | 2.3.0 | Parses `DATABASE_URL`. |
| psycopg[binary] | 3.2.10 | PostgreSQL driver (psycopg 3). Stays on 3.2.x. |
| celery | 5.4.0 | Background jobs and beat scheduler. |
| kombu | 5.6.2 | Celery messaging. Kept below 5.7, which needs redis-py 6.1 or newer. |
| redis | 5.2.1 | Broker, cache and locks client. |
| django-redis | 5.4.0 | Django cache backend on Redis. |
| Pillow | >=11.1,<13 | Avatar and upload image handling. |
| whitenoise | 6.8.2 | Serves static files from Gunicorn. |
| django-unfold | 0.110.1 | Admin theme. Newer 0.111+ needs Python 3.13, so 0.110.1 is the newest for 3.12. |
| django-storages | 1.14.4 | Object storage abstraction (S3-ready, local fallback). |
| stripe | 11.4.1 | Stripe SDK, used only when `PAYMENT_GATEWAY=stripe`. |
| httpx | 0.28.1 | HTTP client for the LLM provider, used only when `AI_PROVIDER=llm`. |

## production.txt (adds to base)

| Package | Pin | Why |
|---|---|---|
| gunicorn | 23.0.0 | WSGI server. |
| boto3 | 1.35.90 | S3 and SES. |
| sentry-sdk | 2.19.2 | Error tracking, only active when `SENTRY_DSN` is set. |
| python-json-logger | 3.2.1 | Structured logs. |

## development.txt and test.txt

development: gunicorn, django-extensions, ipython.
test: pytest, pytest-django, factory-boy, freezegun, coverage, pytest-cov, flake8, black, isort,
bandit, pip-audit. These never ship in the production image.

## Frontend

`three`, `@react-three/fiber`, `@react-three/drei` and `@types/three` were removed: nothing under
`src/`, `e2e/` or `scripts/` imports them. Frontend versions are in `package.json`.
`bun.lock` still lists them until someone with bun regenerates it; the Docker build uses npm.

# Dependencies added by programme specs

| Package | Version | Purpose | Licence | Alternative | Runtime cost |
|---|---|---|---|---|---|
| django-fsm-2 | 4.2.4 | Model state machines with `TransitionNotAllowed` (Spec 03). 4.3.0 was not used: pip resolves it together with Django 6, and Django is pinned elsewhere. | MIT | Hand-written status checks (what the repo had) | Pure Python, no tables |
| django-celery-beat | 2.9.0 | DB-backed Celery Beat schedules that staff can view and pause in Django admin (Spec 03). Pulls python-crontab, cron-descriptor, django-timezone-field. | BSD-3-Clause | Static `CELERY_BEAT_SCHEDULE` dict (what the repo had) | 4 small tables, one DB read per beat tick |
| channels | 4.3.2 (2025-11-20) | WebSocket consumers and groups for `/ws/` (Spec 07). | BSD-3-Clause | Server-sent events over plain Django (no two-way typing or read events) | Pure Python; one asyncio consumer per open socket |
| channels-redis | 4.3.0 (2025-07-22) | Redis channel layer so web, Celery workers and the `asgi` service share groups (Spec 07). Pulls msgpack. | BSD-3-Clause | In-memory layer (one process only, used in dev and tests) | Redis DB 3, a few keys per group, expiry 30 s |
| daphne | 4.2.3 (2026-07-21) | ASGI server for the `asgi` compose service (Spec 07). Pulls Twisted, autobahn. | BSD-3-Clause | uvicorn (the design names it; daphne is Channels' own server and needs no second ASGI stack) | About 100 MB RAM idle; limit 512 MB in compose |
| django-anymail | 15.3 (2026-11-24) | SES email backend and bounce/complaint webhooks (Spec 07). Inactive unless `EMAIL_BACKEND` names an anymail backend. | BSD-3-Clause | boto3 `send_raw_email` by hand (no webhook parsing) | Pure Python; webhook route is mounted only when `ANYMAIL_WEBHOOK_SECRET` is set |

All four were published at least 7 days before they were pinned. `pip check` is clean with
Django 5.2.20 and redis 5.2.1.
