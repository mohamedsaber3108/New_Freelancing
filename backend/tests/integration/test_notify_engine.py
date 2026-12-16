"""Spec 07 tasks 7, 8: fan-out, dedupe, preferences, digests, unsubscribe, bounces, WhatsApp."""

from datetime import timedelta

import pytest
from anymail.signals import AnymailTrackingEvent, tracking
from django.core import mail
from django.urls import Resolver404, resolve
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.models import OutboxEvent
from apps.engine import dispatch, runner
from apps.engine.models import RunStatus
from apps.platform import notify
from apps.platform import projections as pj
from apps.platform.models import (
    EmailSuppression,
    NotificationDelivery,
    NotificationPreference,
    PlatformNotification,
)
from tests.factories import UserFactory

pytestmark = pytest.mark.integration


def make(user, type="payment.received", entity="o1", category="payments", **kw):
    n = notify.notify(
        user, type, entity, {"title": "Paid", "body": "EGP 500", "category": category, **kw}
    )
    return n


def deliver(n):
    ev = OutboxEvent.objects.filter(
        event_type="notification.created", aggregate_id=str(n.uuid)
    ).get()
    return runner.execute("notify.fan_out", dispatch.event_payload(ev))


def set_prefs(user, *, digest="daily", **row):
    pj.notification_preferences(user)
    channels = [dict(c) for c in NotificationPreference.objects.get(user=user).channels]
    for c in channels:
        if c["category"] == row.pop("category", "payments"):
            c.update(row)
    pj.save_notification_preferences(user, {"channels": channels, "digest": digest})


def test_notify_writes_in_app_row_event_and_delivery(db):
    u = UserFactory()
    n = make(u)
    assert n.type == "payment.received" and n.entity == "o1" and n.category == "payments"
    assert NotificationDelivery.objects.get(notification=n).channel == "in_app"
    assert OutboxEvent.objects.filter(event_type="notification.created").count() == 1


def test_same_user_type_entity_inside_the_window_is_one_notification(db, settings):
    u = UserFactory()
    assert make(u) is not None
    assert make(u) is None  # duplicate
    assert make(u, entity="o2") is not None  # other entity
    assert make(u, type="payment.failed") is not None  # other type
    assert make(UserFactory()) is not None  # other user
    PlatformNotification.objects.filter(user=u).update(
        created_at=timezone.now() - timedelta(minutes=settings.NOTIFY_DEDUPE_WINDOW_MIN + 1)
    )
    assert make(u) is not None  # window over: a new row for o1, so o1 twice and o2 once
    assert PlatformNotification.objects.filter(user=u, type="payment.received").count() == 3


def test_default_prefs_push_now_and_hold_email_for_the_digest(db):
    u = UserFactory()
    n = make(u)
    run = deliver(n)
    assert run.status == RunStatus.SUCCEEDED
    rows = {d.channel: d.status for d in NotificationDelivery.objects.filter(notification=n)}
    assert rows == {"in_app": "sent", "push": "sent", "email_digest": "pending"}
    assert mail.outbox == []


def test_immediate_email_has_unsubscribe_headers_and_link(db):
    u = UserFactory(email="lina@example.test")
    set_prefs(u, digest="off")
    deliver(make(u))
    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.to == ["lina@example.test"] and msg.subject == "Paid"
    url = msg.extra_headers["List-Unsubscribe"].strip("<>")
    assert "/notifications/unsubscribe/" in url
    assert msg.extra_headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert url in msg.alternatives[0][0]


def test_arabic_user_gets_the_arabic_rtl_template(db):
    u = UserFactory(locale="ar")
    set_prefs(u, digest="off")
    deliver(make(u))
    html = mail.outbox[0].alternatives[0][0]
    assert 'dir="rtl"' in html and 'lang="ar"' in html


def test_email_off_means_no_email_and_no_digest_row(db):
    u = UserFactory()
    set_prefs(u, digest="off", email=False)
    n = make(u)
    deliver(n)
    assert mail.outbox == []
    assert not NotificationDelivery.objects.filter(
        notification=n, channel__startswith="email"
    ).exists()


def test_push_off_sends_no_push(db):
    u = UserFactory()
    set_prefs(u, push=False)
    n = make(u)
    deliver(n)
    assert not NotificationDelivery.objects.filter(notification=n, channel="push").exists()


def test_security_mail_is_immediate_ignores_prefs_and_has_no_unsubscribe(db):
    u = UserFactory()
    set_prefs(u, category="security", email=False, digest="daily")
    deliver(make(u, type="security.alert", category="security"))
    assert len(mail.outbox) == 1
    assert "List-Unsubscribe" not in mail.outbox[0].extra_headers
    assert "unsubscribe" not in mail.outbox[0].alternatives[0][0].lower()


def test_retry_never_sends_twice(db):
    u = UserFactory()
    set_prefs(u, digest="off")
    n = make(u)
    ev = OutboxEvent.objects.get(event_type="notification.created")
    payload = dispatch.event_payload(ev)
    runner.execute("notify.fan_out", payload)
    notify.fan_out(payload)  # a second raw call, as after a crash before the run was recorded
    assert len(mail.outbox) == 1
    assert NotificationDelivery.objects.filter(notification=n, channel="email").count() == 1


def test_daily_digest_one_mail_per_user_skips_empty_and_is_not_repeated(db):
    a, b, empty = UserFactory(), UserFactory(), UserFactory()
    for entity in ("1", "2", "3"):
        deliver(make(a, entity=entity))
    deliver(make(b))
    set_prefs(empty)  # has a preference row but nothing pending
    out = notify.send_digests({"frequency": "daily"})
    assert out == {"digests_sent": 2, "skipped": 0}
    assert len(mail.outbox) == 2
    to_a = next(m for m in mail.outbox if m.to == [a.email])
    assert to_a.body.count("- Paid") == 3
    assert "List-Unsubscribe" in to_a.extra_headers
    assert notify.send_digests({"frequency": "daily"}) == {"digests_sent": 0, "skipped": 0}
    assert not NotificationDelivery.objects.filter(
        channel="email_digest", status="pending"
    ).exists()


def test_weekly_digest_only_for_weekly_users(db):
    daily, weekly = UserFactory(), UserFactory()
    set_prefs(weekly, digest="weekly")
    deliver(make(daily))
    deliver(make(weekly))
    assert notify.send_digests({"frequency": "daily"})["digests_sent"] == 1
    assert mail.outbox[0].to == [daily.email]
    assert notify.send_digests({"frequency": "weekly"})["digests_sent"] == 1
    assert mail.outbox[1].to == [weekly.email]


def test_digest_schedules_are_seeded_for_0800_cairo(db):
    from django_celery_beat.models import PeriodicTask

    daily = PeriodicTask.objects.get(name="usam-digest-daily")
    assert (daily.crontab.hour, daily.crontab.minute) == ("8", "0")
    assert (
        str(daily.crontab.timezone) == "Africa/Cairo" and daily.task == "usam.notify.send_digests"
    )
    assert PeriodicTask.objects.get(name="usam-digest-weekly").crontab.day_of_week == "0"


def test_digest_task_runs_through_the_engine(db):
    from apps.engine.models import EngineRun
    from apps.platform.tasks import send_digests

    send_digests.apply(kwargs={"frequency": "daily"})
    assert EngineRun.objects.filter(engine="notify.send_digests").exists()


# ── unsubscribe ─────────────────────────────────────────────────────────────────
def test_unsubscribe_get_changes_nothing_post_turns_the_category_off(db):
    u = UserFactory()
    url = f"/api/v1/notifications/unsubscribe/{notify.unsubscribe_token(u, 'payments')}"
    api = APIClient()
    r = api.get(url)
    assert r.status_code == 200 and b"<form" in r.content
    assert notify.channel_prefs(u, "payments")["email"] is True
    assert api.post(url).status_code == 200
    assert notify.channel_prefs(u, "payments")["email"] is False
    assert notify.channel_prefs(u, "projects")["email"] is True  # only that category


def test_unsubscribe_page_in_arabic(db):
    u = UserFactory()
    r = APIClient().get(
        f"/api/v1/notifications/unsubscribe/{notify.unsubscribe_token(u, 'projects')}?lang=ar"
    )
    assert 'dir="rtl"' in r.content.decode() and "نعم" in r.content.decode()


def test_unsubscribe_bad_tokens_and_security_are_refused(db):
    u = UserFactory()
    api = APIClient()
    assert b"not valid" in api.post("/api/v1/notifications/unsubscribe/garbage").content
    sec = f"/api/v1/notifications/unsubscribe/{notify.unsubscribe_token(u, 'security')}"
    assert b"not valid" in api.post(sec).content
    assert notify.channel_prefs(u, "security")["email"] is True


def test_unsubscribe_all_keeps_security(db):
    u = UserFactory()
    APIClient().post(f"/api/v1/notifications/unsubscribe/{notify.unsubscribe_token(u, 'all')}")
    assert notify.channel_prefs(u, "payments")["email"] is False
    assert notify.channel_prefs(u, "security")["email"] is True


# ── bounces and complaints ──────────────────────────────────────────────────────
@pytest.mark.parametrize("kind, reason", [("bounced", "bounced"), ("complained", "complained")])
def test_bounce_or_complaint_suppresses_the_address(db, kind, reason):
    u = UserFactory(email="gone@example.test")
    event = AnymailTrackingEvent(event_type=kind, recipient="Gone@Example.test", description="x")
    tracking.send(sender=object, event=event, esp_name="Amazon SES")
    assert EmailSuppression.objects.get().email == "gone@example.test"
    assert EmailSuppression.objects.get().reason == reason
    set_prefs(u, digest="off")
    n = make(u)
    deliver(n)
    assert mail.outbox == []
    assert NotificationDelivery.objects.get(notification=n, channel="email").status == "skipped"


def test_delivered_event_does_not_suppress(db):
    event = AnymailTrackingEvent(event_type="delivered", recipient="ok@example.test")
    tracking.send(sender=object, event=event, esp_name="Amazon SES")
    assert not EmailSuppression.objects.exists()


def test_webhook_route_does_not_exist_without_a_secret(db):
    with pytest.raises(Resolver404):
        resolve("/api/v1/webhooks/email/anymail/amazon_ses/tracking/")


# ── WhatsApp stub ───────────────────────────────────────────────────────────────
def test_whatsapp_is_opt_in_event_limited_and_never_calls_out(db, monkeypatch):
    import socket

    def no_network(*a, **k):
        raise AssertionError("WhatsApp stub made a network call")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    opted, plain = UserFactory(), UserFactory()
    set_prefs(opted, whatsapp=True)
    n1 = make(opted)  # payment.received: eligible
    n2 = make(opted, type="message.new", category="messages")  # not eligible
    n3 = make(plain)  # eligible but no opt-in
    for n in (n1, n2, n3):
        deliver(n)
    row = NotificationDelivery.objects.get(notification=n1, channel="whatsapp")
    assert row.status == "skipped" and "WHATSAPP_ENABLED" in row.detail
    assert (
        not NotificationDelivery.objects.filter(channel="whatsapp")
        .exclude(notification=n1)
        .exists()
    )


def test_whatsapp_template_list_matches_the_docs():
    from pathlib import Path

    from apps.platform import whatsapp

    docs = (Path(__file__).resolve().parents[3] / "docs" / "notifications.md").read_text()
    assert all(name in docs for name in whatsapp.TEMPLATES.values())


# ── message notifications flag ──────────────────────────────────────────────────
def test_message_notifications_are_off_by_default_and_on_with_the_flag(db, settings):
    from apps.platform import messaging
    from apps.platform.models import Conversation

    a, b = UserFactory(), UserFactory()
    c = Conversation.objects.create(title="T")
    c.members.set([a, b])
    messaging.post(c, a, "one")
    assert not PlatformNotification.objects.exists()
    settings.MESSAGE_NOTIFICATIONS_ENABLED = True
    messaging.post(c, a, "two")
    messaging.post(c, a, "three")  # deduped inside the window
    n = PlatformNotification.objects.get()
    assert n.user == b and n.type == "message.new" and n.category == "messages"
