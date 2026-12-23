"""Spec 15 task 6: consent-gated server-side events, forwarder hook, staff funnel."""

from __future__ import annotations

from datetime import timedelta
from unittest import mock

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Role
from apps.core.models import AuditLog, OutboxEvent
from apps.engine import runner
from apps.engine.dispatch import event_payload
from apps.growth import analytics
from apps.growth.models import AnalyticsEvent
from apps.legal import services as legal
from apps.legal.models import ConsentPurpose
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _consent(user, granted=True):
    legal.set_consent(user, ConsentPurpose.COOKIE_ANALYTICS, granted)


URL = "/api/v1/growth/analytics/events"


def test_no_consent_record_stores_nothing():
    user = UserFactory()
    resp = _auth(user).post(URL, {"name": "route_chosen"}, format="json")
    assert resp.status_code == 202 and resp.json()["data"] == {"recorded": False}
    assert AnalyticsEvent.objects.count() == 0


def test_denied_and_withdrawn_consent_store_nothing():
    denied, withdrawn = UserFactory(), UserFactory()
    _consent(denied, granted=False)
    _consent(withdrawn)
    legal.withdraw_consent(withdrawn, ConsentPurpose.COOKIE_ANALYTICS)
    for u in (denied, withdrawn):
        assert analytics.record_event(u, "route_chosen") is None
    assert AnalyticsEvent.objects.count() == 0


def test_granted_consent_stores_a_hashed_user():
    user = UserFactory()
    _consent(user)
    resp = _auth(user).post(
        URL, {"name": "route_chosen", "props": {"route": "talent"}}, format="json"
    )
    assert resp.json()["data"] == {"recorded": True}
    row = AnalyticsEvent.objects.get()
    assert row.user_hash == analytics.user_hash(user)
    assert str(user.uuid) not in row.user_hash and user.email not in str(row.props)
    assert row.source == "client" and row.props == {"route": "talent"}


def test_ingest_needs_login_and_a_browser_event_name():
    assert APIClient().post(URL, {"name": "route_chosen"}, format="json").status_code == 401
    user = UserFactory()
    _consent(user)
    for bad in ("funded", "accepted", "made_up"):  # server-only or unknown steps
        assert _auth(user).post(URL, {"name": bad}, format="json").status_code == 400


@pytest.mark.parametrize(
    "props",
    [{"email": "a@b.co"}, {"user_phone": "1"}, {"nested": {"a": 1}}, {"x": "y" * 500}, ["list"]]
    + [{f"k{i}": i for i in range(30)}],
)
def test_props_with_personal_data_or_bad_shape_are_refused(props):
    user = UserFactory()
    _consent(user)
    assert (
        _auth(user).post(URL, {"name": "route_chosen", "props": props}, format="json").status_code
        == 400
    )
    assert AnalyticsEvent.objects.count() == 0


def test_server_event_is_captured_through_the_engine_with_consent():
    from apps.discovery.models import Problem

    consenting, silent = UserFactory(), UserFactory()
    _consent(consenting)
    for user in (consenting, silent):
        problem = Problem.objects.create(user=user, raw_input="x")
        OutboxEvent.objects.create(
            event_type="discovery.requested",
            aggregate_type="problem",
            aggregate_id=str(problem.uuid),
        )
    for event in OutboxEvent.objects.all():
        runner.execute("growth.capture_funnel_event", event_payload(event))
    rows = AnalyticsEvent.objects.all()
    assert [r.name for r in rows] == ["intake_started"]
    assert rows[0].user_hash == analytics.user_hash(consenting)


def test_forwarder_is_off_by_default_and_never_called(settings):
    user = UserFactory()
    _consent(user)
    with mock.patch("apps.growth.analytics.urllib.request.urlopen") as opened:
        analytics.record_event(user, "route_chosen")
    opened.assert_not_called()


def test_forwarder_sends_only_hash_and_swallows_errors(settings):
    settings.ANALYTICS_FORWARD_ENABLED = True
    settings.POSTHOG_HOST = "https://ph.example.test"
    settings.POSTHOG_PROJECT_KEY = "phc_test"
    user = UserFactory()
    _consent(user)
    sent = {}

    def fake(req, timeout):
        sent["url"], sent["body"] = req.full_url, req.data.decode()
        return mock.MagicMock(__enter__=lambda s: s, __exit__=lambda *a: False)

    with mock.patch("apps.growth.analytics.urllib.request.urlopen", side_effect=fake):
        event = analytics.record_event(user, "route_chosen")
        assert analytics.forward(event) is True
    assert sent["url"] == "https://ph.example.test/capture/"
    assert analytics.user_hash(user) in sent["body"]
    assert user.email not in sent["body"] and str(user.uuid) not in sent["body"]

    with mock.patch("apps.growth.analytics.urllib.request.urlopen", side_effect=OSError("down")):
        assert analytics.forward(event) is False

    settings.POSTHOG_HOST = "http://insecure.example.test"  # plain http is refused
    assert analytics.forward(event) is False


def _event(user, name, when):
    AnalyticsEvent.objects.create(name=name, user_hash=analytics.user_hash(user), ts=when)


def test_funnel_counts_distinct_users_and_conversion():
    now = timezone.now()
    users = [UserFactory() for _ in range(4)]
    for u in users:
        _event(u, "intake_started", now)
        _event(u, "intake_started", now)  # twice: still one user
    for u in users[:2]:
        _event(u, "proposal_sent", now)
    _event(users[0], "funded", now)
    data = analytics.funnel_by_week(4)
    steps = {s["step"]: s for s in data["weeks"][-1]["steps"]}
    assert steps["intake_started"]["users"] == 4 and steps["intake_started"]["conversion"] is None
    assert steps["proposal_sent"]["users"] == 2
    assert steps["brief_ready"]["users"] == 0
    assert steps["funded"]["users"] == 1


def test_retention_cohorts():
    now = timezone.now()
    a, b = UserFactory(), UserFactory()
    _event(a, "intake_started", now - timedelta(weeks=3))
    _event(a, "funded", now - timedelta(weeks=1))
    _event(b, "intake_started", now - timedelta(weeks=3))
    cohorts = analytics.retention_cohorts(6)
    assert cohorts[0]["size"] == 2
    assert cohorts[0]["retained"][0] == 2  # both active in week 0
    assert cohorts[0]["retained"][2] == 1  # only `a` active two weeks later


STAFF = "/api/v1/staff/growth/funnel"


def test_staff_funnel_needs_staff_permission_and_is_audited():
    plain = UserFactory()
    assert _auth(plain).get(STAFF).status_code == 403
    assert APIClient().get(STAFF).status_code == 401
    staff = UserFactory(is_staff=True, role=Role.PLATFORM_ADMIN)
    resp = _auth(staff).get(STAFF + "?weeks=4")
    assert resp.status_code == 200
    assert set(resp.json()["data"]) == {"steps", "weeks", "cohorts"}
    assert AuditLog.objects.filter(action="staff.growth.funnel", actor_id=str(staff.uuid)).exists()
    assert _auth(staff).get(STAFF + "?weeks=abc").status_code == 400
