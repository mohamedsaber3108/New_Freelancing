"""Every AllowAny view is listed in PUBLIC_VIEWS with a reason, is throttled, and has a body limit."""

import pytest
from django.conf import settings
from django.urls import get_resolver
from rest_framework.permissions import AllowAny
from rest_framework.test import APIClient
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle

from apps.core.public_views import PUBLIC_MAX_BODY_BYTES, PUBLIC_VIEWS, view_key

pytestmark = pytest.mark.security


def _api_view_classes(patterns=None):
    for p in patterns if patterns is not None else get_resolver().url_patterns:
        if hasattr(p, "url_patterns"):
            yield from _api_view_classes(p.url_patterns)
            continue
        cls = getattr(p.callback, "cls", None) or getattr(p.callback, "view_class", None)
        if cls is not None and hasattr(cls, "permission_classes"):
            yield cls


def _allow_any_views() -> dict:
    return {view_key(c): c for c in _api_view_classes() if AllowAny in c.permission_classes}


def test_every_allow_any_view_is_listed_with_a_reason():
    unlisted = sorted(set(_allow_any_views()) - set(PUBLIC_VIEWS))
    assert not unlisted, f"AllowAny views missing from PUBLIC_VIEWS: {unlisted}"


def test_registry_has_no_stale_entries_and_every_entry_has_a_reason():
    stale = sorted(set(PUBLIC_VIEWS) - set(_allow_any_views()))
    assert not stale, f"PUBLIC_VIEWS entries that are not AllowAny views: {stale}"
    assert all(len(reason.strip()) > 10 for reason in PUBLIC_VIEWS.values())


def test_every_public_view_is_throttled_by_anon_or_a_named_scope():
    import importlib

    from rest_framework.views import APIView

    # Test settings switch the default throttles off, so read the production default from base.
    base = importlib.import_module("config.settings.base").REST_FRAMEWORK
    default_has_anon = any("AnonRateThrottle" in path for path in base["DEFAULT_THROTTLE_CLASSES"])
    rates = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
    for key, cls in _allow_any_views().items():
        if cls.throttle_classes is APIView.throttle_classes:
            assert default_has_anon, f"{key} inherits no anon throttle"
            continue
        anon = any(issubclass(t, AnonRateThrottle) for t in cls.throttle_classes)
        scoped = any(issubclass(t, ScopedRateThrottle) for t in cls.throttle_classes) and (
            getattr(cls, "throttle_scope", None) in rates
        )
        assert anon or scoped, f"{key} has no anon or scoped throttle"


def test_contract_and_checkout_require_login():
    from apps.finance.views import CheckoutView, ContractView

    for cls in (ContractView, CheckoutView):
        assert AllowAny not in cls.permission_classes
        assert view_key(cls) not in PUBLIC_VIEWS
    client = APIClient()
    assert client.post("/api/v1/engagement/contract", {}, format="json").status_code == 401
    assert client.post("/api/v1/engagement/checkout", {}, format="json").status_code == 401


@pytest.mark.django_db
def test_public_view_rejects_a_body_over_64kb_and_accepts_small_ones():
    client = APIClient()
    big = "x" * (PUBLIC_MAX_BODY_BYTES + 1)
    resp = client.post("/api/v1/engagement/quote", {"base": 1, "pad": big}, format="json")
    assert resp.status_code == 413
    assert resp.json()["code"] == "PAYLOAD_TOO_LARGE"
    ok = client.post("/api/v1/engagement/quote", {"base": 1000, "currency": "USD"}, format="json")
    assert ok.status_code == 200


@pytest.mark.django_db
def test_private_views_are_not_limited_by_the_public_body_cap(auth_client):
    big = "x" * (PUBLIC_MAX_BODY_BYTES + 1)
    resp = auth_client.post("/api/v1/engagement/contract", {"quote": {}, "pad": big}, format="json")
    assert resp.status_code != 413
