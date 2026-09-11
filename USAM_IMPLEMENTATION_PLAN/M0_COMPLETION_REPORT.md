# M0 — Completion Report

**Status: COMPLETE and verified.** Production-grade Django foundation for USAM, built to the
existing frontend contract without touching the frontend. This is the real foundation, not a
placeholder scaffold. Below is the full report against the requested checklist.

---

## 1. Every file created / modified

**No frontend files were modified.** `git status --short src/` is clean. All work is under
`backend/` (79 source files). Key files:

Project config
- `backend/manage.py`
- `backend/config/__init__.py` (loads Celery app), `config/celery.py`, `config/wsgi.py`, `config/asgi.py`, `config/urls.py`
- `backend/config/settings/{base,development,production,test}.py`

Core foundation (`apps/core/`)
- `models.py` — UUIDModel, TimeStampedModel, SoftDeleteModel, BaseModel, **AuditLog**, **IdempotencyKey**, **OutboxEvent**, **InboxEvent**, **DeadLetterEvent**
- `money.py` — Decimal Money value object (frontend `{amount,currency}` contract)
- `context.py` — request/correlation/tenant contextvars (survives into services/tasks)
- `renderers.py` — **EnvelopeJSONRenderer** (`{success,data,message,errors}`)
- `exceptions.py` — **envelope_exception_handler** + stable error codes + ConflictError/InvalidStateError/IdempotencyConflict
- `pagination.py` — **EnvelopePageNumberPagination** (`{count,next,previous,results}`)
- `middleware.py` — RequestContextMiddleware + TenantContextMiddleware
- `policy.py` — **Policy Decision Engine** (ALLOW/DENY/REQUIRE_APPROVAL/REQUIRE_STEP_UP, RBAC+ABAC rule registry, default-deny)
- `events.py` — `emit()` (outbox) + `already_processed()`/`mark_processed()` (idempotent inbox, savepoint-safe)
- `audit.py` — append-only audit helper
- `tasks.py` — `publish_outbox` Celery task (row-locked, idempotent, DLQ on exhaustion)
- `views.py` — `/health/live`, `/health/ready`
- `admin.py` — Unfold admin for audit/outbox/inbox/DLQ/idempotency
- `apps.py`, `management/commands/seed_dev.py`, `migrations/0001_initial.py`

Identity/auth (`apps/accounts/`)
- `models.py` — custom **User** (AbstractUser, email login, UUID, role, status, soft delete, `name`/`nameAr`/`permissions_list`/`organization_id` matching frontend)
- `serializers.py` — UserSerializer + build_session + Register/Login/ProfileUpdate/ChangePassword (frontend `User`/`Session`/register-payload shapes)
- `views.py` — Register, Login, Logout, TokenRefresh (rotating), Google (contract stub for M1), Me (GET/PATCH/DELETE soft), ChangePassword, Session — all `@extend_schema`-annotated
- `urls.py`, `permissions.py` (PolicyPermission bridge), `signals.py` (emits `identity.user.created`), `admin.py`, `migrations/0001_initial.py`

Organizations/tenancy (`apps/organizations/`)
- `models.py` — Organization, Workspace, OrgRole, Membership (+ unique constraints, indexes)
- `serializers.py`, `views.py` (tenant-scoped list APIs), `urls.py`, `admin.py`, `migrations/0001_initial.py`

Tooling / deps / deploy
- `requirements/{base,development,production,test}.txt`
- `pytest.ini`, `setup.cfg`, `.gitignore`, `.env.example`, `README.md`
- `deploy/`: `ec2-setup.sh`, `nginx.conf`, `gunicorn.service`, `usam-worker.service`, `usam-beat.service`, `ssl-setup.sh`, `deploy.sh`, `rollback.sh`
- `tests/`: `conftest.py`, `factories.py`, `unit/test_foundations.py`, `integration/test_health.py`, `integration/test_auth.py`, `integration/test_tenant_and_pagination.py`

Plan doc updated: `USAM_IMPLEMENTATION_PLAN/M0_COMPLETION_REPORT.md` (this file).

## 2. Every dependency added and why
| Dependency | Why |
|---|---|
| Django 5.1.5, DRF 3.15.2 | Core framework + API (per plan `02`) |
| djangorestframework-simplejwt | JWT access/refresh (15m/7d), rotation + blacklist |
| django-allauth | registration/verification/password-reset/Google OAuth (concrete auth choice, `01` C-16) |
| cryptography, PyJWT | required transitively by allauth Google (JWT verification) |
| drf-spectacular (+sidecar) | OpenAPI/Swagger at `/api/docs/`, bundled UI assets |
| django-filter | list filtering on list endpoints |
| django-cors-headers | CORS whitelist for the frontend origin |
| python-decouple, dj-database-url | env config + `DATABASE_URL` parsing |
| psycopg[binary] 3.2.10 | PostgreSQL 16 driver (bumped from 3.2.3 for py3.13/3.14 wheels) |
| celery, redis, django-redis | async jobs + Beat + cache/locks/broker |
| whitenoise | static file serving via Gunicorn |
| django-unfold | admin UI theme (Deep Teal, not purple — `01` C-17) |
| django-storages | S3-ready object storage abstraction |
| Pillow (>=11.1,<13) | ImageField (avatars); >=12.3 provides py3.14 wheels |
| gunicorn | WSGI server (dev + prod parity) |
| pytest, pytest-django, factory_boy, freezegun, coverage, pytest-cov | test foundation |
| flake8, black, isort, bandit, pip-audit | lint/format/security CI gates |
| sentry-sdk, python-json-logger, boto3 (prod) | observability + AWS/S3 (prod requirements) |

All are mature, maintained, permissively licensed OSS — none added blindly.

## 3. Database models / migrations created
Migrations applied cleanly (`0001_initial` per app):
- **core:** AuditLog, IdempotencyKey, OutboxEvent, InboxEvent, DeadLetterEvent
- **accounts:** User (custom AUTH_USER_MODEL)
- **organizations:** Organization, Workspace, OrgRole, Membership (+ unique constraints:
  role(org,key), workspace(org,slug), membership(user,org,workspace); index membership(user,status))
- Plus Django/allauth/simplejwt token_blacklist tables.
Verified: `migrate` OK, `makemigrations --check` → "No changes detected", `check` → 0 issues.

## 4. APIs / endpoints implemented (all under `/api/v1/`, enveloped, documented in Swagger)
- Auth: `POST /auth/register`, `/auth/login`, `/auth/logout`, `/auth/refresh` (rotating), `/auth/google` (501 contract stub → M1)
- Session/user: `GET /session`, `GET|PATCH|DELETE /users/me`, `POST /users/me/change-password`
- Organizations (tenant-scoped): `GET /organizations`, `GET /workspaces`, `GET /memberships`
- System: `GET /health/live`, `/health/ready`, `/api/v1/health/*`; `GET /api/schema/`, `/api/docs/`, `/api/redoc/`

## 5. Foundations implemented
- **Authentication:** email/password + JWT (SimpleJWT), refresh rotation + blacklist, logout revokes refresh. allauth installed & configured (Google provider ready; full flow wired in M1).
- **Authorization:** central **Policy Decision Engine** (RBAC+ABAC, rule registry, default-deny, ALLOW/DENY/REQUIRE_APPROVAL/REQUIRE_STEP_UP); `PolicyPermission` DRF bridge; coarse role→permission map matching frontend `Permission` union.
- **Tenancy:** Organization/Workspace/Membership model; `TenantContext` via contextvars set from the authenticated identity (never client-supplied); list APIs scoped to the caller's memberships (verified by isolation test).
- **Policy/identity separation:** User ≠ Account role ≠ Org ≠ Workspace ≠ Membership.
- **Events/outbox:** `OutboxEvent` written in-transaction via `emit()`; `publish_outbox` Celery task drains it (row-locked, idempotent, DLQ). `identity.user.created` emitted on registration.
- **Idempotent inbox:** `InboxEvent` unique `(event_id, consumer_name)`, savepoint-safe `mark_processed()` (verified by test).
- **Celery/Redis:** app configured (web/worker/beat), eager in dev/test, priority queues declared; `usam.debug.ping` returns `pong`.
- **Idempotency store:** `IdempotencyKey` model (unique key+operation) ready for money/state commands (M5+).
- **Error handling:** custom exception handler → enveloped errors with stable codes + request_id + timestamp; never leaks internals (verified: unhandled → generic 500 envelope).
- **Audit:** append-only `AuditLog`; recorded on register/login/logout/profile-update/password-change/account-deletion.
- **Observability foundation:** request/correlation IDs on every response header + context; structured logging config.

## 6. Tests written and executed — results
`pytest` → **21 passed** (unit + integration + security markers), 12s.
- Unit (`test_foundations.py`): Money is Decimal/currency-safe/exact; policy denies anon writes & allows superuser; event consumer idempotency (duplicate → False); outbox emit writes PENDING; user soft-delete + permissions.
- Integration (`test_health.py`): liveness/readiness envelope + DB check + X-Request-ID header.
- Integration (`test_auth.py`): register→Session shape; duplicate email→field error (VALIDATION_ERROR); login→me; invalid creds→400; me requires auth→401 (AUTHENTICATION_REQUIRED); refresh rotates; change password; soft-delete (not hard delete).
- Security (`test_tenant_and_pagination.py`): pagination envelope shape; **tenant isolation** (User A cannot see User B's org).
Also verified: `manage.py check` (0 issues), `makemigrations --check` (none), `collectstatic` (201 files), Celery `pong`, and live HTTP smoke tests (register 201, login, /users/me authed + 401 envelope, /api/docs 200).

## 7. Frontend contract compatibility verification
Confirmed against the actual frontend code:
- Envelope `{success,data,message,errors}` — matches `src/types/index.ts ApiEnvelope` and `api-client.ts` unwrap. ✔
- Pagination `{count,next,previous,results}` — matches `Paginated<T>`. ✔
- Error shape `{success:false,message,errors,code,request_id,timestamp}` — maps to `api-client.ts toApiError` (`errors`→`fieldErrors`, `code`, status). ✔
- `Session` `{user,accessToken,refreshToken,onboardingComplete,emailVerified}` — matches `src/types/auth.ts`. ✔ (verified over HTTP)
- `User` `{id,name,nameAr,email,avatarUrl,role,permissions,locale,organizationId}` — exact key match. ✔ (verified over HTTP)
- `Role` values (`freelancer`, `individual_client`, ...) and register payload (`intent/firstName/lastName/email/password/country/language/acceptTerms`) — match. ✔
- Base path `/api/v1/` — frontend `API_BASE_URL` becomes `${VITE_API_URL}/api/v1` at wiring time (M1). Frontend service methods map to implemented endpoints (auth/session/users; org list). No frontend change required for the transport flip.

## 8. Remaining gaps / blockers / external dependencies
- **Not blockers (scheduled):** full allauth email-verification + Google OAuth flow, sessions/devices listing, step-up auth, API keys, agent-delegated permission tables, full org CRUD/invitations — all **M1**. The `/auth/google` endpoint returns 501 by design until M1.
- **Frontend transport flip** (mock → real at `resolveRequest`) is **M1** (backend contract now exists).
- **External:** none required for M0. (Payment provider = M8; AI provider = M9; both interface-only now.)
- **Env note:** on this Windows shell the Microsoft Store Python alias breaks `venv`; the real interpreter `M:\Python314\python.exe` was used. Always set `DJANGO_SETTINGS_MODULE` explicitly when invoking `manage.py` here (shell env-propagation quirk).

## 9. Decisions made during implementation (and why)
- **Python 3.14 (local) vs 3.12 (target):** kept pins 3.14-compatible (psycopg 3.2.10, Pillow ≥12.3) while `python_requires` stays ≥3.12. No architectural impact; prod targets 3.12.
- **Login authenticates against email directly** (not `authenticate(username=...)`) to avoid backend-specific `username` keyword resolution with the custom email User + allauth backend. Behavior identical, more robust.
- **`organization_id` derived from primary active membership** (not stored on User) — honors "User ≠ Organization" separation while satisfying the frontend `User.organizationId` field.
- **Idempotent inbox uses a savepoint** so a duplicate insert never poisons the surrounding transaction (correctness fix found via test).
- **Only apps with real models are in INSTALLED_APPS** (core/accounts/organizations); the other 11 domain apps are added at their milestones to avoid empty placeholder apps (honors "no fake/placeholder" rule).
- **allauth kept even though M0 auth uses SimpleJWT directly** — installing it now reserves the identity architecture for M1 verification/OAuth without a later rewrite.

## 10. M0 Definition-of-Done checklist
- [x] Project structure (config + settings split + apps + tests + deploy + requirements)
- [x] Configuration (env via decouple, `.env.example`, per-env settings, fail-safe prod)
- [x] Database foundation (custom User, org/workspace/membership, base models, migrations applied, constraints/indexes)
- [x] Authentication foundation (JWT + refresh rotation + allauth installed; register/login/logout/refresh/me/change-password)
- [x] Authorization foundation (central Policy Decision Engine, RBAC/ABAC hooks, default-deny, DRF bridge)
- [x] Tenancy foundation (context + org/workspace/membership + server-side scoping + isolation test)
- [x] API contract/envelope (renderer + pagination + exception handler + error codes — frontend-exact)
- [x] Identifiers (public UUID on every model)
- [x] Auditability (append-only AuditLog + helper wired into auth flows)
- [x] Events/outbox (transactional outbox + emit + publisher task)
- [x] Idempotency (IdempotencyKey model + idempotent inbox consumers)
- [x] Celery/Redis foundations (app, worker/beat units, eager dev/test, ping verified)
- [x] Error handling (consistent, safe, no leakage)
- [x] Documentation (drf-spectacular OpenAPI + Swagger/ReDoc + README + `.env.example`)
- [x] Testing foundations (pytest-django + factory_boy + 21 passing tests incl. security)
- [x] Admin (Unfold, Deep Teal, audit/outbox/user/org registered, secret ADMIN_URL via env)
- [x] Deploy files (EC2/Nginx/Gunicorn/worker/beat/SSL/deploy/rollback) for staging
- [x] Verification pass (check, migration check, collectstatic, tests, HTTP smoke) — all green

## 11. Confirmation: no existing feature or functionality lost or broken
Confirmed. `git status --short src/` is clean — the frontend was not touched, rewritten, or
reconfigured. The backend is additive (new `backend/` tree). The API is built to conform to the
existing frontend contract; the frontend remains fully functional on its mock adapter and will
switch to the real API by changing one function (`resolveRequest`) in M1.

---

**M0 is verified and complete. Ready to proceed to M1 on approval.**
