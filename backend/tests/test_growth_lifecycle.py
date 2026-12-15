"""Spec 15 task 7: lifecycle rules engine. Nothing is produced unless staff enable a rule."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import step_up
from apps.accounts.models import Role, User
from apps.core.models import AuditLog
from apps.engagement.models import ClientRequest
from apps.growth import lifecycle
from apps.growth.models import LifecycleMessage, LifecycleRule, MessageStatus
from apps.legal import services as legal
from apps.platform.models import PlatformNotification
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _old(user, hours=100):
    User.objects.filter(pk=user.pk).update(
        date_joined=timezone.now() - timedelta(hours=hours), onboarding_complete=False
    )


def _rule(**kw):
    defaults = dict(
        key="r1", trigger="profile_incomplete", delay_hours=24, channel="in_app",
        subject_en="Hello", subject_ar="مرحبا", body_en="Body", body_ar="نص",
    )  # fmt: skip
    return LifecycleRule.objects.create(**{**defaults, **kw})


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def test_seeded_rules_exist_and_are_all_off():
    keys = set(LifecycleRule.objects.values_list("key", flat=True))
    assert {"finish-profile", "continue-request", "fund-contract"} <= keys
    assert not LifecycleRule.objects.filter(enabled=True).exists()


def test_disabled_rule_produces_nothing():
    LifecycleRule.objects.all().delete()
    _rule(enabled=False)
    _old(UserFactory())
    assert lifecycle.scan() == {}
    assert not LifecycleMessage.objects.exists() and not PlatformNotification.objects.exists()


def test_enabled_in_app_rule_notifies_once_after_the_delay():
    LifecycleRule.objects.all().delete()
    _rule(enabled=True, delay_hours=48)
    fresh, old = UserFactory(), UserFactory(locale="ar")
    _old(fresh, hours=10)
    _old(old, hours=60)
    lifecycle.scan()
    lifecycle.scan()  # second scan: same rule and user, cap of one
    msg = LifecycleMessage.objects.get()
    assert msg.user == old and msg.status == MessageStatus.DELIVERED
    assert msg.locale == "ar" and msg.subject == "مرحبا"
    note = PlatformNotification.objects.get()
    assert note.user == old and note.title == "مرحبا"


def test_rule_cap_per_user_and_weekly_cap_across_rules():
    LifecycleRule.objects.all().delete()
    _rule(key="a", enabled=True, weekly_cap=1)
    _rule(key="b", enabled=True, weekly_cap=1, trigger="intake_abandoned")
    user = UserFactory()
    _old(user)
    ClientRequest.objects.create(owner_user=user, reference="R1", title="t", status="draft")
    ClientRequest.objects.filter(owner_user=user).update(
        updated_at=timezone.now() - timedelta(hours=72)
    )
    report = lifecycle.scan()
    assert LifecycleMessage.objects.filter(user=user).count() == 1  # weekly cap of 1 across rules
    assert sum(r["created"] for r in report.values()) == 1


def test_email_needs_marketing_opt_in_and_no_suppression():
    LifecycleRule.objects.all().delete()
    _rule(enabled=True, channel="email")
    no_pref, opted_in, withdrawn = UserFactory(), UserFactory(), UserFactory()
    for u in (no_pref, opted_in, withdrawn):
        _old(u)
    legal.save_marketing_preferences(opted_in, email=True, sms=False, push=False)
    legal.save_marketing_preferences(withdrawn, email=True, sms=False, push=False)
    legal.save_marketing_preferences(withdrawn, email=False, sms=False, push=False)  # unsubscribe
    lifecycle.scan()
    msg = LifecycleMessage.objects.get()
    assert msg.user == opted_in
    # Spec 15 task 7: the message goes out through the notification layer's e-mail sender, once.
    assert msg.status == MessageStatus.DELIVERED
    from django.core import mail

    assert [m.to for m in mail.outbox] == [[opted_in.email]]
    assert not PlatformNotification.objects.exists()


def test_ai_written_rule_only_creates_drafts_until_staff_approve():
    LifecycleRule.objects.all().delete()
    _rule(enabled=True, content_source="ai")
    user = UserFactory()
    _old(user)
    lifecycle.scan()
    msg = LifecycleMessage.objects.get()
    assert msg.status == MessageStatus.DRAFT
    assert not PlatformNotification.objects.exists()

    staff = UserFactory(is_staff=True, role=Role.PLATFORM_ADMIN)
    out = _auth(staff).post(f"/api/v1/staff/growth/lifecycle-messages/{msg.uuid}/approve")
    assert out.status_code == 200 and out.json()["data"]["status"] == "delivered"
    assert PlatformNotification.objects.filter(user=user).count() == 1
    assert AuditLog.objects.filter(action="growth.lifecycle.draft_approved").exists()


def test_approving_a_draft_of_a_rule_switched_off_cancels_it():
    LifecycleRule.objects.all().delete()
    rule = _rule(enabled=True, content_source="ai")
    user = UserFactory()
    _old(user)
    lifecycle.scan()
    rule.enabled = False
    rule.save()
    msg = lifecycle.approve_draft(LifecycleMessage.objects.get(), UserFactory(is_staff=True))
    assert msg.status == MessageStatus.CANCELLED
    assert not PlatformNotification.objects.exists()


def test_abandoned_intake_and_unfunded_contract_triggers():
    from apps.engagement.models import ContractRecord

    LifecycleRule.objects.all().delete()
    _rule(key="i", enabled=True, trigger="intake_abandoned", weekly_cap=5)
    _rule(key="c", enabled=True, trigger="contract_unfunded", weekly_cap=5)
    owner = UserFactory()
    User.objects.filter(pk=owner.pk).update(onboarding_complete=True)
    req = ClientRequest.objects.create(owner_user=owner, reference="R", title="t", status="draft")
    sent = ClientRequest.objects.create(owner_user=owner, reference="S", title="t", status="quoted")
    contract = ContractRecord.objects.create(
        owner_user=owner, reference="C", title="c", status="active", is_signed=True
    )
    old = timezone.now() - timedelta(hours=100)
    ClientRequest.objects.filter(pk__in=[req.pk, sent.pk]).update(updated_at=old)
    ContractRecord.objects.filter(pk=contract.pk).update(updated_at=old)
    lifecycle.scan()
    refs = set(LifecycleMessage.objects.values_list("subject_ref", flat=True))
    assert refs == {str(req.uuid), str(contract.uuid)}  # the sent request is not "abandoned"


def test_rule_toggle_is_staff_only_audited_and_needs_a_reason():
    LifecycleRule.objects.all().delete()
    rule = _rule()
    url = f"/api/v1/staff/growth/lifecycle-rules/{rule.uuid}/enabled"
    assert _auth(UserFactory()).post(url, {"enabled": True, "reason": "go"}).status_code == 403
    admin = UserFactory(is_staff=True, role=Role.PLATFORM_ADMIN)
    staff = _auth(admin)
    # Spec 12: a config change needs a fresh step-up proof.
    assert staff.post(url, {"enabled": True, "reason": "x"}, format="json").status_code == 403
    staff.credentials(
        HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(admin).access_token}",
        HTTP_X_STEP_UP_TOKEN=step_up.issue(admin),
    )
    assert staff.post(url, {"enabled": True}, format="json").status_code == 400
    assert staff.post(url, {"enabled": True, "reason": "pilot"}, format="json").status_code == 200
    rule.refresh_from_db()
    assert rule.enabled is True
    row = AuditLog.objects.get(action="growth.lifecycle.rule_toggled")
    assert row.before == {"enabled": False} and row.reason == "pilot"
    listing = staff.get("/api/v1/staff/growth/lifecycle-rules").json()["data"]["rules"]
    assert listing[0]["enabled"] is True


def test_rule_list_query_count_is_flat(django_assert_max_num_queries):
    for i in range(6):
        _rule(key=f"extra-{i}")
    staff = _auth(UserFactory(is_staff=True, role=Role.PLATFORM_ADMIN))
    with django_assert_max_num_queries(8):
        resp = staff.get("/api/v1/staff/growth/lifecycle-rules")
    assert len(resp.json()["data"]["rules"]) >= 6
