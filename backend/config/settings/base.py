"""
USAM — base settings shared across all environments.

This is the production platform foundation (M0), NOT an MVP scaffold. It wires the
foundations required by USAM_IMPLEMENTATION_PLAN: custom identity, the 14-domain app
layout, DRF with the frontend-compatible {success,data,message,errors} envelope,
SimpleJWT + allauth, drf-spectacular, django-filter, CORS, Unfold (Deep Teal), Celery
+ Redis, multi-tenancy/policy/audit/events foundations.
"""

from datetime import timedelta
from pathlib import Path

from corsheaders.defaults import default_headers as default_cors_headers
from decouple import Csv, config
from kombu import Queue

# backend/config/settings/base.py -> BASE_DIR = backend/
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# ── Core security ────────────────────────────────────────────────────────
SECRET_KEY = config("SECRET_KEY", default="insecure-dev-key-change-me")
DEBUG = config("DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="localhost,127.0.0.1", cast=Csv())

# Secret admin path (never /admin/ in production).
ADMIN_URL = config("ADMIN_URL", default="admin/")

AUTH_USER_MODEL = "accounts.User"

# ── Applications ─────────────────────────────────────────────────────────
# Unfold must precede django.contrib.admin.
DJANGO_APPS = [
    "unfold",
    "unfold.contrib.filters",
    "unfold.contrib.forms",
    "unfold.contrib.inlines",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
]

THIRD_PARTY_APPS = [
    "anymail",  # email via SES webhooks (Spec 07); inert unless EMAIL_BACKEND is an anymail one
    "channels",  # WebSocket transport (Spec 07); served by the `asgi` compose service
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "corsheaders",
    "drf_spectacular",
    "drf_spectacular_sidecar",
    # allauth
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "django_celery_beat",
    "waffle",  # runtime switches for the admin flags screen (Spec 12)
]

# USAM domain apps (14-domain modular monolith — foundations start at M0/M1;
# each app is fleshed out at its milestone). Only apps with real models/migrations
# are enabled now; the rest are created milestone-by-milestone to avoid empty apps.
LOCAL_APPS = [
    "apps.core",  # base models, Money, renderer, exceptions, tenancy, policy, audit, events
    "apps.engine",  # engine runtime: registry, EngineRun, breaker, dead-letter (Spec 03)
    "apps.accounts",  # identity / auth (custom User)
    "apps.organizations",  # organizations, workspaces, memberships, roles
    "apps.skills",  # skill ontology, industry & technology graphs (M2)
    "apps.talent",  # providers, talent profiles, availability/capacity, portfolio, proof (M2)
    "apps.marketplace",  # services, solutions, teams, experts, catalog (M3)
    "apps.discovery",  # discovery, solution router, explainable matching, search (M4)
    "apps.search",  # search index, hybrid retrieval, ranking, recruiter shortlist (Spec 04)
    "apps.finance",  # ledger, wallet, quote, contract, checkout, payments, invoices (M5)
    "apps.engagement",  # projects, milestones, deliverables, contracts, disputes, procurement (M6)
    "apps.trust",  # QA, acceptance, outcome verification, reputation, proof-of-work (M7)
    "apps.billing",  # payouts, subscriptions, retainers, coupons, dunning (M8)
    "apps.platform",  # shared layer + freelancer growth/CRM surfaces (M8)
    "apps.ai",  # AI layer: provider abstraction + reply/suggestion + refinement (M9)
    "apps.legal",  # legal/privacy/consent/data-governance (policy, consent, cookies, requests)
    "apps.staffapi",  # read-only staff API (no models)
    "apps.growth",  # referrals, server-side analytics, lifecycle rules, SEO feeds (Spec 15)
    "apps.realtime",  # WebSocket consumers, masking, missed-event sync (Spec 07)
    "apps.files",  # uploads, scan, signed downloads (Spec 07)
    "apps.buying",  # solution price-band estimates, consultation bookings, squads (Spec 11)
    "apps.helpcentre",  # help centre articles + homepage metrics (Spec 12)
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

SITE_ID = 1

# ── Middleware ───────────────────────────────────────────────────────────
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # USAM: attach request_id + correlation to every request/log line.
    "apps.core.middleware.RequestContextMiddleware",
    # USAM: 64 KB body limit on the views listed in apps/core/public_views.py.
    "apps.core.public_views.PublicBodyLimitMiddleware",
    # USAM: resolve tenant/workspace context from authenticated identity.
    "apps.core.middleware.TenantContextMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# ── Metrics (spec 13 task 4): off by default, see apps/core/metrics.py ───────────────────────
METRICS_ENABLED = config("METRICS_ENABLED", default=False, cast=bool)
METRICS_TOKEN = config("METRICS_TOKEN", default="")
if METRICS_ENABLED:
    INSTALLED_APPS = INSTALLED_APPS + ["django_prometheus"]
    MIDDLEWARE = (
        ["django_prometheus.middleware.PrometheusBeforeMiddleware"]
        + MIDDLEWARE
        + [
            "apps.core.telemetry.QueryCountMiddleware",
            "django_prometheus.middleware.PrometheusAfterMiddleware",
        ]
    )

# SLO targets (spec 13 req 3.4). Values from 00_ANALYSIS/06 section 5.1: API read and write
# availability 99.9% and read p95 under 250 ms. Change them here; the burn-rate alert and the
# dashboard read them from the `usam_slo_*` gauges, not from a number written in a file.
SLO_AVAILABILITY_TARGET = config("SLO_AVAILABILITY_TARGET", default=0.999, cast=float)
SLO_API_READ_P95_SECONDS = config("SLO_API_READ_P95_SECONDS", default=0.25, cast=float)

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ── Database (PostgreSQL via DATABASE_URL; SQLite dev fallback) ───────────
_database_url = config("DATABASE_URL", default="")
if _database_url:
    import dj_database_url

    DATABASES = {"default": dj_database_url.parse(_database_url, conn_max_age=600)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# pgbouncer in transaction mode (compose profile `pooling`, spec 13 task 7) cannot keep
# server-side cursors. Off by default; set DB_USE_PGBOUNCER=true together with the pgbouncer URL.
if config("DB_USE_PGBOUNCER", default=False, cast=bool):
    DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ── Password validation ──────────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ── i18n / tz ────────────────────────────────────────────────────────────
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ── Static / media ───────────────────────────────────────────────────────
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MEDIA_URL = "media/"
MEDIA_ROOT = config("MEDIA_ROOT", default=str(BASE_DIR / "media"))
MAX_UPLOAD_SIZE_MB = config("MAX_UPLOAD_SIZE_MB", default=20, cast=int)

# ── DRF ──────────────────────────────────────────────────────────────────
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    # USAM: every response wrapped in {success,data,message,errors} (frontend contract).
    "DEFAULT_RENDERER_CLASSES": ("apps.core.renderers.EnvelopeJSONRenderer",),
    # USAM: every error also uses the envelope + stable machine codes.
    "EXCEPTION_HANDLER": "apps.core.exceptions.envelope_exception_handler",
    # USAM: pagination shape {count,next,previous,results} (frontend contract).
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.EnvelopePageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.OrderingFilter",
        "rest_framework.filters.SearchFilter",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    # Trusted reverse proxies in front of Django. 0 = ignore X-Forwarded-For, key throttles on
    # REMOTE_ADDR (a client cannot spoof it). Set to the real proxy count in deploy.
    "NUM_PROXIES": config("NUM_PROXIES", default=0, cast=int),
    "DEFAULT_THROTTLE_RATES": {
        "anon": config("THROTTLE_ANON", default="30/min"),
        "user": "1000/min",
        # T5 stricter per-endpoint scopes (owner may change; see plan DECISIONS).
        "auth_login": config("THROTTLE_AUTH_LOGIN", default="10/min"),
        "auth_register": config("THROTTLE_AUTH_REGISTER", default="5/min"),
        "auth_reset": config("THROTTLE_AUTH_RESET", default="5/min"),
        "payment": config("THROTTLE_PAYMENT", default="20/min"),
        "mfa_enrol": config("THROTTLE_MFA_ENROL", default="5/min"),
        "staff_read": config("THROTTLE_STAFF_READ", default="120/min"),
        "staff_write": config("THROTTLE_STAFF_WRITE", default="30/min"),
        "ai_proposal": "20/min",
        "ai_run": "30/min",
        # The THROTTLE_SEARCH / THREAD_POST / PROPOSAL_WRITE env names exist for STAGING load
        # runs only (docs/perf/RUNBOOK.md). Production keeps these defaults.
        "thread_post": config("THROTTLE_THREAD_POST", default="30/min"),
        "file_upload": "60/min",
        "calls": "30/min",
        "calls_webhook": "300/min",
        # Discovery search (each request scans rows in Python).
        "search": config("THROTTLE_SEARCH", default="30/min"),
        "proposal_write": config("THROTTLE_PROPOSAL_WRITE", default="30/min"),
        "contract_write": "60/min",
        "skilltest_start": "10/hour",
        "dispute_open": "10/hour",
        "portfolio_import": "20/min",
    },
}

# ── Contracts and proposals (Spec 08) ────────────────────────────────────
PROPOSAL_EXPIRY_DAYS = config("PROPOSAL_EXPIRY_DAYS", default=14, cast=int)
# The clause library ships as placeholder text (LEGAL_REVIEW_REQUIRED). Signing is refused while
# any clause is unapproved, unless an operator sets this on. Keep it off in production.
CONTRACT_ALLOW_UNREVIEWED_SIGNING = config(
    "CONTRACT_ALLOW_UNREVIEWED_SIGNING", default=False, cast=bool
)

# ── Trust, reputation and disputes (Spec 09) ─────────────────────────────
# A dispute decision that moves money for a milestone of at least this amount needs a second
# staff member to approve it. 0 = every decision (the safer reading of the spec).
DISPUTE_CHECKER_MIN_AMOUNT = config("DISPUTE_CHECKER_MIN_AMOUNT", default="0")
# Identity checks: only "manual" (a staff decision) exists. No paid provider is wired in.
KYC_PROVIDER = config("KYC_PROVIDER", default="manual")
# A fraud risk score at the hold level stops payouts until staff clear it.
FRAUD_PAYOUT_HOLD_ENABLED = config("FRAUD_PAYOUT_HOLD_ENABLED", default=True, cast=bool)

# ── Login lockout + step-up (T5) ─────────────────────────────────────────
AUTH_LOCKOUT_FAILURES = config("AUTH_LOCKOUT_FAILURES", default=5, cast=int)
AUTH_LOCKOUT_WINDOW_MIN = config("AUTH_LOCKOUT_WINDOW_MIN", default=15, cast=int)
# How long a password re-auth ("step-up") stays valid for money-moving actions.
STEP_UP_TTL_SECONDS = config("STEP_UP_TTL_SECONDS", default=300, cast=int)

# ── Staff MFA (T5b) ──────────────────────────────────────────────────────
# OFF by default so nobody is locked out. Staff enrol first (/api/v1/auth/mfa/enrol/*), then
# set STAFF_MFA_REQUIRED=true. Applies to is_staff / is_superuser on the JWT login, Google
# sign-in and the Django admin login.
STAFF_MFA_REQUIRED = config("STAFF_MFA_REQUIRED", default=False, cast=bool)
STAFF_MFA_ISSUER = config("STAFF_MFA_ISSUER", default="USAM")
# Fernet key (urlsafe base64, 32 bytes) that encrypts TOTP secrets at rest. Outside DEBUG/test
# there is NO fallback: without it MFA fails closed (startup check + error on use).
MFA_ENCRYPTION_KEY = config("MFA_ENCRYPTION_KEY", default="")
# Dev/test only: derive the key from SECRET_KEY when MFA_ENCRYPTION_KEY is empty.
MFA_ALLOW_KEY_FALLBACK = DEBUG
# Out-of-band first-enrolment code (issued by a superuser) and the step-up freshness window.
MFA_ENROL_CODE_TTL_MIN = config("MFA_ENROL_CODE_TTL_MIN", default=30, cast=int)

# ── SimpleJWT ────────────────────────────────────────────────────────────
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=config("JWT_ACCESS_MIN", default=15, cast=int)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=config("JWT_REFRESH_DAYS", default=7, cast=int)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# ── allauth ──────────────────────────────────────────────────────────────
AUTHENTICATION_BACKENDS = [
    "apps.accounts.backends.LockoutModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]
ACCOUNT_USER_MODEL_USERNAME_FIELD = None  # custom User has no `username`; avoids a 500 on bad login
# allauth 65.23 reads only LOGIN_METHODS and SIGNUP_FIELDS (the old *_REQUIRED keys are deprecated).
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]
ACCOUNT_EMAIL_VERIFICATION = "optional"  # M0: optional; M1 enforces per policy
ACCOUNT_UNIQUE_EMAIL = True
SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "APP": {
            "client_id": config("GOOGLE_CLIENT_ID", default=""),
            "secret": config("GOOGLE_CLIENT_SECRET", default=""),
            "key": "",
        },
        "SCOPE": ["profile", "email"],
    }
}

# ── drf-spectacular ──────────────────────────────────────────────────────
SPECTACULAR_SETTINGS = {
    "TITLE": "USAM API",
    "DESCRIPTION": "AI-powered Talent, Services, Solutions & Outcomes Platform — API v1.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
    "COMPONENT_SPLIT_REQUEST": True,
}

# ── CORS ─────────────────────────────────────────────────────────────────
CORS_ALLOWED_ORIGINS = config("CORS_ALLOWED_ORIGINS", default="http://localhost:3000", cast=Csv())
CORS_ALLOW_CREDENTIALS = True
# Browsers send the step-up proof (T5) in this header on a cross-origin call; the
# django-cors-headers default list lacks it, so the preflight would reject refund execution.
CORS_ALLOW_HEADERS = (*default_cors_headers, "x-step-up-token")
# The UI reads Retry-After on a 429 lockout ("try again in N minutes").
CORS_EXPOSE_HEADERS = ["Retry-After"]

# ── Cache / Celery / Redis ───────────────────────────────────────────────
REDIS_URL = config("REDIS_URL", default="redis://localhost:6379/0")
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",  # dev default; Redis in prod
        "LOCATION": "usam-locmem",
    }
}
CELERY_BROKER_URL = config("CELERY_BROKER_URL", default="redis://localhost:6379/1")
CELERY_RESULT_BACKEND = config("CELERY_RESULT_BACKEND", default="redis://localhost:6379/2")
CELERY_TASK_ALWAYS_EAGER = config("CELERY_TASK_ALWAYS_EAGER", default=True, cast=bool)
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_TASK_TIME_LIMIT = 300
# Four queues, each served by its own worker service in docker-compose.yml.
CELERY_TASK_DEFAULT_QUEUE = "default"
CELERY_TASK_QUEUES = tuple(Queue(q) for q in ("critical", "default", "ai", "bulk"))
# Engine tasks pick their queue per engine (apps.engine.registry); these routes cover the
# plain tasks. Payment and escrow work only ever runs on `critical`.
CELERY_TASK_ROUTES = {
    "usam.billing.*": {"queue": "critical"},
    "usam.finance.*": {"queue": "critical"},
    "usam.ai.*": {"queue": "ai"},
    "usam.search.*": {"queue": "bulk"},
    "usam.privacy.*": {"queue": "bulk"},
    "usam.notify.*": {"queue": "bulk"},
    "usam.core.*": {"queue": "default"},
    "usam.engine.*": {"queue": "default"},
}
CELERY_BROKER_TRANSPORT_OPTIONS = {"visibility_timeout": 3600}
CELERY_WORKER_PREFETCH_MULTIPLIER = config("CELERY_PREFETCH_MULTIPLIER", default=4, cast=int)
# Rate limit for the `ai` queue's engine task (per worker process, Celery semantics).
CELERY_TASK_ANNOTATIONS = {
    "usam.engine.run_ai": {"rate_limit": config("AI_QUEUE_RATE_LIMIT", default="30/m")}
}
# Periodic jobs live in the database (django-celery-beat), so staff can view and pause them in
# Django admin. Defaults are seeded by apps/engine migration 0002. Times are Africa/Cairo.
CELERY_TIMEZONE = "Africa/Cairo"
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"

# ── Observability ────────────────────────────────────────────────────────────
# Commit sha reported by /health/ (set GIT_SHA at deploy time).
GIT_SHA = config("GIT_SHA", default="unknown")
# Public domain for the TLS expiry check (empty = check disabled).
PUBLIC_DOMAIN = config("PUBLIC_DOMAIN", default="")
# Seconds to cache anonymous public catalog list GETs (0 = off). Saves invalidate instantly.
CATALOG_CACHE_TTL = config("CATALOG_CACHE_TTL", default=60, cast=int)

# ── Search and matching (Spec 04) ───────────────────────────────────────────
# Every flag is OFF by default: with none set, search behaves exactly as before.
# Rollout: SEARCH_INDEXING_ENABLED -> `manage.py reindex_search` -> SEARCH_USE_INDEX.
SEARCH_INDEXING_ENABLED = config("SEARCH_INDEXING_ENABLED", default=False, cast=bool)
SEARCH_USE_INDEX = config("SEARCH_USE_INDEX", default=False, cast=bool)
SEARCH_AB_ENABLED = config("SEARCH_AB_ENABLED", default=False, cast=bool)
SEARCH_LOG_EVENTS = config("SEARCH_LOG_EVENTS", default=False, cast=bool)
SEARCH_EMBEDDINGS_ENABLED = config("SEARCH_EMBEDDINGS_ENABLED", default=False, cast=bool)
# Seconds to cache indexed facet counts per filter hash (0 = off). An index change drops them.
SEARCH_FACET_CACHE_SECONDS = config("SEARCH_FACET_CACHE_SECONDS", default=60, cast=int)
# Dotted path to an encoder class (see apps/search/embeddings.py). Empty = vector search is skipped.
SEARCH_EMBEDDING_ENCODER = config("SEARCH_EMBEDDING_ENCODER", default="")
SEARCH_EMBEDDING_MODEL_PATH = config("SEARCH_EMBEDDING_MODEL_PATH", default="")
# Recruiter shortlist (match.shortlist): SLA, invites sent, confirmations that end it early.
MATCH_SLA_HOURS = config("MATCH_SLA_HOURS", default=6, cast=int)
# Shortlist deadline when a contract sold with a replacement guarantee ends (Spec 08 req 8.3).
# Default taken, owner may change: shorter than the normal SLA above.
REPLACEMENT_GUARANTEE_SLA_HOURS = config("REPLACEMENT_GUARANTEE_SLA_HOURS", default=2, cast=int)
MATCH_INVITE_COUNT = config("MATCH_INVITE_COUNT", default=8, cast=int)
MATCH_CONFIRMED_TARGET = config("MATCH_CONFIRMED_TARGET", default=5, cast=int)

# ── Client and business experience (Spec 11) ────────────────────────────────
# How long an anonymous discovery session (and the text typed into it) is kept if nobody
# registers to claim it. After this the purge deletes it.
DISCOVERY_ANON_RETENTION_HOURS = config("DISCOVERY_ANON_RETENTION_HOURS", default=72, cast=int)
# Estimates needed before a price band is shown from real catalog data. Below it: no range.
PRICE_BAND_MIN_SAMPLE = config("PRICE_BAND_MIN_SAMPLE", default=3, cast=int)

# ── Currency ─────────────────────────────────────────────────────────────────
# Canonical base / default reporting currency. EGP per the USAM financial spec. This is the
# default for NEW money fields and the reporting currency; it does NOT convert historical
# transactions (their original transaction currency is preserved).
BASE_CURRENCY = config("BASE_CURRENCY", default="EGP")
SUPPORTED_CURRENCIES = config("SUPPORTED_CURRENCIES", default="EGP,SAR,AED,USD,EUR", cast=Csv())

# ── Payments ─────────────────────────────────────────────────────────────────
# Default = mock gateway: no external key, fully offline + testable. Set PAYMENT_GATEWAY=stripe
# + STRIPE_SECRET_KEY (+ STRIPE_WEBHOOK_SECRET) to enable real Stripe payments.
PAYMENT_GATEWAY = config("PAYMENT_GATEWAY", default="mock")
STRIPE_SECRET_KEY = config("STRIPE_SECRET_KEY", default="")
STRIPE_WEBHOOK_SECRET = config("STRIPE_WEBHOOK_SECRET", default="")
# Dev and tests only. Never set this in production: it makes the webhook trust unsigned bodies.
STRIPE_WEBHOOK_ALLOW_UNSIGNED = config("STRIPE_WEBHOOK_ALLOW_UNSIGNED", default=False, cast=bool)

# Paymob (Egypt). Off unless PAYMENT_GATEWAY=paymob. Secrets come from the environment only.
# PAYMOB_INTEGRATION_IDS maps a method to its Paymob integration id: "card:123,wallet:456".
PAYMOB_BASE_URL = config("PAYMOB_BASE_URL", default="https://accept.paymob.com")
PAYMOB_SECRET_KEY = config("PAYMOB_SECRET_KEY", default="")
PAYMOB_PUBLIC_KEY = config("PAYMOB_PUBLIC_KEY", default="")
PAYMOB_HMAC_SECRET = config("PAYMOB_HMAC_SECRET", default="")
PAYMOB_API_KEY = config("PAYMOB_API_KEY", default="")  # only for the transaction inquiry call
PAYMOB_INTEGRATION_IDS = config("PAYMOB_INTEGRATION_IDS", default="")
PAYMOB_TIMEOUT_SECONDS = config("PAYMOB_TIMEOUT_SECONDS", default=10, cast=int)
# Currencies the Paymob account can take. EGP only until Paymob confirms USD for the account
# (spec 06 req 1.4). A payment in another currency is refused before any call is made.
PAYMOB_CURRENCIES = [
    c.strip().upper() for c in config("PAYMOB_CURRENCIES", default="EGP").split(",") if c.strip()
]
# MPGS, Mastercard Gateway of Bank of Alexandria (spec 06). Off unless PAYMENT_GATEWAY=mpgs.
# Credentials come from the environment only. The host is bank specific (Alex Bank onboarding pack).
MPGS_MERCHANT_ID = config("MPGS_MERCHANT_ID", default="")
MPGS_API_PASSWORD = config("MPGS_API_PASSWORD", default="")
MPGS_NOTIFICATION_SECRET = config("MPGS_NOTIFICATION_SECRET", default="")
MPGS_GATEWAY_HOST = config("MPGS_GATEWAY_HOST", default="")  # host name only, no scheme
MPGS_API_VERSION = config("MPGS_API_VERSION", default="100")
# PURCHASE = authorise and capture in one step. AUTHORIZE = capture later with MpgsGateway.capture.
MPGS_INTERACTION_OPERATION = config("MPGS_INTERACTION_OPERATION", default="PURCHASE")
MPGS_MERCHANT_NAME = config("MPGS_MERCHANT_NAME", default="USAM")  # shown on the hosted page
MPGS_TIMEOUT_SECONDS = config("MPGS_TIMEOUT_SECONDS", default=10, cast=int)
# An intent with no captured order at the gateway after this long is failed by the poller. Set it
# at or above the merchant's hosted-checkout session lifetime, so a late payment cannot arrive.
MPGS_ABANDON_AFTER_MINUTES = config("MPGS_ABANDON_AFTER_MINUTES", default=60, cast=int)
MPGS_CURRENCIES = [
    c.strip().upper() for c in config("MPGS_CURRENCIES", default="EGP").split(",") if c.strip()
]
# Public origin Paymob redirects the buyer to and calls back (HTTPS in production).
PAYMENT_RETURN_URL = config("PAYMENT_RETURN_URL", default="")
PAYMENT_NOTIFICATION_URL = config("PAYMENT_NOTIFICATION_URL", default="")
# Weekly payout batches need a second person (checker) to approve before a bank file is exported.
# Off keeps the earlier behaviour (the weekly job pays every eligible balance at once).
PAYOUT_REQUIRE_APPROVAL = config("PAYOUT_REQUIRE_APPROVAL", default=False, cast=bool)

# ── AI layer (M9) ──────────────────────────────────────────────────────────
# Default = deterministic provider: no external key required, fully offline + testable.
# Set AI_PROVIDER=llm AND AI_API_KEY=... to enable a real LLM (falls back to deterministic).
AI_PROVIDER = config("AI_PROVIDER", default="deterministic")
AI_API_KEY = config("AI_API_KEY", default="")
AI_BASE_URL = config("AI_BASE_URL", default="https://api.openai.com/v1")  # OpenAI-compatible
AI_MODEL = config("AI_MODEL", default="gpt-4o-mini")
AI_TIMEOUT_SECONDS = config("AI_TIMEOUT_SECONDS", default=12, cast=int)
# AI gateway (Spec 05). Every Dalel engine is seeded deterministic and OFF: a model is called only
# after staff set an AIEngineConfig row (adapter, model, enabled) and an AIPricing row for it.
ANTHROPIC_API_KEY = config("ANTHROPIC_API_KEY", default="")  # env only, never in code
# Send the daily progress digest through the provider batch API (cheaper, up to 24 h).
# Off by default: the digest then runs one job per project, as before.
AI_DIGEST_USE_BATCH = config("AI_DIGEST_USE_BATCH", default=False, cast=bool)
# USD budgets; calls over a limit get the deterministic answer ("budget_exceeded").
AI_BUDGETS_USD = {
    "user_daily": config("AI_BUDGET_USER_DAILY_USD", default=0.5, cast=float),
    "org_monthly": config("AI_BUDGET_ORG_MONTHLY_USD", default=25.0, cast=float),
    "engine_daily": config("AI_BUDGET_ENGINE_DAILY_USD", default=10.0, cast=float),
    "global_monthly": config("AI_BUDGET_GLOBAL_MONTHLY_USD", default=300.0, cast=float),
}
# Forward call metadata (never raw text) to Langfuse. Needs the `langfuse` package; off by default.
LANGFUSE_ENABLED = config("LANGFUSE_ENABLED", default=False, cast=bool)

# ── Email ────────────────────────────────────────────────────────────────
EMAIL_BACKEND = config("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = config("EMAIL_HOST", default="")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="noreply@usam.local")

# ── USAM platform config (foundations) ───────────────────────────────────
FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:3000")
DEFAULT_TENANT_STRATEGY = config("DEFAULT_TENANT_STRATEGY", default="shared_db_tenant_id")
PAYMENT_PROVIDER = config("PAYMENT_PROVIDER", default="none")
# SV-01: a new or resubmitted service waits for staff approval before it is public.
# Default "approve first" for everyone; set False only after the owner decides otherwise.
SERVICE_APPROVAL_REQUIRED = config("SERVICE_APPROVAL_REQUIRED", default=True, cast=bool)
# SV-01: review time target. Staff queue shows reviewDueAt = submitted + this many hours.
SERVICE_REVIEW_TARGET_HOURS = config("SERVICE_REVIEW_TARGET_HOURS", default=48, cast=int)

# ── Real-time (Spec 07) ──────────────────────────────────────────────────
# Channel layer. Empty URL = in-process layer (dev, tests, one process). Set REALTIME_REDIS_URL
# (compose uses Redis DB 3: DB 2 is already the Celery result backend) so the web workers,
# Celery workers and the asgi service share one layer.
REALTIME_REDIS_URL = config("REALTIME_REDIS_URL", default="")
if REALTIME_REDIS_URL:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {"hosts": [REALTIME_REDIS_URL], "capacity": 1000, "expiry": 30},
        }
    }
else:
    CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
# A socket that has not sent a valid `auth` message this many seconds after connecting is closed.
REALTIME_AUTH_TIMEOUT_S = config("REALTIME_AUTH_TIMEOUT_S", default=10, cast=int)
# Seconds a socket trusts its last "still a member" answer before asking the database again.
# 0 = ask for every delivery (a removed member stops at once). See docs/realtime.md load run.
REALTIME_MEMBER_RECHECK_S = config("REALTIME_MEMBER_RECHECK_S", default=0, cast=int)
# Presence: a conversation with more members than this gets a snapshot on subscribe but no
# per-join / per-leave events (caps the fan-out per group). Counters expire after the TTL.
REALTIME_PRESENCE_FANOUT_MAX = config("REALTIME_PRESENCE_FANOUT_MAX", default=50, cast=int)
REALTIME_PRESENCE_TTL_S = config("REALTIME_PRESENCE_TTL_S", default=600, cast=int)
# Edits are allowed this long after sending (Spec 07 req 2.1).
MESSAGE_EDIT_WINDOW_MIN = config("MESSAGE_EDIT_WINDOW_MIN", default=15, cast=int)

# ── Notifications (Spec 07) ──────────────────────────────────────────────
# Same (user, type, entity) inside this window is one notification, not many.
NOTIFY_DEDUPE_WINDOW_MIN = config("NOTIFY_DEDUPE_WINDOW_MIN", default=10, cast=int)
# A new chat message also creates a notification (off: only the live unread count changes).
MESSAGE_NOTIFICATIONS_ENABLED = config("MESSAGE_NOTIFICATIONS_ENABLED", default=False, cast=bool)
# Email goes through django-anymail only when EMAIL_BACKEND names an anymail backend, for
# example anymail.backends.amazon_ses.EmailBackend. The default stays the console backend.
ANYMAIL = {
    "WEBHOOK_SECRET": config("ANYMAIL_WEBHOOK_SECRET", default=""),
    "AMAZON_SES_CLIENT_PARAMS": {"region_name": config("AWS_SES_REGION", default="eu-west-1")},
}
# Signed unsubscribe links; the public path to build them on.
SITE_URL = config("SITE_URL", default=FRONTEND_URL)
# WhatsApp Cloud API channel (template messages). No HTTP call is made while this is off.
# Keys come from the environment only (see docs/notifications.md).
WHATSAPP_ENABLED = config("WHATSAPP_ENABLED", default=False, cast=bool)
WHATSAPP_ACCESS_TOKEN = config("WHATSAPP_ACCESS_TOKEN", default="")
WHATSAPP_PHONE_NUMBER_ID = config("WHATSAPP_PHONE_NUMBER_ID", default="")
WHATSAPP_API_BASE = config("WHATSAPP_API_BASE", default="https://graph.facebook.com")
WHATSAPP_API_VERSION = config("WHATSAPP_API_VERSION", default="v21.0")
WHATSAPP_TIMEOUT_SECONDS = config("WHATSAPP_TIMEOUT_SECONDS", default=10, cast=int)
# Lifecycle (marketing) messages on WhatsApp, spec 15 req 5. A second switch on top of
# WHATSAPP_ENABLED, off by default: marketing needs the user's opt-in and Meta-approved templates.
LIFECYCLE_WHATSAPP_ENABLED = config("LIFECYCLE_WHATSAPP_ENABLED", default=False, cast=bool)

# ── Calls (Spec 07 task 11) ──────────────────────────────────────────────
# Video calls through LiveKit. Off by default. The keys come from the environment only. With the
# switch on but no keys, the token endpoint answers 503 and issues nothing.
CALLS_ENABLED = config("CALLS_ENABLED", default=False, cast=bool)
LIVEKIT_URL = config("LIVEKIT_URL", default="")  # wss://… the client connects here
LIVEKIT_API_URL = config("LIVEKIT_API_URL", default="")  # https://… server API (egress)
LIVEKIT_API_KEY = config("LIVEKIT_API_KEY", default="")
LIVEKIT_API_SECRET = config("LIVEKIT_API_SECRET", default="")
CALL_TOKEN_TTL_SECONDS = config("CALL_TOKEN_TTL_SECONDS", default=600, cast=int)
CALL_MAX_MINUTES = config("CALL_MAX_MINUTES", default=240, cast=int)  # billing cap per call
# Recording needs an S3 bucket for LiveKit Egress to write to, with its own access keys.
CALL_RECORDING_BUCKET = config("CALL_RECORDING_BUCKET", default="")
CALL_RECORDING_REGION = config("CALL_RECORDING_REGION", default="eu-west-1")
CALL_RECORDING_ACCESS_KEY = config("CALL_RECORDING_ACCESS_KEY", default="")
CALL_RECORDING_SECRET = config("CALL_RECORDING_SECRET", default="")
# "" = no transcription provider: a recording waits with recap_status needs_transcript.
CALL_TRANSCRIPTION_PROVIDER = config("CALL_TRANSCRIPTION_PROVIDER", default="")

# ── Files (Spec 07) ──────────────────────────────────────────────────────
# "local" stores under MEDIA_ROOT/private; "s3" needs FILES_S3_BUCKET and AWS credentials.
FILES_BACKEND = config("FILES_BACKEND", default="local")
FILES_S3_BUCKET = config("FILES_S3_BUCKET", default="")
FILES_S3_REGION = config("FILES_S3_REGION", default="eu-west-1")
FILES_DOWNLOAD_TTL_S = config("FILES_DOWNLOAD_TTL_S", default=300, cast=int)
# Scan engine: "noop" (marks files clean after the MIME and extension checks) or a dotted path.
FILES_SCANNER = config("FILES_SCANNER", default="apps.files.scanning.NoopScanner")
# clamd endpoint, used only when FILES_SCANNER=apps.files.scanning.ClamScanner.
CLAMAV_HOST = config("CLAMAV_HOST", default="clamav")
CLAMAV_PORT = config("CLAMAV_PORT", default=3310, cast=int)
CLAMAV_TIMEOUT_S = config("CLAMAV_TIMEOUT_S", default=10, cast=int)

# ── Unfold admin theme — USAM Deep Teal (NOT purple) ─────────────────────
UNFOLD = {
    "SITE_TITLE": "USAM Admin",
    "SITE_HEADER": "USAM",
    "SITE_URL": "/",
    "SITE_ICON": None,
    "SHOW_HISTORY": True,
    "COLORS": {
        # Deep Teal system (#0A3836 anchor). RGB triplets per Unfold spec.
        "primary": {
            "50": "236 243 242",
            "100": "215 229 228",
            "200": "190 207 207",  # Soft Sage #BECFCF
            "300": "150 180 178",
            "400": "90 130 127",
            "500": "20 99 96",  # #146360
            "600": "14 74 71",  # #0E4A47
            "700": "10 56 54",  # #0A3836 Deep Teal
            "800": "8 45 43",
            "900": "6 34 33",
            "950": "4 22 21",
        },
    },
}

# ── Logging (structured JSON by default; LOG_FORMAT=verbose for readable dev output) ──
LOG_FORMAT = config("LOG_FORMAT", default="json")
# One access line per request (route, status, latency, hashed user id): docs/ops/log-shipping.md
ACCESS_LOG_ENABLED = config("ACCESS_LOG_ENABLED", default=True, cast=bool)
# Log shipping is off by default. Logs always go to stdout (a container collector reads that).
# Set LOG_FILE_PATH to also write the same JSON lines to a file for a file-tailing shipper.
LOG_FILE_PATH = config("LOG_FILE_PATH", default="")
_LOG_HANDLERS = ["console"] + (["file"] if LOG_FILE_PATH else [])
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"request_context": {"()": "apps.core.logging.RequestContextFilter"}},
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name} [{request_id}] {message}",
            "style": "{",
        },
        "json": {"()": "apps.core.logging.JsonFormatter"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": LOG_FORMAT if LOG_FORMAT in ("json", "verbose") else "json",
            "filters": ["request_context"],
        },
        **(
            {
                "file": {
                    # WatchedFileHandler reopens the file after logrotate moves it.
                    "class": "logging.handlers.WatchedFileHandler",
                    "filename": LOG_FILE_PATH,
                    "formatter": "json",
                    "filters": ["request_context"],
                }
            }
            if LOG_FILE_PATH
            else {}
        ),
    },
    "root": {"handlers": _LOG_HANDLERS, "level": "INFO"},
    "loggers": {
        "usam": {"handlers": _LOG_HANDLERS, "level": "INFO", "propagate": False},
        "django.request": {"handlers": _LOG_HANDLERS, "level": "ERROR", "propagate": False},
    },
}

# ── Growth, SEO and analytics (Spec 15) ──────────────────────────────────
# Public origin used in sitemaps, canonical links and structured data.
SITE_PUBLIC_URL = config("SITE_PUBLIC_URL", default="https://freelancing-platform.usamif.com")
# Referral programme: off until the owner sets the reward. Amount 0 never posts to the ledger.
REFERRALS_ENABLED = config("REFERRALS_ENABLED", default=False, cast=bool)
REFERRAL_REWARD_AMOUNT = config("REFERRAL_REWARD_AMOUNT", default="0")
REFERRAL_REWARD_CURRENCY = config("REFERRAL_REWARD_CURRENCY", default="USD")
REFERRAL_MAX_REWARDS_PER_REFERRER = config(
    "REFERRAL_MAX_REWARDS_PER_REFERRER", default=10, cast=int
)
REFERRAL_MAX_PER_IP_PER_DAY = config("REFERRAL_MAX_PER_IP_PER_DAY", default=3, cast=int)
REFERRAL_ATTACH_WINDOW_DAYS = config("REFERRAL_ATTACH_WINDOW_DAYS", default=7, cast=int)
# Programmatic landing pages are indexable only with at least this many visible providers.
SEO_MIN_PROVIDERS_FOR_LANDING = config("SEO_MIN_PROVIDERS_FOR_LANDING", default=3, cast=int)
SEO_SITEMAP_PAGE_SIZE = config("SEO_SITEMAP_PAGE_SIZE", default=45000, cast=int)
# Analytics forwarder. Off by default; no PostHog package is used (plain HTTPS call).
ANALYTICS_FORWARD_ENABLED = config("ANALYTICS_FORWARD_ENABLED", default=False, cast=bool)
POSTHOG_HOST = config("POSTHOG_HOST", default="")
POSTHOG_PROJECT_KEY = config("POSTHOG_PROJECT_KEY", default="")
# Lifecycle messaging: the scan runs hourly but each rule is off until staff enable it.
LIFECYCLE_SCAN_BATCH = config("LIFECYCLE_SCAN_BATCH", default=500, cast=int)

# ── Freelancer growth OS (Spec 10). Every switch is OFF (or unlimited) by default. ───────────────
# Opportunities feed over the Spec 04 index (needs SEARCH_INDEXING_ENABLED + reindex_search).
FREELANCER_FEED_USE_INDEX = config("FREELANCER_FEED_USE_INDEX", default=False, cast=bool)
# Saved-search alerts when a request opens.
FREELANCER_ALERTS_ENABLED = config("FREELANCER_ALERTS_ENABLED", default=False, cast=bool)
# Free proposals sent per calendar month (spec default 30, 0 = no limit). Enforced only while
# FREELANCER_PRO_ENABLED is on.
FREELANCER_FREE_PROPOSALS_PER_MONTH = config(
    "FREELANCER_FREE_PROPOSALS_PER_MONTH", default=30, cast=int
)
# Freelancer Pro. Prices are set by the owner in the database; none are seeded.
FREELANCER_PRO_ENABLED = config("FREELANCER_PRO_ENABLED", default=False, cast=bool)
# Share of non-top-3 slots reserved for qualified new talent, 0.0 to 0.5. 0 = off.
RANKING_EXPLORATION_SHARE = config("RANKING_EXPLORATION_SHARE", default=0.0, cast=float)
# Portfolio import fetches public pages server-side, so it is off until enabled.
PORTFOLIO_IMPORT_ENABLED = config("PORTFOLIO_IMPORT_ENABLED", default=False, cast=bool)
PORTFOLIO_IMPORT_EXTRA_HOSTS = config("PORTFOLIO_IMPORT_EXTRA_HOSTS", default="", cast=Csv())
# Pricing stats are hidden when fewer accepted proposals than this back them.
PRICE_STATS_MIN_SAMPLE = config("PRICE_STATS_MIN_SAMPLE", default=10, cast=int)
