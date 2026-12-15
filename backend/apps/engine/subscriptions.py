"""
Subscriber map: outbox event type -> engines that consume it.

Each listed engine runs at least once per event and is made idempotent per subscriber by
`InboxEvent(event_id, consumer_name)` (see runner.execute). Every name must be a registered
engine; `validate()` checks that and is run by the test suite.

An event type with no entry is simply marked published (no consumer yet). Apps add their own
entries from `ready()` (growth, search) so this file does not need editing for them. Milestone
notifications are not listed here: they travel as `notification.created` events.
"""

from __future__ import annotations

from . import registry

SUBSCRIPTIONS: dict[str, list[str]] = {
    # Spec 07: chat events become WebSocket pushes; a new notification is fanned out per channel.
    "message.created": ["realtime.push"],
    "message.updated": ["realtime.push"],
    "message.deleted": ["realtime.push"],
    "message.read": ["realtime.push"],
    "call.recording_ready": ["calls.recap"],
    "timesheet.billing_requested": ["engagement.bill_timesheet"],
    "notification.created": ["notify.fan_out"],
}


def subscribers(event_type: str) -> list[str]:
    return list(SUBSCRIPTIONS.get(event_type, []))


def validate() -> list[str]:
    """Return the subscriber names that are not registered engines."""
    known = {s.name for s in registry.all_engines()}
    return sorted({n for names in SUBSCRIPTIONS.values() for n in names} - known)
