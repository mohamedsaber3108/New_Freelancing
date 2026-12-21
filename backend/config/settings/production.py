"""Production settings: DEBUG off, Redis cache, secure cookies, hardened headers."""

import os

import sentry_sdk
from decouple import config

from .base import *  # noqa: F401,F403
from .base import REDIS_URL

DEBUG = False

# Fail fast if a real secret / hosts are not provided in production.
if config("SECRET_KEY", default="insecure-dev-key-change-me") == "insecure-dev-key-change-me":
    raise RuntimeError("SECRET_KEY must be set to a real value in production.")

# Staff MFA needs its own key for TOTP secrets, so rotating SECRET_KEY cannot lock staff out.
MFA_ALLOW_KEY_FALLBACK = False  # never derive the MFA key from SECRET_KEY in production
if STAFF_MFA_REQUIRED and not MFA_ENCRYPTION_KEY:  # noqa: F405
    raise RuntimeError("MFA_ENCRYPTION_KEY must be set when STAFF_MFA_REQUIRED is on.")

# A real payment gateway needs a webhook secret, and unsigned webhooks are never allowed here.
if PAYMENT_GATEWAY == "paymob":  # noqa: F405
    _missing = [
        n
        for n in ("PAYMOB_SECRET_KEY", "PAYMOB_PUBLIC_KEY", "PAYMOB_HMAC_SECRET")
        if not globals().get(n)
    ]
    if _missing or not PAYMOB_INTEGRATION_IDS:  # noqa: F405
        raise RuntimeError(
            "PAYMENT_GATEWAY=paymob needs PAYMOB_SECRET_KEY, PAYMOB_PUBLIC_KEY, "
            "PAYMOB_HMAC_SECRET and PAYMOB_INTEGRATION_IDS."
        )
elif PAYMENT_GATEWAY == "mpgs":  # noqa: F405
    _missing = [
        n
        for n in (
            "MPGS_MERCHANT_ID",
            "MPGS_API_PASSWORD",
            "MPGS_NOTIFICATION_SECRET",
            "MPGS_GATEWAY_HOST",
            "MPGS_API_VERSION",
        )
        if not globals().get(n)
    ]
    if _missing:
        raise RuntimeError("PAYMENT_GATEWAY=mpgs needs " + ", ".join(_missing) + ".")
    if MPGS_INTERACTION_OPERATION not in ("PURCHASE", "AUTHORIZE"):  # noqa: F405
        raise RuntimeError("MPGS_INTERACTION_OPERATION must be PURCHASE or AUTHORIZE.")
elif PAYMENT_GATEWAY != "mock" and not STRIPE_WEBHOOK_SECRET:  # noqa: F405
    raise RuntimeError("STRIPE_WEBHOOK_SECRET must be set when PAYMENT_GATEWAY is not mock.")
if STRIPE_WEBHOOK_ALLOW_UNSIGNED:  # noqa: F405
    raise RuntimeError("STRIPE_WEBHOOK_ALLOW_UNSIGNED must be off in production.")

# ── Redis cache in production ────────────────────────────────────────────
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    }
}
CELERY_TASK_ALWAYS_EAGER = config("CELERY_TASK_ALWAYS_EAGER", default=False, cast=bool)

# The in-process channel layer cannot reach other processes, so production always uses Redis:
# REALTIME_REDIS_URL if set (compose sets DB 3), else the cache Redis.
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [REALTIME_REDIS_URL or REDIS_URL],  # noqa: F405
            "capacity": 1000,
            "expiry": 30,
        },
    }
}

# ── Security hardening ───────────────────────────────────────────────────
SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=True, cast=bool)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# ── Error tracking ───────────────────────────────────────────────────────
_sentry_dsn = config("SENTRY_DSN", default="")
if _sentry_dsn:
    sentry_sdk.init(
        dsn=_sentry_dsn,
        traces_sample_rate=0.1,
        send_default_pii=False,
        environment=os.environ.get("USAM_ENV", "production"),
        release=os.environ.get("GIT_SHA") or None,  # spec 13 task 6: errors tied to a commit
    )
