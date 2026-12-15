"""
Settings for a LOCAL WebSocket load run only (scripts/loadtest/local_setup.py and docs/realtime.md).

One daphne process, a SQLite file, the in-memory channel layer and eager Celery. This is not the
staging stack (Redis layer, a Celery worker hop, Postgres), so numbers measured with it say
nothing about the staging target. Never use it on a server: it turns throttles off.
"""

import os
from datetime import timedelta

from .base import BASE_DIR
from .test import *  # noqa: F401,F403
from .test import REST_FRAMEWORK, SIMPLE_JWT

SECRET_KEY = "usam-loadtest-secret-key-0123456789-abcdefghijklmnopqrstuvwxyz"  # noqa: S105
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("LOADTEST_DB", str(BASE_DIR / "loadtest.sqlite3")),
        "OPTIONS": {"timeout": 30},
    }
}
SIMPLE_JWT = {**SIMPLE_JWT, "ACCESS_TOKEN_LIFETIME": timedelta(hours=2)}
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {
        **REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"],
        "thread_post": "1000000/min",
    },
}
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels.layers.InMemoryChannelLayer",
        "CONFIG": {"capacity": int(os.environ.get("LOADTEST_CHANNEL_CAPACITY", "100"))},
    }
}
# Quieter logs: one line per request would dominate the run.
LOGGING_CONFIG = None
