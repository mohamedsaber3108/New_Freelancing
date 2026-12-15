"""
Support tickets: SLA timers and the staff actions on them (Spec 12, task 9).

Targets (hours) come from `settings.SUPPORT_SLA_HOURS`, `{priority: (first_response, resolution)}`.
Due times are stored when the ticket opens, so changing the table later does not move the clock of
tickets that are already open. Priority changes by staff do move them (see `set_priority`).

SLA state of a ticket, from the stored times and the current time:
  met        the step is done on time (first reply sent, or ticket resolved/closed, before due)
  breached   due time passed and the step is not done (or was done late)
  due_soon   less than 25 % of the allowed time is left
  ok         more than 25 % left
There is no pause clock: shortcut, a ticket waiting for the customer still counts against us.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from django.conf import settings
from django.utils import timezone

PRIORITIES = ("low", "normal", "high", "urgent")
OPEN_STATUSES = ("open", "pending")
STATUSES = ("open", "pending", "resolved", "closed")
DEFAULT_SLA_HOURS = {
    "urgent": (1, 4),
    "high": (4, 24),
    "normal": (24, 72),
    "low": (72, 168),
}


def sla_hours(priority: str) -> tuple[int, int]:
    table = getattr(settings, "SUPPORT_SLA_HOURS", None) or DEFAULT_SLA_HOURS
    return table.get(priority) or table.get("normal") or DEFAULT_SLA_HOURS["normal"]


def clean_priority(value) -> str:
    return value if value in PRIORITIES else "normal"


def due_times(priority: str, start: datetime) -> tuple[datetime, datetime]:
    first, resolve = sla_hours(priority)
    return start + timedelta(hours=first), start + timedelta(hours=resolve)


def _state(start, due, done_at, now) -> str:
    if done_at is not None:
        return "met" if done_at <= due else "breached"
    if now >= due:
        return "breached"
    return "due_soon" if (due - now) < (due - start) * 0.25 else "ok"


def sla_state(ticket, now=None) -> dict:
    """{firstResponse, resolution} states plus the due times (ISO) for the inbox."""
    now = now or timezone.now()
    if ticket.first_response_due_at is None or ticket.resolution_due_at is None:
        return {"firstResponse": None, "resolution": None, "firstResponseDueAt": None,
                "resolutionDueAt": None}  # fmt: skip
    return {
        "firstResponse": _state(
            ticket.created_at, ticket.first_response_due_at, ticket.first_response_at, now
        ),
        "resolution": _state(ticket.created_at, ticket.resolution_due_at, ticket.resolved_at, now),
        "firstResponseDueAt": ticket.first_response_due_at.isoformat(),
        "resolutionDueAt": ticket.resolution_due_at.isoformat(),
    }


def stamp_due(ticket) -> None:
    """Set the due times for a new ticket (call before save)."""
    start = ticket.created_at or timezone.now()
    ticket.first_response_due_at, ticket.resolution_due_at = due_times(ticket.priority, start)


def reply(ticket, body: str, now=None) -> dict:
    """Add a staff reply the customer can read. The first one stops the first-response clock."""
    now = now or timezone.now()
    msgs = list(ticket.messages or [])
    entry = {
        "id": f"m{len(msgs) + 1}",
        "author": "USAM Support",  # staff e-mail addresses are not shown to customers
        "authorRole": "staff",
        "at": now.isoformat(),
        "body": body,
    }
    msgs.append(entry)
    ticket.messages = msgs
    if ticket.first_response_at is None:
        ticket.first_response_at = now
    return entry


def set_status(ticket, status: str, now=None) -> None:
    now = now or timezone.now()
    ticket.status = status
    if status in ("resolved", "closed"):
        ticket.resolved_at = ticket.resolved_at or now
    else:
        ticket.resolved_at = None  # reopened: the resolution clock counts again


def set_priority(ticket, priority: str) -> None:
    ticket.priority = priority
    ticket.first_response_due_at, ticket.resolution_due_at = due_times(priority, ticket.created_at)
