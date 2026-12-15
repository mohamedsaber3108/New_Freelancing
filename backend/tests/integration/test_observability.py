"""Spec 13: health sha, JSON logs with request id, TLS check, catalog cache, query counts."""

import json
import logging
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from apps.core.logging import JsonFormatter, RequestContextFilter
from apps.marketplace.models import (
    Service,
    ServiceCategory,
    ServicePackage,
    ServiceStatus,
    Solution,
    SolutionRole,
    Team,
    TeamMember,
)
from apps.talent.models import ProfileVisibility, Provider, ProviderSkill
from tests.factories import MembershipFactory, UserFactory

pytestmark = pytest.mark.integration


# ── Health ───────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("path", ["/health/", "/health/live/", "/health/ready/"])
def test_health_paths_return_sha(db, api_client, path):
    with override_settings(GIT_SHA="abc1234"):
        resp = api_client.get(path)
    assert resp.status_code == 200
    assert resp.json()["data"]["sha"] == "abc1234"


def test_health_sha_defaults_to_unknown(db, api_client):
    assert api_client.get("/health/live/").json()["data"]["sha"] == "unknown"


# ── JSON logs ────────────────────────────────────────────────────────────────
def test_json_log_line_has_request_id():
    from apps.core import context

    stream = StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    handler.addFilter(RequestContextFilter())
    log = logging.getLogger("usam.test_json")
    log.addHandler(handler)
    log.propagate = False
    context.set_request_id("req-123")
    try:
        log.warning("hello %s", "world", extra={"order": 7})
    finally:
        context.clear()
        log.removeHandler(handler)
    line = json.loads(stream.getvalue())
    assert line["request_id"] == "req-123"
    assert line["message"] == "hello world"
    assert line["level"] == "WARNING"
    assert line["order"] == 7


# ── TLS expiry ───────────────────────────────────────────────────────────────
def test_tls_check_ok(monkeypatch):
    monkeypatch.setattr(
        "apps.core.management.commands.check_tls_expiry.days_until_expiry", lambda h, p: 40.0
    )
    out = StringIO()
    call_command("check_tls_expiry", "example.org", stdout=out)
    assert "OK" in out.getvalue()


def test_tls_check_fails_under_14_days(monkeypatch):
    monkeypatch.setattr(
        "apps.core.management.commands.check_tls_expiry.days_until_expiry", lambda h, p: 13.0
    )
    with pytest.raises(CommandError):
        call_command("check_tls_expiry", "example.org")


def test_tls_check_fails_on_connection_error(monkeypatch):
    def boom(host, port):
        raise OSError("refused")

    monkeypatch.setattr("apps.core.management.commands.check_tls_expiry.days_until_expiry", boom)
    with pytest.raises(CommandError):
        call_command("check_tls_expiry", "example.org")


def test_tls_check_requires_host():
    with pytest.raises(CommandError):
        call_command("check_tls_expiry")


def test_tls_task_noop_without_domain():
    from apps.core.tasks import check_tls_expiry

    assert check_tls_expiry() is None


# ── Catalog data helpers ─────────────────────────────────────────────────────
def _provider(n):
    owner = UserFactory(role="freelancer")
    return Provider.objects.create(
        owner_user=owner,
        provider_type="freelancer",
        slug=f"prov-{n}",
        name=f"Prov {n}",
        title="Dev",
        visibility=ProfileVisibility.MARKETPLACE,
    )


def _make_service(n, provider=None):
    provider = provider or _provider(n)
    cat, _ = ServiceCategory.objects.get_or_create(key=f"cat-{n}", defaults={"name": f"Cat {n}"})
    svc = Service.objects.create(
        provider=provider,
        category=cat,
        slug=f"svc-{n}",
        title=f"Svc {n}",
        status=ServiceStatus.PUBLISHED,
        engagement_type="service",
    )
    for tier in ("basic", "standard"):
        ServicePackage.objects.create(
            service=svc, tier=tier, name=tier, price_amount=100, delivery_days=3, revisions=1
        )
    return svc


def _make_solution(n):
    sol = Solution.objects.create(title=f"Sol {n}", slug=f"sol-{n}", status=ServiceStatus.PUBLISHED)
    SolutionRole.objects.create(solution=sol, role="Dev")
    SolutionRole.objects.create(solution=sol, role="PM")
    return sol


def _make_team(n):
    team = Team.objects.create(name=f"Team {n}", slug=f"team-{n}")
    for i in range(3):
        TeamMember.objects.create(team=team, name=f"M{i}", initials=f"M{i}")
    return team


def _make_provider_with_skills(n):
    from apps.skills.models import Skill

    prov = _provider(n)
    for i in range(2):
        skill, _ = Skill.objects.get_or_create(key=f"s-{n}-{i}", defaults={"name": f"S{n}{i}"})
        ProviderSkill.objects.create(provider=prov, skill=skill)
    return prov


# ── Catalog cache ────────────────────────────────────────────────────────────
@pytest.fixture
def cache_on(settings):
    from django.core.cache import cache

    settings.CATALOG_CACHE_TTL = 60
    cache.clear()
    yield
    cache.clear()


def test_catalog_cache_hit_skips_database(db, cache_on):
    _make_service(1)
    api = APIClient()
    first = api.get("/api/v1/services")
    assert first.status_code == 200
    assert "s-maxage=60" in first["Cache-Control"]
    with CaptureQueriesContext(connection) as ctx:
        second = api.get("/api/v1/services")
    assert second.json() == first.json()
    assert len(ctx) == 0


@pytest.mark.parametrize(
    "url,make,mutate",
    [
        ("/api/v1/services", _make_service, lambda: _make_service(99)),
        ("/api/v1/solutions", _make_solution, lambda: _make_solution(99)),
        ("/api/v1/teams", _make_team, lambda: _make_team(99)),
        ("/api/v1/providers", _make_provider_with_skills, lambda: _make_provider_with_skills(99)),
    ],
)
def test_save_clears_cache(db, cache_on, url, make, mutate):
    make(1)
    api = APIClient()
    assert api.get(url).json()["data"]["count"] == 1
    mutate()
    assert api.get(url).json()["data"]["count"] == 2


def test_updating_a_cached_row_is_visible_immediately(db, cache_on):
    svc = _make_service(1)
    api = APIClient()
    assert api.get("/api/v1/services").json()["data"]["results"][0]["title"] == "Svc 1"
    svc.title = "Renamed"
    svc.save()
    assert api.get("/api/v1/services").json()["data"]["results"][0]["title"] == "Renamed"


def test_deleting_clears_cache(db, cache_on):
    team = _make_team(1)
    api = APIClient()
    assert api.get("/api/v1/teams").json()["data"]["count"] == 1
    team.delete()
    assert api.get("/api/v1/teams").json()["data"]["count"] == 0


def test_query_string_is_part_of_cache_key(db, cache_on):
    _make_service(1)
    _make_service(2)
    api = APIClient()
    assert api.get("/api/v1/services?search=Svc 1").json()["data"]["count"] == 1
    assert api.get("/api/v1/services").json()["data"]["count"] == 2


def test_authenticated_requests_are_not_cached(db, cache_on, auth_client):
    _make_service(1)
    resp = auth_client.get("/api/v1/services")
    assert resp.status_code == 200
    assert "s-maxage" not in resp.get("Cache-Control", "")


# ── Query counts: a list must not grow with row count ────────────────────────
def _count(client, url):
    with CaptureQueriesContext(connection) as ctx:
        resp = client.get(url)
    assert resp.status_code == 200, resp.content
    return len(ctx)


@pytest.mark.parametrize(
    "url,make",
    [
        ("/api/v1/services", _make_service),
        ("/api/v1/solutions", _make_solution),
        ("/api/v1/teams", _make_team),
        ("/api/v1/providers", _make_provider_with_skills),
    ],
)
def test_public_list_query_count_is_flat(db, url, make, django_assert_max_num_queries):
    api = APIClient()
    make(1)
    baseline = _count(api, url)
    for n in range(2, 7):
        make(n)
    # Constant: 6 rows cost the same number of queries as 1.
    assert _count(api, url) == baseline
    with django_assert_max_num_queries(8):
        api.get(url)


def test_organization_lists_query_count(db, django_assert_max_num_queries):
    user = UserFactory()
    for _ in range(4):
        MembershipFactory(user=user)
    api = APIClient()
    api.force_authenticate(user)
    for url in ("/api/v1/memberships", "/api/v1/organizations", "/api/v1/workspaces"):
        with django_assert_max_num_queries(8):
            assert api.get(url).status_code == 200


def test_staff_users_list_query_count(db, django_assert_max_num_queries):
    staff = UserFactory(role="platform_admin", is_staff=True)
    for _ in range(10):
        UserFactory()
    api = APIClient()
    api.force_authenticate(staff)
    with django_assert_max_num_queries(10):
        resp = api.get("/api/v1/staff/users")
    assert resp.status_code == 200


def test_cache_outage_serves_from_database_and_saves_still_work(db, cache_on, monkeypatch):
    """Redis down must not break the public catalog or a save."""
    from django.core.cache import cache

    def boom(*_a, **_k):
        raise ConnectionError("redis down")

    monkeypatch.setattr(cache, "get", boom)
    monkeypatch.setattr(cache, "set", boom)
    _make_service(1)  # save -> invalidation fails quietly
    resp = APIClient().get("/api/v1/services")
    assert resp.status_code == 200
    assert resp.json()["data"]["count"] == 1
