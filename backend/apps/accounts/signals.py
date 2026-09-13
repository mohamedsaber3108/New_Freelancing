"""Account signals — emit domain events on identity lifecycle changes."""

from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User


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
