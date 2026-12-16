"""Spec 15 task 7: lifecycle messages on WhatsApp. Every HTTP call is a fake; nothing here was run
against Meta."""

from datetime import timedelta

import httpx
import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.growth import lifecycle
from apps.growth.models import LifecycleMessage, LifecycleRule, MessageStatus
from apps.legal import services as legal
from apps.legal.models import ConsentPurpose, ConsentRecord, MarketingPreference
from apps.platform import whatsapp
from apps.platform.models import NotificationPreference
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db
NUMBER = "+201001234567"


class FakePost:
    def __init__(self, status=200, error=None):
        self.status, self.error, self.calls = status, error, []

    def __call__(self, url, **kw):
        self.calls.append((url, kw))
        if self.error:
            raise self.error

        class R:
            status_code = self.status

        return R()


@pytest.fixture
def wa_on(settings):
    settings.WHATSAPP_ENABLED = True
    settings.LIFECYCLE_WHATSAPP_ENABLED = True
    settings.WHATSAPP_ACCESS_TOKEN = "tok_fake"
    settings.WHATSAPP_PHONE_NUMBER_ID = "1234"


@pytest.fixture
def fake(monkeypatch):
    f = FakePost()
    monkeypatch.setattr(whatsapp.httpx, "post", f)
    return f


def _rule(**kw):
    LifecycleRule.objects.all().delete()
    defaults = dict(
        key="wa1", trigger="profile_incomplete", delay_hours=24, channel="whatsapp", enabled=True,
        subject_en="Finish your profile", subject_ar="أكمل ملفك",
        body_en="You are nearly done.", body_ar="أنت على وشك الانتهاء.",
        whatsapp_template="usam_finish_profile",
    )  # fmt: skip
    return LifecycleRule.objects.create(**{**defaults, **kw})


def _user(opt_in=True, number=NUMBER, **kw):
    user = UserFactory(**kw)
    User.objects.filter(pk=user.pk).update(
        date_joined=timezone.now() - timedelta(hours=100), onboarding_complete=False
    )
    legal.save_marketing_preferences(user, email=False, sms=False, push=False, whatsapp=opt_in)
    if number:
        NotificationPreference.objects.create(user=user, whatsapp_number=number)
    return user


def test_an_opted_in_user_gets_the_rules_template_with_the_body_as_its_variable(wa_on, fake):
    _rule()
    user = _user(locale="ar")
    assert lifecycle.scan()["wa1"] == {"created": 1, "skipped": 0}
    url, kw = fake.calls[0]
    assert url.endswith("/v21.0/1234/messages")
    assert kw["headers"]["Authorization"] == "Bearer tok_fake"
    body = kw["json"]
    assert body["to"] == "201001234567" and body["template"]["name"] == "usam_finish_profile"
    assert body["template"]["language"]["code"] == "ar"
    assert body["template"]["components"][0]["parameters"][0]["text"] == "أنت على وشك الانتهاء."
    message = LifecycleMessage.objects.get(user=user)
    assert message.status == MessageStatus.DELIVERED and message.channel == "whatsapp"
    lifecycle.scan()
    assert len(fake.calls) == 1  # the cap of one per rule and user


def test_it_is_off_by_default_and_needs_both_switches(settings, fake):
    settings.WHATSAPP_ACCESS_TOKEN, settings.WHATSAPP_PHONE_NUMBER_ID = "t", "1"
    _rule()
    _user()
    assert settings.LIFECYCLE_WHATSAPP_ENABLED is False  # the default
    settings.WHATSAPP_ENABLED = True
    assert lifecycle.scan()["wa1"] == {"created": 0, "skipped": 1}  # lifecycle switch is off
    settings.LIFECYCLE_WHATSAPP_ENABLED, settings.WHATSAPP_ENABLED = True, False
    assert lifecycle.scan()["wa1"] == {"created": 0, "skipped": 1}  # channel switch is off
    assert fake.calls == [] and not LifecycleMessage.objects.exists()


@pytest.mark.parametrize(
    "opt_in,number",
    [(False, NUMBER), (True, ""), (True, "01001234567")],
    ids=["no-consent", "no-number", "bad-number"],
)
def test_no_opt_in_or_no_valid_number_means_no_message(wa_on, fake, opt_in, number):
    _rule()
    _user(opt_in=opt_in, number=number)
    assert lifecycle.scan()["wa1"] == {"created": 0, "skipped": 1}
    assert fake.calls == [] and not LifecycleMessage.objects.exists()


def test_the_account_alert_flag_is_not_marketing_consent(wa_on, fake):
    _rule()
    user = _user(opt_in=False)
    NotificationPreference.objects.filter(user=user).update(
        channels=[{"category": "payments", "whatsapp": True}]
    )
    assert lifecycle.scan()["wa1"]["created"] == 0 and fake.calls == []


def test_a_rule_without_an_approved_template_sends_nothing(wa_on, fake):
    _rule(whatsapp_template="")
    _user()
    assert lifecycle.scan()["wa1"] == {"created": 0, "skipped": 1}
    assert fake.calls == []


def test_consent_is_checked_again_at_send_time(wa_on, fake):
    _rule(content_source="ai")  # a draft waits for staff, the user withdraws meanwhile
    user = _user()
    lifecycle.scan()
    draft = LifecycleMessage.objects.get()
    assert draft.status == MessageStatus.DRAFT and fake.calls == []
    legal.save_marketing_preferences(user, email=False, sms=False, push=False, whatsapp=False)
    lifecycle.approve_draft(draft, UserFactory(is_staff=True))
    assert LifecycleMessage.objects.get().status == MessageStatus.CANCELLED
    assert fake.calls == []


def test_a_server_error_keeps_the_message_queued_and_the_next_scan_sends_it(wa_on, monkeypatch):
    _rule()
    _user()
    monkeypatch.setattr(whatsapp.httpx, "post", FakePost(status=503))
    assert lifecycle.scan()["wa1"]["created"] == 1
    assert LifecycleMessage.objects.get().status == MessageStatus.QUEUED
    ok = FakePost()
    monkeypatch.setattr(whatsapp.httpx, "post", ok)
    assert lifecycle.scan()["_email_sent"] == 1  # the retry counter covers e-mail and WhatsApp
    assert LifecycleMessage.objects.get().status == MessageStatus.DELIVERED and len(ok.calls) == 1


def test_a_network_error_is_retried_and_a_refusal_is_final(wa_on, monkeypatch):
    _rule()
    _user()
    monkeypatch.setattr(whatsapp.httpx, "post", FakePost(error=httpx.ConnectError("down")))
    lifecycle.scan()
    assert LifecycleMessage.objects.get().status == MessageStatus.QUEUED
    monkeypatch.setattr(whatsapp.httpx, "post", FakePost(status=400))
    lifecycle.scan()
    assert (
        LifecycleMessage.objects.get().status == MessageStatus.CANCELLED
    )  # bad template: no retry
    ok = FakePost()
    monkeypatch.setattr(whatsapp.httpx, "post", ok)
    lifecycle.scan()
    assert ok.calls == []


def test_the_adapter_checks_each_condition_before_any_call(settings, fake):
    user = _user()
    assert whatsapp.send_marketing(user, "t", "x")[0] == "skipped"  # switched off
    settings.WHATSAPP_ENABLED = settings.LIFECYCLE_WHATSAPP_ENABLED = True
    assert "missing" in whatsapp.send_marketing(user, "t", "x")[1]  # no keys
    settings.WHATSAPP_ACCESS_TOKEN, settings.WHATSAPP_PHONE_NUMBER_ID = "t", "1"
    assert "template" in whatsapp.send_marketing(user, "", "x")[1]
    assert whatsapp.send_marketing(user, "t", "x")[0] == "sent"
    MarketingPreference.objects.filter(user=user).update(suppressed=True)
    assert "opted in" in whatsapp.send_marketing(user, "t", "x")[1]
    assert len(fake.calls) == 1


def test_the_whatsapp_choice_is_saved_recorded_and_left_alone_by_older_callers():
    user = UserFactory()
    legal.save_marketing_preferences(user, email=True, sms=False, push=False, whatsapp=True)
    pref = MarketingPreference.objects.get(user=user)
    assert pref.whatsapp is True
    granted = ConsentRecord.objects.get(user=user, purpose=ConsentPurpose.MARKETING_WHATSAPP)
    assert granted.status == "granted"
    legal.save_marketing_preferences(user, email=False, sms=False, push=False)  # no whatsapp arg
    pref.refresh_from_db()
    assert pref.whatsapp is True and pref.suppressed is False
    legal.save_marketing_preferences(user, email=False, sms=False, push=False, whatsapp=False)
    pref.refresh_from_db()
    assert pref.whatsapp is False and pref.suppressed is True  # everything withdrawn
    granted.refresh_from_db()
    assert granted.status == "denied"
