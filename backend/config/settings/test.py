"""Test settings: fast, isolated, deterministic."""

from .base import *  # noqa: F401,F403

DEBUG = False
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
    "DEFAULT_THROTTLE_RATES": {**REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"], "search": "100000/min"},
}
