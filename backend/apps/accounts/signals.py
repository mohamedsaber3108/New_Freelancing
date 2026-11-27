"""Account signals — emit domain events on identity lifecycle changes."""

from __future__ import annotations

from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.db.models.signals import post_save
from django.dispatch import receiver

from . import lockout
from .models import User


@receiver(user_login_failed)
def on_login_failed(sender, credentials=None, request=None, **kwargs):
    """Django-admin / `authenticate()` failures feed the same lockout counter as the API."""
    email = (credentials or {}).get("username") or (credentials or {}).get("email") or ""
    result = "blocked" if lockout.is_locked(email) else "failed"
    lockout.record_event(request, email, None, result)


@receiver(user_logged_in)
def on_login_ok(sender, request=None, user=None, **kwargs):
    # Only `django.contrib.auth.login()` (admin) sends this; the JWT API records its own.
    lockout.record_event(request, getattr(user, "email", ""), user, "success")


@receiver(post_save, sender=User)
def on_user_created(sender, instance: User, created: bool, **kwargs):
    if not created:
        return
    # Emit within the surrounding request/transaction context.
    try:
        from apps.core.events import emit

        emit(
            event_type="identity.user.created",
            aggregate_type="user",
            aggregate_id=str(instance.uuid),
            payload={"email": instance.email, "role": instance.role},
        )
    except Exception:  # noqa: BLE001 - never block user creation on event emission
        pass
