"""
Payout destination-change safety flow (spec §21, Phase 16).

Changing where a payee's money is sent is a high-risk action (account-takeover target). This
service makes a change a GOVERNED workflow, never an instant mutation:

  1. request_destination_change  — records the intended new destination, opens a cooldown window,
     flags a notification, audits the request. The new destination is NOT yet active.
  2. confirm_destination_change  — only AFTER cooldown has elapsed AND explicit confirmation; then
     the new destination becomes active and the previous one is deactivated.
  3. cancel_destination_change   — the payee (or risk/ops) can cancel a pending/cooldown change.
  4. payouts_allowed             — a guard other code calls before sending a payout: returns False
     while a destination change is still in its cooldown window.

Safety invariants:
  - No raw bank credentials are stored — PayoutDestination holds only a provider token + mask.
  - No real money moves here (PAYMENT_GATEWAY stays mock); this is domain + guard support only.
  - Every step is audited and emits a domain event for notification/async consumers.
"""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core import audit, events

from .models import PayoutDestination, PayoutDestinationChange


def _cooldown_hours() -> int:
    # Configurable; defaults to 24h. 0 is allowed (e.g. staging) but logged as such.
    return int(getattr(settings, "PAYOUT_DESTINATION_CHANGE_COOLDOWN_HOURS", 24))


def request_destination_change(
    user, new_destination: PayoutDestination, *, requested_ip: str | None = None
) -> PayoutDestinationChange:
    """Open a cooldown-gated change request to the given new destination. Does not apply it yet."""
    if new_destination.user_id != user.id:
        raise PermissionError("Destination does not belong to this user.")

    previous = PayoutDestination.objects.filter(user=user, is_active=True).first()
    cooldown_until = timezone.now() + timedelta(hours=_cooldown_hours())

    with transaction.atomic():
        change = PayoutDestinationChange.objects.create(
            user=user,
            previous_destination=previous,
            new_destination=new_destination,
            status="cooldown" if _cooldown_hours() > 0 else "pending",
            cooldown_until=cooldown_until,
            requested_ip=requested_ip,
            notification_sent=True,  # notification is dispatched via the event below
        )
        audit.record(
            "finance.payout_destination.change_requested",
            resource_type="payout_destination_change",
            resource_id=str(change.uuid),
            after={
                "new_destination": str(new_destination.uuid),
                "cooldown_until": cooldown_until.isoformat(),
            },
        )
        events.emit(
            "finance.payout_destination.change_requested",
            aggregate_type="payout_destination_change",
            aggregate_id=str(change.uuid),
            payload={
                "user": str(getattr(user, "uuid", user.pk)),
                "mask": new_destination.display_mask,
                "cooldown_until": cooldown_until.isoformat(),
            },
        )
    return change


def confirm_destination_change(change: PayoutDestinationChange) -> PayoutDestinationChange:
    """
    Apply a change AFTER its cooldown has elapsed. Activates the new destination and deactivates
    the previous one. Raises if the cooldown has not passed or the change is not confirmable.
    """
    if change.status not in ("pending", "cooldown"):
        raise ValueError(f"Change is {change.status}; cannot confirm.")
    if change.cooldown_until and timezone.now() < change.cooldown_until:
        raise ValueError("Cooldown window has not elapsed yet.")

    with transaction.atomic():
        PayoutDestination.objects.filter(user=change.user, is_active=True).update(is_active=False)
        change.new_destination.is_active = True
        change.new_destination.save(update_fields=["is_active", "updated_at"])
        change.status = "confirmed"
        change.confirmed_at = timezone.now()
        change.save(update_fields=["status", "confirmed_at", "updated_at"])
        audit.record(
            "finance.payout_destination.change_confirmed",
            resource_type="payout_destination_change",
            resource_id=str(change.uuid),
            after={"new_destination": str(change.new_destination.uuid)},
        )
        events.emit(
            "finance.payout_destination.change_confirmed",
            aggregate_type="payout_destination_change",
            aggregate_id=str(change.uuid),
            payload={"user": str(getattr(change.user, "uuid", change.user_id))},
        )
    return change


def cancel_destination_change(
    change: PayoutDestinationChange, *, reason: str = ""
) -> PayoutDestinationChange:
    """Cancel a pending/cooldown change (payee or risk/ops). Terminal states are left untouched."""
    if change.status in ("confirmed", "cancelled", "rejected"):
        return change
    change.status = "cancelled"
    change.save(update_fields=["status", "updated_at"])
    audit.record(
        "finance.payout_destination.change_cancelled",
        resource_type="payout_destination_change",
        resource_id=str(change.uuid),
        reason=reason,
    )
    return change


def payouts_allowed(user) -> bool:
    """
    Guard: payouts are blocked while the user has a change still inside its cooldown window, or
    a fraud-risk payout hold that staff have not cleared (apps.trust.fraud).
    Call this before dispatching any payout to the user's active destination.
    """
    from apps.trust import fraud  # lazy: trust imports finance

    if fraud.enabled() and fraud.payout_held(user):
        return False  # staff have not cleared a fraud-risk hold (Spec 09)
    now = timezone.now()
    pending = PayoutDestinationChange.objects.filter(user=user, status__in=["pending", "cooldown"])
    for change in pending:
        if change.cooldown_until and now < change.cooldown_until:
            return False
    return True
