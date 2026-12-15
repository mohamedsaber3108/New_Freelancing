"""Spec 11 tasks 1 and 2: anonymous intake, claim on register, price bands from real data."""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.discovery import anon, bands, router
from apps.discovery.models import DiscoverySession, DiscoveryTurn, Intent, Problem
from apps.marketplace.models import (
    ConsultationType,
    Expert,
    Service,
    ServicePackage,
    ServiceStatus,
)
from apps.talent.models import Provider
from tests.factories import UserFactory

ANALYZE = "/api/v1/engagement/analyze"
CLAIM = "/api/v1/engagement/claim"


def _login(user):
    from rest_framework_simplejwt.tokens import RefreshToken

    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


@pytest.mark.django_db
class TestAnonymousIntake:
    def test_anonymous_analyze_creates_session_with_claim_key(self):
        r = APIClient().post(ANALYZE, {"text": "I need a store before Ramadan"}, format="json")
        assert r.status_code == 200
        s = r.json()["data"]["session"]
        assert s["claimKey"] and s["expiresAt"]
        session = DiscoverySession.objects.get(uuid=s["id"])
        assert session.user is None and session.problem.user is None
        assert session.expires_at > timezone.now()
        assert DiscoveryTurn.objects.filter(session=session).count() == 1

    def test_empty_text_stores_nothing(self):
        APIClient().post(ANALYZE, {"text": "  "}, format="json")
        assert DiscoverySession.objects.count() == 0

    def test_logged_in_analyze_has_no_claim_key(self, user):
        r = _login(user).post(ANALYZE, {"text": "Need a logo"}, format="json")
        assert "session" not in r.json()["data"]
        assert DiscoverySession.objects.get().user == user

    def test_claim_attaches_session_and_brief_to_new_user(self, user):
        key = (
            APIClient()
            .post(ANALYZE, {"text": "Build me a React dashboard"}, format="json")
            .json()["data"]["session"]["claimKey"]
        )
        r = _login(user).post(CLAIM, {"claimKey": key}, format="json")
        assert r.status_code == 200 and r.json()["data"]["claimed"] is True
        session = DiscoverySession.objects.get()
        assert session.user == user and session.expires_at is None and session.claimed_at
        assert session.problem.user == user
        assert r.json()["data"]["brief"]["goal"]

    def test_claim_twice_same_user_is_ok_other_user_is_404(self, user):
        key = (
            APIClient().post(ANALYZE, {"text": "Need SEO help"}, format="json").json()["data"]["session"][
                "claimKey"
            ]
        )
        assert _login(user).post(CLAIM, {"claimKey": key}, format="json").status_code == 200
        assert _login(user).post(CLAIM, {"claimKey": key}, format="json").status_code == 200
        other = UserFactory()
        assert _login(other).post(CLAIM, {"claimKey": key}, format="json").status_code == 404

    def test_claim_requires_login(self):
        assert APIClient().post(CLAIM, {"claimKey": "x"}, format="json").status_code in (401, 403)

    def test_bad_and_tampered_keys_are_404(self, user):
        c = _login(user)
        assert c.post(CLAIM, {"claimKey": "nope"}, format="json").status_code == 404
        assert c.post(CLAIM, {}, format="json").status_code == 404

    def test_expired_session_cannot_be_claimed(self, user):
        key = (
            APIClient().post(ANALYZE, {"text": "Need a video"}, format="json").json()["data"]["session"][
                "claimKey"
            ]
        )
        DiscoverySession.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
        assert _login(user).post(CLAIM, {"claimKey": key}, format="json").status_code == 404

    def test_purge_removes_expired_unclaimed_text_and_keeps_the_rest(self, user, settings):
        client = APIClient()
        client.post(ANALYZE, {"text": "Old unclaimed request"}, format="json")
        client.post(ANALYZE, {"text": "Fresh unclaimed request"}, format="json")
        mine = _login(user).post(ANALYZE, {"text": "Mine"}, format="json")
        assert mine.status_code == 200
        old = DiscoverySession.objects.filter(problem__raw_input__startswith="Old").get()
        DiscoverySession.objects.filter(pk=old.pk).update(
            expires_at=timezone.now() - timedelta(hours=1)
        )
        assert anon.purge_expired() == 1
        assert not Problem.objects.filter(raw_input__startswith="Old").exists()
        assert Problem.objects.filter(raw_input__startswith="Fresh").exists()
        assert Problem.objects.filter(raw_input="Mine").exists()

    def test_retention_setting_controls_expiry(self, settings):
        settings.DISCOVERY_ANON_RETENTION_HOURS = 1
        APIClient().post(ANALYZE, {"text": "Short lived"}, format="json")
        s = DiscoverySession.objects.get()
        assert s.expires_at - timezone.now() <= timedelta(hours=1)


def _provider():
    return Provider.objects.create(
        owner_user=None, provider_type="freelancer", slug="p-band", name="Band Provider"
    )


@pytest.mark.django_db
class TestPriceBands:
    def test_no_data_means_no_band_and_no_range(self):
        options = router.route({"_intent": Intent.BUILD, "skills": ["React"]})
        for o in options:
            assert o["priceBand"] is None
            assert o["estimatedCost"] is None and o["estimatedWeeks"] is None

    def test_below_minimum_sample_gives_no_band(self):
        prov = _provider()
        svc = Service.objects.create(
            provider=prov, slug="s1", title="S1", status=ServiceStatus.PUBLISHED
        )
        ServicePackage.objects.create(service=svc, tier="basic", name="B", price_amount=100)
        assert bands.band_for("service") is None

    def test_band_comes_from_published_packages_with_sample_size(self):
        prov = _provider()
        for i, price in enumerate([100, 200, 300, 400]):
            svc = Service.objects.create(
                provider=prov, slug=f"s{i}", title=f"S{i}", status=ServiceStatus.PUBLISHED
            )
            ServicePackage.objects.create(
                service=svc, tier="basic", name="B", price_amount=price, delivery_days=7
            )
        draft = Service.objects.create(
            provider=prov, slug="draft", title="D", status=ServiceStatus.DRAFT
        )
        ServicePackage.objects.create(service=draft, tier="basic", name="B", price_amount=99999)
        band = bands.band_for("service")
        assert band["sampleSize"] == 4
        assert band["low"] == 175.0 and band["high"] == 325.0 and band["median"] == 250.0
        assert band["currency"] == "USD"
        assert band["weeks"] == [1, 1]
        out = router.route({"_intent": Intent.FIND_SERVICE})
        svc_opt = next(o for o in out if o["id"] == "service")
        assert svc_opt["estimatedCost"] == [175.0, 325.0]
        assert svc_opt["priceBand"]["basis"]

    def test_consultation_band_uses_active_experts_only(self):
        prov = _provider()
        for i, price in enumerate([50, 60, 70]):
            ex = Expert.objects.create(
                provider=prov, slug=f"e{i}", name=f"E{i}", is_active=i != 2
            )
            ConsultationType.objects.create(expert=ex, label="30 min", price_amount=price)
        assert bands.band_for("consultation") is None  # only 2 active rows, minimum is 3

    def test_paths_without_a_catalog_source_never_get_a_band(self):
        assert bands.band_for("talent") is None
        assert bands.band_for("agency") is None

    def test_route_view_query_count(self, django_assert_max_num_queries):
        with django_assert_max_num_queries(12):
            r = APIClient().post(
                "/api/v1/engagement/route",
                {"brief": {"goal": "Build an app", "skills": ["React"]}},
                format="json",
            )
        assert r.status_code == 200
        assert all(o["priceBand"] is None for o in r.json()["data"]["results"])
