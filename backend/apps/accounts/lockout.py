"""
Login lockout (T5, S-03): N failed sign-ins for one email inside a sliding window lock that
email out of every password entrance (JWT login API, Django admin login, step-up).

State lives in the existing `LoginEvent` table (no new table, no migration, shared by all
processes). A locked attempt is recorded as result="blocked" and never counts as a failure,
so the lock ends by itself once the failures age out of the window.

Google sign-in has no password, so it is not a password entrance (see plan/PLAN.md T5 notes).
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.core import audit

from .models import LoginEvent

logger = logging.getLogger("usam.security")


def _window_start():
    return timezone.now() - timedelta(minutes=settings.AUTH_LOCKOUT_WINDOW_MIN)


def _recent_failures(email: str) -> int:
    events = LoginEvent.objects.filter(email__iexact=email, created_at__gte=_window_start())
    last_ok = events.filter(result="success").order_by("-created_at").first()
    if last_ok is not None:
        events = events.filter(created_at__gt=last_ok.created_at)
    return events.filter(result="failed").count()


def is_locked(email: str) -> bool:
    if not email:
        return False
    return _recent_failures(email) >= settings.AUTH_LOCKOUT_FAILURES


def record_event(request, email: str, user, result: str) -> None:
    """Write a LoginEvent; raise the alert when this failure reaches the threshold."""
    try:
        LoginEvent.objects.create(
            user=user,
            email=email or "",
            result=result,
            device=request.META.get("HTTP_USER_AGENT", "")[:255] if request else "",
            ip=request.META.get("REMOTE_ADDR") if request else None,
        )
    except Exception:  # noqa: BLE001 - history must never break auth
        return
    if result == "failed" and email and _recent_failures(email) == settings.AUTH_LOCKOUT_FAILURES:
        logger.warning(
            "auth.lockout email=%s failures=%s window_min=%s",
            email,
            settings.AUTH_LOCKOUT_FAILURES,
            settings.AUTH_LOCKOUT_WINDOW_MIN,
        )
        audit.record(
            "auth.login.locked",
            resource_type="user",
            resource_id=str(user.uuid) if user is not None else "",
            reason=f"{settings.AUTH_LOCKOUT_FAILURES} failed sign-ins in "
            f"{settings.AUTH_LOCKOUT_WINDOW_MIN} min",
            ip=request.META.get("REMOTE_ADDR") if request else None,
        )
