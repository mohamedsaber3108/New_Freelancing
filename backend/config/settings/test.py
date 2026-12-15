"""Test settings: fast, isolated, deterministic."""

from .base import *  # noqa: F401,F403

DEBUG = False
MFA_ALLOW_KEY_FALLBACK = True  # tests only; production never falls back to SECRET_KEY
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]

# Deterministic, sufficiently long signing key for tests (avoids weak-key warnings).
SECRET_KEY = "usam-test-secret-key-0123456789-abcdefghijklmnopqrstuvwxyz"  # noqa: S105

# In-memory SQLite for speed and isolation.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Fast password hashing in tests.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Plain static storage: rendering admin pages needs no collectstatic manifest.
STORAGES = {
    **STORAGES,  # noqa: F405
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# Celery runs synchronously in tests.
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# No real emails in tests.
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Disable throttling noise in tests.
from .base import REST_FRAMEWORK  # noqa: E402

REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_CLASSES": (),
    # Scoped throttles stay on the views; rates are huge so unrelated tests never hit them.
    "DEFAULT_THROTTLE_RATES": {
        **REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"],
        "auth_login": "100000/min",
        "auth_register": "100000/min",
        "auth_reset": "100000/min",
        "payment": "100000/min",
        "mfa_enrol": "100000/min",
        "search": "100000/min",
        "ai_run": "100000/min",
    },
}

# Catalog cache off by default in tests (transactional rollbacks fire no signals).
CATALOG_CACHE_TTL = 0
# Facet cache off by default in tests; its own tests turn it on.
SEARCH_FACET_CACHE_SECONDS = 0
