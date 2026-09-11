# 18 — Backend Bootstrap Prompt (USAM-corrected)

This file reconciles `freelancing/promt-backend (3).md` with the USAM architecture. That prompt
is a **generic reusable Django MVP scaffold**; used as-is it would build the wrong product (see
`01` C-15–C-19). Below is the corrected, drop-in prompt to bootstrap the USAM backend, plus the
explicit list of what was changed and why.

---

## What I kept from the original prompt (correct)
Django 5 / DRF / Python 3.12 / Gunicorn · PostgreSQL 16 + Django ORM · **SimpleJWT** (access
15m, refresh 7d) · **django-allauth** (+ Google OAuth) · **django-filter** + OrderingFilter ·
`{success,data,message,errors}` envelope via custom renderer + custom exception handler ·
PageNumberPagination · **django-unfold** admin · `TimeStampedModel` + public UUID · soft delete ·
settings split (base/dev/prod/test) · requirements split · pytest-django + factory_boy ·
drf-spectacular (`/api/docs/`) · WhiteNoise · django-cors-headers · python-decouple · `.env.example`
· EC2/Nginx/Gunicorn/systemd/Certbot deploy files · "write complete files, secrets via env,
select_related/prefetch_related, pagination everywhere, correct status codes" coding rules.

## What I CHANGED and why (do not skip these)
1. **"MVP / build only what's necessary / no over-engineering" → REMOVED.** USAM is a
   production platform. Nothing that the specs require may be skipped as "not MVP."
2. **Single `[feature_app]` → the 14-domain modular monolith** (`04_DOMAIN_AND_ENGINE_MAP.md`).
3. **Unfold purple colors → USAM Deep Teal** (`#0A3836` family).
4. **"Add Celery/S3/events later" → Celery + Redis + transactional outbox + domain events are
   M0/M1 requirements.** Object storage and email start behind S3/SES-ready interfaces from day 1.
5. **ADDED (absent in original, required by specs):** multi-tenancy (tenant/org/workspace context
   + isolation), central RBAC/ABAC Policy Decision Engine, immutable double-entry financial
   ledger, engagement/financial state machines, idempotency-key store, append-only audit log,
   OpenSearch (search/vector), AI platform interfaces + registries + agent governance, Money as
   Decimal/minor-units, versioning of services/contracts/pricing/etc.
6. **Deployment:** the t2.micro/co-located-Postgres recipe = **staging/first deploy only**;
   production uses RDS + managed Redis + S3 + scaled web/worker/beat (`12`).

---

## THE CORRECTED PROMPT (copy/paste to build the backend)

> You are a Senior Django Platform Engineer building **USAM** — a **production-grade** (NOT MVP,
> NOT demo, NOT prototype) AI-powered Talent, Services, Solutions & Outcomes Platform. A complete
> USAM frontend already exists (TanStack Start + React 19) at the repo root; it is mock-driven and
> speaks the `{success,data,message,errors}` envelope with `{count,next,previous,results}`
> pagination and domain types in `src/types`. Your job is to build the Django backend it will
> connect to, to the production Definition of Done — never skip a capability because it "isn't
> MVP." Read `USAM_IMPLEMENTATION_PLAN/` (files 02, 04, 05, 06, 07, 08, 09, 10) as the source of
> truth and follow the M0–M9 roadmap in file 14.
>
> **Stack (mandatory):** Python 3.12, Django 5.x, DRF 3.15+, Gunicorn; PostgreSQL 16 (RDS in
> prod), Django ORM only; SimpleJWT (access 15m / refresh 7d) + django-allauth (email verify,
> password reset, Google OAuth); DRF throttling; django-cors-headers (env whitelist);
> drf-spectacular (`/api/docs/`, `/api/redoc/`); django-filter + OrderingFilter;
> PageNumberPagination; custom JSON envelope renderer + custom exception handler; Celery + Redis
> (broker/cache/locks) with Celery Beat; OpenSearch (search + vector); S3-compatible object
> storage behind django-storages (may start local, interface from day 1); email behind an
> interface (SMTP now, SES-ready); WhiteNoise for static; python-decouple for env; django-unfold
> admin **themed USAM Deep Teal `#0A3836`** (NOT purple), `ADMIN_URL` via env.
>
> **Structure:** `backend/config/settings/{base,development,production,test}.py`; `apps/core`
> (TimeStampedModel + public UUID, renderer, exception handler, pagination, tenant context,
> policy engine, outbox/inbox, audit, idempotency, Money value object); `apps/accounts`
> (identity/auth) **plus one app per USAM domain** — `organizations`, `authz`, `tenancy`,
> `providers`/`talent`/`skills`/`verification`, `services`/`solutions`/`outcomes`, `marketplace`,
> `discovery`/`matching`/`search`/`graphs`, `engagements`/`quotes`/`contracts`/`procurement`,
> `projects`/`execution`/`scheduling`/`collaboration`, `qa`/`trust`/`reputation`/`disputes`/`risk`,
> `finance`/`ledger`/`payments`/`payouts`/`billing`, `enterprise`/`vendors`/`talent_pools`,
> `growth`/`crm`/`onboarding`, `ai_platform`/`agents`/`dalel`, `notifications`/`comms`/`files`/
> `workflow`/`events`/`integrations`/`admin`/`moderation`/`compliance`/`config`/`audit`/`support`.
> Capability ≠ microservice: several engines can live in one app.
>
> **Non-negotiable invariants:** multi-tenant isolation enforced server-side (never trust client
> tenant IDs); every write routes through the central Policy Decision Engine (ALLOW/DENY/
> REQUIRE_APPROVAL/REQUIRE_STEP_UP); state changes are **commands** (never `PATCH {status}`) that
> mutate DB + write an outbox event in one transaction; consumers idempotent (inbox); money is
> Decimal/minor-units, ledger is immutable double-entry, corrections are compensating entries, no
> floats; idempotency keys on payments/payouts/refunds/webhooks; append-only audit for auth/
> financial/contract/admin/AI actions; historical facts versioned; secrets via env/vault, never
> in code/logs/events; `DEBUG=False`, `ALLOWED_HOSTS` and `CORS` from env in production.
>
> **Auth & user APIs (v1):** register/login/logout/token-refresh/password-reset(+confirm)/
> verify-email/resend-verification/Google OAuth; `GET/PATCH/DELETE /api/v1/users/me/`, avatar,
> change-password; `GET /api/v1/health/live|ready`. Then implement each domain's command +
> query APIs to satisfy the existing frontend `src/services/index.ts` (see contract map in `06`).
>
> **Admin:** django-unfold, register every model with Unfold `ModelAdmin` (list_display/filter/
> search), teal `UNFOLD["COLORS"]`, `ADMIN_URL` secret path via env — the admin must let the
> operator run the business without editing the DB (`09` §admin, `back1`).
>
> **Tests:** pytest-django + factory_boy. Mandatory coverage of financial invariants, state
> machines, authorization + tenant isolation (Tenant A ↛ Tenant B), idempotency, webhook
> security. See `13`.
>
> **Deploy:** produce `deploy/` (ec2-setup.sh, nginx.conf with SSL + security headers, gunicorn
> systemd unit, ssl-setup.sh, deploy.sh, rollback.sh) as the **staging / first-live** target;
> document that production uses RDS + managed Redis + S3 + separate web/worker/beat per `12`.
> `.env.example` documents every variable (Django, DB, Redis/Celery, allauth/Google, email,
> storage, OpenSearch, payment provider, AI provider, `ADMIN_URL`, `FRONTEND_URL`, CORS).
>
> **Process:** After each milestone (M0–M9 in file 14) produce a summary (files written, done,
> remaining, decisions needed) and run the milestone-scoped final-pass audit (`13`/`Phase 14`
> model). Do NOT declare "backend complete" without evidence (tests + invariants + contract).

---

## Env variables to add beyond the original `.env.example`
```
# Redis / Celery
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
# Search
OPENSEARCH_URL=http://localhost:9200
# Object storage (S3-ready; local for staging)
USE_S3=false
AWS_STORAGE_BUCKET_NAME=
AWS_S3_REGION=
# Payment provider (selected at deploy; interface exists now)
PAYMENT_PROVIDER=none            # none|stripe|paymob|fawry|paypal
PAYMENT_PROVIDER_SECRET=
PAYMENT_WEBHOOK_SECRET=
# AI provider (wired at M9; interface exists now)
AI_PROVIDER=none                 # none|openai|bedrock|anthropic
AI_PROVIDER_API_KEY=
# Multi-tenancy / security
DEFAULT_TENANT_STRATEGY=shared_db_tenant_id
JWT_ACCESS_MIN=15
JWT_REFRESH_DAYS=7
```

## One-line summary
The backend prompt is a good **skeleton recipe** but an **MVP in philosophy**. Adopt its
tooling, reject its scope limits, add the platform-grade layers (tenancy, policy, ledger, events,
search, AI governance), and theme it USAM. Then it becomes the correct M0/M1 bootstrap for the
production build described in the rest of this plan.
