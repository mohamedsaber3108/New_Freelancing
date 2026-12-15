"""
WhatsApp channel (Spec 07 task 8) over the WhatsApp Cloud API.

Only the four event types below may use WhatsApp, and only for users who opted in (the
`whatsapp` flag on that category in their notification preferences) and gave a number. The
message is an approved template only, never free text, because that is what Meta allows outside
a 24 hour customer window. The template names are the ones to submit to Meta for approval; see
docs/notifications.md for the names and the variables each one takes.

Off by default (WHATSAPP_ENABLED). When on it needs WHATSAPP_ACCESS_TOKEN and
WHATSAPP_PHONE_NUMBER_ID from the environment. Nothing here was run against a Meta account:
the request follows Meta's public Cloud API reference for `POST /{phone-number-id}/messages`
with `type: template`, and the tests use a fake HTTP call. Confirm with docs/notifications.md
steps before enabling.

Return values are (status, detail) for the delivery row: sent, skipped (switched off, no number,
no consent) or failed. A transient failure (network, 429, 5xx) raises WhatsAppRetry so the engine
retries; a permanent one (a 4xx such as a bad number or an unapproved template) is recorded as
failed and is not retried.
"""

from __future__ import annotations

import logging
import re

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)

# notification type -> template name to register with Meta
TEMPLATES = {
    "payment.received": "usam_payment_received",
    "milestone.submitted": "usam_milestone_submitted",
    "dispute.updated": "usam_dispute_update",
    "security.alert": "usam_security_alert",
}

E164 = re.compile(r"^\+[1-9][0-9]{7,14}$")


class WhatsAppRetry(RuntimeError):
    """A failure that may pass on its own. The engine retries the delivery."""


def eligible(notification_type: str) -> bool:
    return notification_type in TEMPLATES


def valid_number(number: str) -> bool:
    return bool(E164.match(number or ""))


def build_payload(number: str, template: str, language: str, title: str) -> dict:
    """The request body. The template takes one body variable: the notification title."""
    return {
        "messaging_product": "whatsapp",
        "to": number.lstrip("+"),
        "type": "template",
        "template": {
            "name": template,
            "language": {"code": "ar" if language == "ar" else "en"},
            "components": [
                {"type": "body", "parameters": [{"type": "text", "text": (title or "")[:200]}]}
            ],
        },
    }


def send(user, notification) -> tuple[str, str]:
    """Send the template for this notification. Returns (status, detail)."""
    if not settings.WHATSAPP_ENABLED:
        return "skipped", "WhatsApp is switched off (WHATSAPP_ENABLED)."
    token = getattr(settings, "WHATSAPP_ACCESS_TOKEN", "")
    phone_id = getattr(settings, "WHATSAPP_PHONE_NUMBER_ID", "")
    if not token or not phone_id:
        return (
            "skipped",
            "WhatsApp is on but WHATSAPP_ACCESS_TOKEN or WHATSAPP_PHONE_NUMBER_ID is missing.",
        )
    template = TEMPLATES.get(notification.type)
    if template is None:
        return "skipped", "This event type does not use WhatsApp."
    return _post(user, template, notification.title)


def _number_of(user) -> str:
    pref = getattr(user, "notification_preference", None)
    return getattr(pref, "whatsapp_number", "") if pref else ""


def _post(user, template: str, text: str) -> tuple[str, str]:
    """The one HTTP call, shared by account alerts and lifecycle messages. The caller has already
    checked the switch, the keys, the template and consent."""
    token = settings.WHATSAPP_ACCESS_TOKEN
    phone_id = settings.WHATSAPP_PHONE_NUMBER_ID
    number = _number_of(user)
    if not valid_number(number):
        return "skipped", "No valid WhatsApp number on file."
    url = f"{settings.WHATSAPP_API_BASE}/{settings.WHATSAPP_API_VERSION}/{phone_id}/messages"
    body = build_payload(number, template, getattr(user, "locale", "en"), text)
    try:
        resp = httpx.post(
            url,
            json=body,
            headers={"Authorization": f"Bearer {token}"},
            timeout=settings.WHATSAPP_TIMEOUT_SECONDS,
        )
    except httpx.HTTPError as exc:
        raise WhatsAppRetry(f"WhatsApp request failed: {type(exc).__name__}") from exc
    if resp.status_code == 429 or resp.status_code >= 500:
        raise WhatsAppRetry(f"WhatsApp answered {resp.status_code}")
    if resp.status_code >= 400:
        logger.warning("whatsapp refused a message: HTTP %s", resp.status_code)
        return "failed", f"WhatsApp refused the message (HTTP {resp.status_code})."
    return "sent", "Template message accepted by the WhatsApp Cloud API."


def send_marketing(user, template: str, text: str) -> tuple[str, str]:
    """A lifecycle (marketing) message on an approved template (spec 15 req 5).

    Stricter than account alerts: it needs LIFECYCLE_WHATSAPP_ENABLED on top of WHATSAPP_ENABLED,
    the user's own marketing opt-in for WhatsApp (not suppressed), a valid number, and a template
    name that Meta approved for marketing. Same return values as `send`."""
    if not (settings.WHATSAPP_ENABLED and settings.LIFECYCLE_WHATSAPP_ENABLED):
        return "skipped", "WhatsApp lifecycle messages are switched off."
    if not settings.WHATSAPP_ACCESS_TOKEN or not settings.WHATSAPP_PHONE_NUMBER_ID:
        return "skipped", "WHATSAPP_ACCESS_TOKEN or WHATSAPP_PHONE_NUMBER_ID is missing."
    if not template:
        return "skipped", "The rule has no approved template name."
    if not marketing_consent(user):
        return "skipped", "The user has not opted in to WhatsApp marketing."
    return _post(user, template, text)


def marketing_consent(user) -> bool:
    from apps.legal.models import MarketingPreference

    pref = MarketingPreference.objects.filter(user=user).first()
    return bool(pref and pref.whatsapp and not pref.suppressed)
