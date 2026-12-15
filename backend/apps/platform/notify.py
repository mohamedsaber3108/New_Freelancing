"""
Notification engine (Spec 07 requirement 4).

    notify(user, "payment.received", entity_id, {"title": ..., "body": ..., "category": "payments"})

writes a PlatformNotification (the in-app channel, always on) and an outbox event. The
`notify.fan_out` engine then sends it on the other channels the user chose: WebSocket push,
email (at once, or held for the daily or weekly digest) and WhatsApp (stub). Engines retry, so
every channel is recorded in NotificationDelivery with a unique (notification, channel) row
and never sends twice.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.core.mail import EmailMultiAlternatives
from django.db import IntegrityError, transaction
from django.template.loader import select_template
from django.utils import timezone

from apps.core.events import emit
from apps.engine.breaker import CircuitBreaker
from apps.engine.registry import register

from . import projections as pj
from . import whatsapp
from .models import (
    EmailSuppression,
    NotificationDelivery,
    NotificationPreference,
    PlatformNotification,
)

logger = logging.getLogger("usam")

UNSUB_SALT = "notify.unsubscribe"
MARKETING = "marketing"  # unsubscribe category of lifecycle e-mail: withdraws the marketing opt-in
# Security mail is never held for a digest and has no unsubscribe link.
ALWAYS_IMMEDIATE = {"security"}
_DEFAULT_CHANNELS = {"email": True, "push": True, "inApp": True, "whatsapp": False}
_STRINGS = {
    "en": {"digest_subject": "Your USAM digest", "dir": "ltr"},
    "ar": {"digest_subject": "ملخصك على USAM", "dir": "rtl"},
}


# ── create ──────────────────────────────────────────────────────────────────────
def notify(user, type: str, entity: str, data: dict | None = None) -> PlatformNotification | None:
    """Create one notification unless the same (user, type, entity) exists inside the window.

    shortcut: the duplicate check is a read then a write, so two requests in the same instant
    can both pass. The cost is one extra in-app row; a unique window key would need a column.
    """
    data = data or {}
    window = timezone.now() - timedelta(minutes=settings.NOTIFY_DEDUPE_WINDOW_MIN)
    entity = str(entity)[:64]
    with transaction.atomic():
        if PlatformNotification.objects.filter(
            user=user, type=type, entity=entity, created_at__gte=window
        ).exists():
            return None
        n = PlatformNotification.objects.create(
            user=user,
            type=type[:64],
            entity=entity,
            category=str(data.get("category", "system"))[:16],
            title=str(data.get("title", ""))[:255],
            body=str(data.get("body", ""))[:1000],
            important=bool(data.get("important", False)),
            data={k: v for k, v in data.items() if k not in ("title", "body", "category")},
        )
        NotificationDelivery.objects.create(
            notification=n, channel="in_app", status="sent", sent_at=timezone.now()
        )
        emit(
            "notification.created",
            "notification",
            str(n.uuid),
            {"notification_id": str(n.uuid), "user_id": str(user.uuid), "type": type},
        )
    return n


# ── preferences ─────────────────────────────────────────────────────────────────
def channel_prefs(user, category: str) -> dict:
    prefs = pj.notification_preferences(user)
    row = next((c for c in prefs["channels"] if c.get("category") == category), {})
    return {**_DEFAULT_CHANNELS, **{k: bool(v) for k, v in row.items() if k in _DEFAULT_CHANNELS}}


def digest_setting(user) -> str:
    return (
        NotificationPreference.objects.filter(user=user).values_list("digest", flat=True).first()
        or "daily"
    )


# ── unsubscribe ─────────────────────────────────────────────────────────────────
def unsubscribe_token(user, category: str) -> str:
    return signing.dumps({"u": str(user.uuid), "c": category}, salt=UNSUB_SALT)


def unsubscribe_url(user, category: str) -> str:
    base = settings.SITE_URL.rstrip("/")
    return f"{base}/api/v1/notifications/unsubscribe/{unsubscribe_token(user, category)}"


def apply_unsubscribe(token: str):
    """Turn email off for one category. Returns (user, category) or None for a bad token."""
    from django.contrib.auth import get_user_model

    try:
        data = signing.loads(token, salt=UNSUB_SALT)  # no max_age: old mail must keep working
    except signing.BadSignature:
        return None
    category = str(data.get("c", ""))
    user = get_user_model().objects.filter(uuid=data.get("u")).first()
    if user is None or category in ALWAYS_IMMEDIATE:
        return None
    if category == MARKETING:
        _withdraw_marketing_email(user)
        return user, category
    prefs = pj.notification_preferences(user)
    channels = [dict(c) for c in prefs["channels"]]
    if category == "all":  # the digest's link: stop every email except security
        for row in channels:
            if row.get("category") not in ALWAYS_IMMEDIATE:
                row["email"] = False
    else:
        row = next((c for c in channels if c.get("category") == category), None)
        if row is None:
            row = {"category": category, **_DEFAULT_CHANNELS}
            channels.append(row)
        row["email"] = False
    pj.save_notification_preferences(user, {"channels": channels})
    return user, category


def _withdraw_marketing_email(user) -> None:
    """The link in a lifecycle e-mail: withdraw the marketing e-mail opt-in (and so the consent)."""
    from apps.legal import services as legal
    from apps.legal.models import MarketingPreference

    pref = MarketingPreference.objects.filter(user=user).first()
    legal.save_marketing_preferences(
        user,
        email=False,
        sms=bool(pref and pref.sms),
        push=bool(pref and pref.push),
        partner=bool(pref and pref.partner),
        source="unsubscribe_link",
    )


# ── email ───────────────────────────────────────────────────────────────────────
def _lang(user) -> str:
    return "ar" if getattr(user, "locale", "en") == "ar" else "en"


def _suppressed(email: str) -> bool:
    return EmailSuppression.objects.filter(email__iexact=email).exists()


def _send_mail(user, subject: str, text: str, templates: list[str], context: dict, category: str):
    lang = _lang(user)
    ctx = {**context, "lang": lang, "dir": _STRINGS[lang]["dir"], "subject": subject}
    headers = {}
    if category not in ALWAYS_IMMEDIATE:
        url = unsubscribe_url(user, category)
        ctx["unsubscribe_url"] = url
        headers = {
            "List-Unsubscribe": f"<{url}>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
        }
    html = select_template([t.format(lang=lang) for t in templates]).render(ctx)
    msg = EmailMultiAlternatives(
        subject, text, settings.DEFAULT_FROM_EMAIL, [user.email], headers=headers
    )
    msg.attach_alternative(html, "text/html")
    CircuitBreaker("email").call(msg.send)  # open circuit: the fan-out engine retries later


def send_marketing_email(user, subject: str, body: str) -> bool:
    """One marketing (lifecycle) e-mail through the same sender as every other e-mail: the
    suppression list is honoured and the signed unsubscribe link and the List-Unsubscribe headers
    are added. The caller has already checked the marketing opt-in. Returns False when the
    address is missing or suppressed (nothing sent). A provider failure raises, so the caller can
    leave the message queued and try again."""
    if not user.email or _suppressed(user.email):
        return False
    _send_mail(
        user,
        subject,
        f"{body}\n\n{unsubscribe_url(user, MARKETING)}",
        ["emails/lifecycle.{lang}.html"],
        {"body": body},
        MARKETING,
    )
    return True


def _record(n: PlatformNotification, channel: str, status: str, detail: str = "") -> bool:
    """Create the delivery row once. Returns False when the channel was already handled."""
    try:
        with transaction.atomic():
            NotificationDelivery.objects.create(
                notification=n,
                channel=channel,
                status=status,
                detail=detail[:300],
                sent_at=timezone.now() if status == "sent" else None,
            )
        return True
    except IntegrityError:
        return False


def _fan_out_email(n: PlatformNotification, prefs: dict) -> str:
    user = n.user
    if n.category not in ALWAYS_IMMEDIATE and not prefs["email"]:
        return "off"
    if not user.email or _suppressed(user.email):
        _record(n, "email", "skipped", "address suppressed or missing")
        return "skipped"
    if n.category not in ALWAYS_IMMEDIATE and digest_setting(user) != "off":
        _record(n, "email_digest", "pending")
        return "digest"
    if NotificationDelivery.objects.filter(notification=n, channel="email").exists():
        return "already"
    _send_mail(
        user,
        n.title,
        n.body or n.title,
        [f"emails/{n.type}.{{lang}}.html", "emails/notification.{lang}.html"],
        {"notification": n},
        n.category,
    )
    _record(n, "email", "sent")
    return "sent"


def _fan_out_push(n: PlatformNotification) -> str:
    from apps.realtime.services import push_group, user_group

    if NotificationDelivery.objects.filter(notification=n, channel="push").exists():
        return "already"
    push_group(user_group(n.user), {"type": "notification", "notification": pj.notification(n)})
    _record(n, "push", "sent")
    return "sent"


@register(
    "notify.fan_out",
    queue="default",
    timeout_s=120,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p["event_id"],
)
def fan_out(payload: dict) -> dict:
    """Send one notification on the user's chosen channels. Raises on a transient failure so
    the engine retries; rows already written keep their channel from being sent twice."""
    n = (
        PlatformNotification.objects.select_related("user")
        .filter(uuid=payload["payload"]["notification_id"])
        .first()
    )
    if n is None:
        return {"skipped": "notification deleted"}
    prefs = channel_prefs(n.user, n.category)
    out = {}
    if prefs["push"]:
        out["push"] = _fan_out_push(n)
    out["email"] = _fan_out_email(n, prefs)
    if prefs["whatsapp"] and whatsapp.eligible(n.type):
        status, detail = whatsapp.send(n.user, n)
        _record(n, "whatsapp", status, detail)
        out["whatsapp"] = status
    return out


# ── digests ─────────────────────────────────────────────────────────────────────
@register(
    "notify.send_digests",
    queue="bulk",
    timeout_s=900,
    max_retries=1,
    budget="none",
    idem_key_fn=lambda p: p["run_key"],
)
def send_digests(payload: dict) -> dict:
    """Send one email per user with pending items. `frequency` is "daily" or "weekly".

    The daily run also flushes users whose digest is "off" (they chose immediate mail after
    their items were queued). Users with nothing pending get nothing.
    """
    frequency = payload.get("frequency", "daily")
    wanted = {"daily", "off"} if frequency == "daily" else {"weekly"}
    pending = (
        NotificationDelivery.objects.filter(channel="email_digest", status="pending")
        .select_related("notification__user")
        .order_by("notification__created_at")
    )
    by_user: dict = {}
    for d in pending:
        by_user.setdefault(d.notification.user_id, []).append(d)
    sent = skipped = 0
    for rows in by_user.values():
        user = rows[0].notification.user
        if digest_setting(user) not in wanted:
            continue
        if not user.email or _suppressed(user.email):
            for d in rows:
                _finish(d, "skipped", "address suppressed or missing")
            skipped += 1
            continue
        lang = _lang(user)
        items = [d.notification for d in rows]
        subject = _STRINGS[lang]["digest_subject"]
        text = "\n".join(f"- {i.title}" for i in items)
        _send_mail(user, subject, text, ["emails/digest.{lang}.html"], {"items": items}, "all")
        for d in rows:
            _finish(d, "sent", "")
        sent += 1
    return {"digests_sent": sent, "skipped": skipped}


def _finish(d: NotificationDelivery, status: str, detail: str) -> None:
    d.status, d.detail, d.sent_at = status, detail, timezone.now()
    d.save(update_fields=["status", "detail", "sent_at", "updated_at"])


# ── bounce and complaint webhooks (django-anymail) ───────────────────────────────
def on_email_event(sender, event, esp_name, **kwargs) -> None:
    """Stop emailing an address after a hard bounce, a complaint or a provider rejection."""
    if event.event_type not in ("bounced", "complained", "rejected") or not event.recipient:
        return
    reason = {"bounced": "bounced", "complained": "complained"}.get(event.event_type, "bounced")
    EmailSuppression.objects.get_or_create(
        email=event.recipient.lower(),
        defaults={"reason": reason, "detail": str(event.description or esp_name)[:300]},
    )
    logger.info("email address suppressed: %s via %s", reason, esp_name)
