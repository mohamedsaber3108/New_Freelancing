"""Freelancer settings: values are stored, validated, and read back."""

from decimal import Decimal

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.platform.models import FreelancerPreferences, PrivacySettings, ProfileSettings
from apps.talent.models import Provider
from tests.factories import UserFactory

pytestmark = pytest.mark.integration

URL = "/api/v1/freelancer/settings"


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _provider(user):
    return Provider.objects.create(
        owner_user=user, name="Old Name", headline="Old", currency="EGP", slug="old-name"
    )


def _data(resp):
    return resp.json()["data"]


def test_requires_login(db):
    assert APIClient().patch(URL, {}, format="json").status_code in (401, 403)


def test_get_defaults(db):
    user = UserFactory()
    data = _data(_auth(user).get(URL))
    assert data["notifications"] == {
        "newMatches": True,
        "proposalUpdates": True,
        "payments": True,
        "weeklyDigest": True,
    }
    assert data["privacy"]["publicProfile"] is True
    assert data["rates"]["minimumProject"] == 0


def test_patch_is_stored_and_read_back(db):
    user = UserFactory()
    provider = _provider(user)
    client = _auth(user)
    resp = client.patch(
        URL,
        {
            "profile": {
                "displayName": "Ada Dev",
                "headline": "Backend engineer",
                "timezone": "Africa/Cairo",
                "languages": ["Arabic", "English"],
            },
            "rates": {"hourly": "45.50", "minimumProject": "300"},
            "notifications": {"payments": False, "weeklyDigest": False},
            "privacy": {"publicProfile": False, "showEarnings": True, "searchable": False},
        },
        format="json",
    )
    assert resp.status_code == 200, resp.content
    got = _data(client.get(URL))
    assert got["profile"] == {
        "displayName": "Ada Dev",
        "headline": "Backend engineer",
        "timezone": "Africa/Cairo",
        "languages": ["Arabic", "English"],
    }
    assert got["rates"]["hourly"] == 45.5
    assert got["rates"]["minimumProject"] == 300
    assert got["rates"]["currency"] == "EGP"
    assert got["notifications"]["payments"] is False
    assert got["notifications"]["newMatches"] is True
    assert got["privacy"] == {"publicProfile": False, "showEarnings": True, "searchable": False}
    provider.refresh_from_db()
    assert provider.name == "Ada Dev" and provider.hourly_rate_amount == Decimal("45.50")
    assert FreelancerPreferences.objects.get(user=user).minimum_project_amount == Decimal("300")
    assert PrivacySettings.objects.get(user=user).profile_visibility == "private"


def test_partial_patch_keeps_other_values(db):
    user = UserFactory()
    client = _auth(user)
    client.patch(URL, {"profile": {"headline": "One"}}, format="json")
    client.patch(URL, {"notifications": {"newMatches": False}}, format="json")
    got = _data(client.get(URL))
    assert got["profile"]["headline"] == "One"
    assert got["notifications"]["newMatches"] is False


def test_language_level_survives_a_save(db):
    user = UserFactory()
    ProfileSettings.objects.create(user=user, languages=[{"name": "Arabic", "level": "native"}])
    _auth(user).patch(URL, {"profile": {"languages": ["Arabic", "French"]}}, format="json")
    langs = ProfileSettings.objects.get(user=user).languages
    assert {"name": "Arabic", "level": "native"} in langs
    assert {"name": "French", "level": ""} in langs


@pytest.mark.parametrize(
    "body",
    [
        {"rates": {"hourly": "0"}},
        {"rates": {"hourly": "-5"}},
        {"rates": {"minimumProject": "-1"}},
        {"rates": {"minimumProject": "99999999999"}},
        {"profile": {"displayName": "   "}},
        {"profile": {"timezone": "Mars/Base"}},
        {"profile": {"languages": ["x"] * 21}},
        {"notifications": {"payments": "maybe"}},
        {"payouts": {"account": "EG00 1234"}},
        {"unknown": 1},
    ],
)
def test_bad_input_is_400_and_nothing_changes(db, body):
    user = UserFactory()
    _provider(user)
    client = _auth(user)
    before = _data(client.get(URL))
    assert client.patch(URL, body, format="json").status_code == 400
    assert _data(client.get(URL)) == before


def test_hourly_rate_needs_a_provider_profile(db):
    user = UserFactory()
    resp = _auth(user).patch(URL, {"rates": {"hourly": "20"}}, format="json")
    assert resp.status_code == 400


def test_payouts_cannot_be_changed_here(db):
    user = UserFactory()
    client = _auth(user)
    resp = client.patch(URL, {"payouts": {"account": "X"}}, format="json")
    assert resp.status_code == 400
    assert _data(client.get(URL))["payouts"]["account"] == ""


def test_one_user_cannot_change_another(db):
    a, b = UserFactory(), UserFactory()
    _auth(a).patch(URL, {"profile": {"headline": "A only"}}, format="json")
    assert _data(_auth(b).get(URL))["profile"]["headline"] != "A only"
