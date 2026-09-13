"""Celery application for USAM (async jobs + Beat scheduler foundation)."""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("usam")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(bind=True, name="usam.debug.ping")
def debug_ping(self) -> str:
    """Health/demo task proving the Celery foundation works end-to-end."""
    return "pong"
