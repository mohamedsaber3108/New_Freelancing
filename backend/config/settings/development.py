"""Development settings: DEBUG on, permissive hosts, console email, eager Celery."""

from .base import *  # noqa: F401,F403
from .base import REST_FRAMEWORK

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Looser throttles for local development.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {
        **REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"],
        "anon": "1000/min",
        "user": "10000/min",
        "ai_proposal": "1000/min",
        "thread_post": "300/min",
        "search": "1000/min",
    },
}

# drf-spectacular can serve the raw schema in dev.
SPECTACULAR_SETTINGS = {**globals().get("SPECTACULAR_SETTINGS", {}), "SERVE_INCLUDE_SCHEMA": True}
