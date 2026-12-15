"""
WhatsApp channel (Spec 07 task 8). A flagged stub: no request is ever made.

Only the four event types below may use WhatsApp, and only for users who opted in (the
`whatsapp` flag on that category in their notification preferences). The template names are the
ones to submit to Meta for approval; see docs/notifications.md. When the Cloud API call is
written it goes in `send`, behind WHATSAPP_ENABLED, and must use an approved template only.
"""

from __future__ import annotations

from django.conf import settings

# notification type -> template name to register with Meta
TEMPLATES = {
    "payment.received": "usam_payment_received",
    "milestone.submitted": "usam_milestone_submitted",
    "dispute.updated": "usam_dispute_update",
    "security.alert": "usam_security_alert",
}


def eligible(notification_type: str) -> bool:
    return notification_type in TEMPLATES


def send(user, notification) -> tuple[str, str]:
    """Return (status, detail) for the delivery row. Never calls an external service yet."""
    if not settings.WHATSAPP_ENABLED:
        return "skipped", "WhatsApp is switched off (WHATSAPP_ENABLED)."
    return "skipped", "WhatsApp Cloud API sending is not implemented yet."
