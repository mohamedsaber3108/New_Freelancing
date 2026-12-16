"""Spec 15 task 7: lifecycle e-mail is sent through the Spec 07 notification layer, with the
signed unsubscribe link that withdraws the marketing opt-in. WhatsApp is off by default (its
own tests are in test_growth_whatsapp.py)."""

import re
from datetime import timedelta

import pytest
from django.core import mail
from django.test import Client
from django.utils import timezone

from apps.accounts.models import User
from apps.growth import lifecycle
from apps.growth.models import LifecycleMessage, LifecycleRule, MessageStatus
from apps.legal import services as legal
from apps.legal.models import MarketingPreference
from apps.platform import notify
from apps.platform.models import EmailSuppression
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _old(user, hours=100):
    User.objects.filter(pk=user.pk).update(
        date_joined=timezone.now() - timedelta(hours=hours), onboarding_complete=False
    )


def _email_rule(**kw):
    LifecycleRule.objects.all().delete()
    defaults = dict(
        key="mail1", trigger="profile_incomplete", delay_hours=24, channel="email", enabled=True,
        subject_en="Finish your profile", subject_ar="أكمل ملفك", body_en="You are nearly done.",
        body_ar="أنت على وشك الانتهاء.",
    )  # fmt: skip
    return LifecycleRule.objects.create(**{**defaults, **kw})


def _opted_in(**kw):
    user = UserFactory(**kw)
    _old(user)
    legal.save_marketing_preferences(user, email=True, sms=False, push=False)
    return user


def test_an_opted_in_user_gets_one_email_with_the_signed_unsubscribe_link():
    _email_rule()
    user = _opted_in()
    report = lifecycle.scan()
    assert report["mail1"]["created"] == 1 and "_email_sent" not in report  # sent at creation
    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.to == [user.email] and msg.subject == "Finish your profile"
    assert msg.extra_headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    link = re.search(r"/api/v1/notifications/unsubscribe/\S+", msg.body).group(0)
    assert link in msg.extra_headers["List-Unsubscribe"]
    assert LifecycleMessage.objects.get().status == MessageStatus.DELIVERED
    lifecycle.scan()
    assert len(mail.outbox) == 1  # the cap of one per rule and user: never twice


def test_the_arabic_user_gets_the_arabic_text_in_a_right_to_left_page():
    _email_rule()
    _opted_in(locale="ar")
    lifecycle.scan()
    msg = mail.outbox[0]
    assert msg.subject == "أكمل ملفك"
    assert 'dir="rtl"' in msg.alternatives[0][0] and "إلغاء الاشتراك" in msg.alternatives[0][0]


def test_the_unsubscribe_link_withdraws_the_marketing_opt_in_only_on_post():
    _email_rule()
    user = _opted_in()
    lifecycle.scan()
    path = re.search(r"/api/v1/notifications/unsubscribe/\S+", mail.outbox[0].body).group(0)
    c = Client()
    assert c.get(path).status_code == 200  # a mail scanner opening the link changes nothing
    assert MarketingPreference.objects.get(user=user).email is True
    assert c.post(path).status_code == 200
    pref = MarketingPreference.objects.get(user=user)
    assert pref.email is False and pref.suppressed is True
    # the next rule run sends this user nothing
    LifecycleMessage.objects.all().delete()
    mail.outbox.clear()
    lifecycle.scan()
    assert mail.outbox == []


def test_a_forged_unsubscribe_token_changes_nothing():
    user = _opted_in()
    assert notify.apply_unsubscribe("not-a-token") is None
    assert MarketingPreference.objects.get(user=user).email is True


def test_a_suppressed_address_gets_no_email_and_the_message_is_cancelled():
    _email_rule()
    user = _opted_in()
    EmailSuppression.objects.create(email=user.email, reason="bounced")
    lifecycle.scan()
    assert mail.outbox == []
    assert LifecycleMessage.objects.get().status == MessageStatus.CANCELLED


def test_a_provider_failure_leaves_the_message_queued_and_the_next_scan_sends_it(monkeypatch):
    _email_rule()
    _opted_in()
    real = notify._send_mail

    def boom(*a, **k):
        raise RuntimeError("provider down")

    monkeypatch.setattr(notify, "_send_mail", boom)
    lifecycle.scan()
    assert mail.outbox == [] and LifecycleMessage.objects.get().status == MessageStatus.QUEUED
    monkeypatch.setattr(notify, "_send_mail", real)
    assert lifecycle.scan()["_email_sent"] == 1
    assert len(mail.outbox) == 1 and LifecycleMessage.objects.get().status == "delivered"


def test_an_optin_withdrawn_after_queueing_stops_the_send(monkeypatch):
    _email_rule()
    user = _opted_in()

    def boom(*a, **k):
        raise RuntimeError("provider down")

    monkeypatch.setattr(notify, "_send_mail", boom)
    lifecycle.scan()  # queued, not sent
    legal.save_marketing_preferences(user, email=False, sms=False, push=False)
    monkeypatch.undo()
    lifecycle.scan()
    assert mail.outbox == [] and LifecycleMessage.objects.get().status == MessageStatus.CANCELLED


def test_no_opt_in_means_no_message_at_all():
    _email_rule()
    _old(UserFactory())
    lifecycle.scan()
    assert mail.outbox == [] and not LifecycleMessage.objects.exists()


def test_a_whatsapp_rule_never_creates_or_sends_anything():
    _email_rule(channel="whatsapp", key="wa1")
    _opted_in()
    assert lifecycle.scan()["wa1"] == {"created": 0, "skipped": 1}
    assert mail.outbox == [] and not LifecycleMessage.objects.exists()


def test_an_ai_draft_is_sent_only_after_staff_approval():
    _email_rule(content_source="ai")
    _opted_in()
    lifecycle.scan()
    draft = LifecycleMessage.objects.get()
    assert draft.status == MessageStatus.DRAFT and mail.outbox == []
    lifecycle.approve_draft(draft, UserFactory(is_staff=True))
    assert len(mail.outbox) == 1 and LifecycleMessage.objects.get().status == "delivered"
