"""Spec 31: no invented state reaches a page."""

from datetime import timedelta

import pytest
from django.core.cache import cache
from django.db.utils import OperationalError
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.models import OutboxEvent
from apps.engine.models import EngineRun
from apps.platform import freelancer_projections, system_status
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db
URL = "/api/v1/public/status"


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.delete(system_status.CACHE_KEY)
    yield
    cache.delete(system_status.CACHE_KEY)


def _status():
    response = APIClient().get(URL)
    assert response.status_code == 200
    data = response.json()["data"]
    return data, {s["id"]: s["state"] for s in data["services"]}


def test_a_guest_reads_the_status_and_unproven_parts_are_unknown():
    data, states = _status()
    assert states == {
        "database": "operational",
        "queue": "unknown",
        "email": "unknown",
        "payments": "unknown",
    }
    assert data["overall"] == "unknown"
    assert all(s["checkedAt"] for s in data["services"])
    assert "uptime" not in str(data)


def test_queue_is_operational_after_a_recent_job_and_degraded_when_events_wait():
    now = timezone.now()
    EngineRun.objects.create(engine="x", idem_key="1", status="succeeded", finished_at=now)
    assert _status()[1]["queue"] == "operational"
    cache.delete(system_status.CACHE_KEY)
    event = OutboxEvent.objects.create(event_type="x.y")
    OutboxEvent.objects.filter(pk=event.pk).update(available_at=now - timedelta(minutes=10))
    data, states = _status()
    assert states["queue"] == "degraded" and data["overall"] == "degraded"


def test_a_broken_check_never_reads_as_operational(monkeypatch):
    def broken(*_args, **_kwargs):
        raise OperationalError("secret-host refused")

    checks = [(key, name, broken, on_error) for key, name, _c, on_error in system_status.CHECKS]
    monkeypatch.setattr(system_status, "CHECKS", checks)
    data, states = _status()
    assert states["database"] == "down" and data["overall"] == "down"
    assert "operational" not in states.values()
    assert "secret-host" not in str(data)


def test_the_answer_is_cached(monkeypatch):
    _status()
    monkeypatch.setattr(system_status, "measure", lambda: pytest.fail("measured twice"))
    _status()


def test_opportunities_carry_no_invented_risk_or_zero_history():
    row = freelancer_projections.opportunity_action(UserFactory(), "x", "save")
    assert "clientRisk" not in row and "clientRiskReasons" not in row
    assert not {"verified", "hires", "rating"} & set(row["client"])


def test_growth_rank_is_empty_until_it_is_computed():
    position = freelancer_projections.growth(UserFactory())["position"]
    assert position["rank"] is None and position["percentile"] is None
