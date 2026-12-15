"""Spec 13 task 5: access log fields (hashed user id, route name, latency) and the file option."""

import json
import logging

import pytest
from django.test import override_settings

from apps.core.middleware import hashed_user_id
from tests.factories import UserFactory
from tests.spec08_helpers import api

pytestmark = pytest.mark.django_db


class _Capture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(record)


@pytest.fixture
def access():
    handler = _Capture()
    logger = logging.getLogger("usam.access")
    logger.addHandler(handler)
    yield handler.records
    logger.removeHandler(handler)


def test_an_authenticated_request_logs_route_latency_and_a_hashed_user_id(access):
    user = UserFactory()
    api(user).get("/api/v1/consultations/mine")
    rec = [r for r in access if r.route == "consultation-mine"][-1]
    assert rec.status == 200 and rec.method == "GET" and rec.latency_ms >= 0
    assert rec.user_hash == hashed_user_id(user) and len(rec.user_hash) == 16
    assert str(user.pk) != rec.user_hash and user.email not in json.dumps(rec.__dict__, default=str)


def test_the_route_is_a_name_never_the_raw_path(access):
    api(UserFactory()).get("/api/v1/consultations/CNS-SECRET123")
    assert not any("SECRET123" in json.dumps(r.__dict__, default=str) for r in access)


def test_an_anonymous_request_has_an_empty_user_hash(access):
    from django.test import Client

    Client().get("/api/v1/health/live/")
    assert access and access[-1].user_hash == ""


def test_the_hash_is_stable_per_user_and_differs_between_users():
    a, b = UserFactory(), UserFactory()
    assert hashed_user_id(a) == hashed_user_id(a) != hashed_user_id(b)


def test_the_access_line_can_be_switched_off(access):
    with override_settings(ACCESS_LOG_ENABLED=False):
        api(UserFactory()).get("/api/v1/consultations/mine")
    assert not access


def test_the_json_formatter_keeps_the_access_fields(access):
    from apps.core.logging import JsonFormatter

    api(UserFactory()).get("/api/v1/consultations/mine")
    line = json.loads(JsonFormatter().format(access[-1]))
    assert {"route", "status", "latency_ms", "user_hash", "request_id"} <= set(line)


def test_log_shipping_is_off_by_default_and_the_file_handler_is_opt_in():
    from django.conf import settings

    assert settings.LOG_FILE_PATH == ""
    assert "file" not in settings.LOGGING["handlers"]
    assert settings.LOGGING["root"]["handlers"] == ["console"]
