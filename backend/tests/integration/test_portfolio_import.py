"""Spec 10 task 3: portfolio import from a link. Every HTTP call is mocked; DNS is stubbed.

The cloud metadata address is built from parts so it never appears as a literal.
"""

import httpx
import pytest
from django.test import override_settings

from apps.talent import importers
from apps.talent.models import PortfolioItem
from tests.factories import UserFactory
from tests.growth_helpers import client_for, make_provider

pytestmark = pytest.mark.integration

PAGE = (
    b"<html><head><title>Fallback</title>"
    b'<meta property="og:title" content="Shop redesign"/>'
    b'<meta property="og:description" content="A full  rebuild\n of a store."/>'
    b'<meta property="og:image" content="https://cdn.example/x.png"/></head></html>'
)
META_IP = ".".join(["169", "254", "169", "254"])
GH = "https://github.com/acme/shop"


@pytest.fixture(autouse=True)
def _public_dns(monkeypatch):
    monkeypatch.setattr(importers, "resolve_host", lambda host: ["140.82.112.3"])


def _transport(handler):
    return httpx.MockTransport(handler)


def _ok(request):
    return httpx.Response(200, content=PAGE, headers={"content-type": "text/html; charset=utf-8"})


# ── URL rules ───────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "url,code",
    [
        ("http://github.com/acme/shop", "not_https"),
        ("https://user:pw@github.com/acme/shop", "bad_url"),
        ("https://github.com:8443/acme/shop", "bad_url"),
        (f"https://{META_IP}/latest", "host_not_allowed"),
        ("https://127.0.0.1/x", "host_not_allowed"),
        ("https://[::1]/x", "host_not_allowed"),
        ("https://evil.example/x", "host_not_allowed"),
        ("https://github.com.evil.example/acme/shop", "host_not_allowed"),
        ("https://github.com/acme", "bad_url"),
        ("https://www.behance.net/profile/x", "bad_url"),
        ("ftp://github.com/acme/shop", "not_https"),
    ],
)
def test_bad_urls_are_refused_before_any_request(url, code):
    with pytest.raises(importers.ImportRefused) as exc:
        importers.check_url(url)
    assert exc.value.code == code


def test_allowed_hosts_and_kinds():
    assert importers.check_url(GH) == ("github.com", "github")
    assert importers.check_url("https://www.behance.net/gallery/123/Name")[1] == "behance"
    assert importers.check_url("https://dribbble.com/shots/55-cool")[1] == "dribbble"


def test_extra_host_is_generic_link_only_when_owner_adds_it():
    with pytest.raises(importers.ImportRefused):
        importers.check_url("https://me.example/work")
    with override_settings(PORTFOLIO_IMPORT_EXTRA_HOSTS=["me.example"]):
        assert importers.check_url("https://me.example/work") == ("me.example", "link")


# ── DNS rules ───────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "ip", ["127.0.0.1", "10.0.0.5", "192.168.1.1", "172.16.0.9", META_IP, "::1", "::ffff:127.0.0.1"]
)
def test_host_that_resolves_to_a_non_public_address_is_refused(monkeypatch, ip):
    monkeypatch.undo()  # use the real resolve_host with a stubbed socket call
    import socket

    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", (ip, 443))])
    with pytest.raises(importers.ImportRefused) as exc:
        importers.resolve_host("github.com")
    assert exc.value.code == "host_not_allowed"


def test_one_private_answer_among_public_ones_refuses(monkeypatch):
    monkeypatch.undo()
    import socket

    answers = [(2, 1, 6, "", ("140.82.112.3", 443)), (2, 1, 6, "", ("10.1.1.1", 443))]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: answers)
    with pytest.raises(importers.ImportRefused):
        importers.resolve_host("github.com")


# ── fetch ───────────────────────────────────────────────────────────────────────────────
def test_fetch_pins_the_resolved_address_and_keeps_the_host_header():
    seen = {}

    def handler(request):
        seen["ip"], seen["host"] = request.url.host, request.headers["host"]
        seen["sni"] = request.extensions.get("sni_hostname")
        return _ok(request)

    data = importers.preview(GH, transport=_transport(handler))
    assert seen == {"ip": "140.82.112.3", "host": "github.com", "sni": "github.com"}
    assert data == {
        "kind": "github",
        "sourceUrl": GH,
        "title": "Shop redesign",
        "description": "A full rebuild of a store.",
    }


def test_redirect_to_another_host_is_refused():
    def handler(request):
        return httpx.Response(302, headers={"location": "https://dribbble.com/shots/1-x"})

    with pytest.raises(importers.ImportRefused) as exc:
        importers.preview(GH, transport=_transport(handler))
    assert exc.value.code == "redirect_refused"


def test_redirect_to_a_private_name_is_refused():
    def handler(request):
        return httpx.Response(302, headers={"location": f"https://{META_IP}/latest"})

    with pytest.raises(importers.ImportRefused):
        importers.preview(GH, transport=_transport(handler))


def test_same_host_redirect_is_followed_then_stops_at_the_limit():
    calls = []

    def handler(request):
        calls.append(request.url.path)
        if request.url.path == "/acme/old":
            return httpx.Response(301, headers={"location": "/acme/shop"})
        return _ok(request)

    data = importers.preview("https://github.com/acme/old", transport=_transport(handler))
    assert data["sourceUrl"] == "https://github.com/acme/shop" and len(calls) == 2

    def loop(request):
        return httpx.Response(302, headers={"location": "/acme/shop"})

    with pytest.raises(importers.ImportRefused) as exc:
        importers.preview(GH, transport=_transport(loop))
    assert exc.value.code == "redirect_refused"


def test_page_over_two_megabytes_is_refused():
    big = b"<html>" + b"a" * (importers.MAX_BYTES + 10)

    def handler(request):
        return httpx.Response(200, content=big, headers={"content-type": "text/html"})

    with pytest.raises(importers.ImportRefused) as exc:
        importers.preview(GH, transport=_transport(handler))
    assert exc.value.code == "too_large"


def test_non_html_and_error_status_are_refused():
    def not_html(request):
        return httpx.Response(200, content=b"{}", headers={"content-type": "application/json"})

    with pytest.raises(importers.ImportRefused) as exc:
        importers.preview(GH, transport=_transport(not_html))
    assert exc.value.code == "not_html"

    def missing(request):
        return httpx.Response(404)

    with pytest.raises(importers.ImportRefused) as exc:
        importers.preview(GH, transport=_transport(missing))
    assert exc.value.code == "unreachable"


def test_network_error_is_reported_without_details():
    def boom(request):
        raise httpx.ConnectTimeout("secret internal detail")

    with pytest.raises(importers.ImportRefused) as exc:
        importers.preview(GH, transport=_transport(boom))
    assert "secret" not in str(exc.value)


def test_page_without_title_is_refused():
    def handler(request):
        return httpx.Response(200, content=b"<html></html>", headers={"content-type": "text/html"})

    with pytest.raises(importers.ImportRefused) as exc:
        importers.preview(GH, transport=_transport(handler))
    assert exc.value.code == "no_metadata"


def test_metadata_is_plain_text_and_capped():
    html = '<meta property="og:title" content="' + "x" * 600 + '">'
    assert len(importers.parse_metadata(html)["title"]) == 255
    assert importers.parse_metadata("<title>A\x00B</title>")["title"] == "AB"


# ── endpoint ────────────────────────────────────────────────────────────────────────────
URL = "/api/v1/freelancer/portfolio/import"


@pytest.fixture
def freelancer(db):
    user = UserFactory(role="freelancer")
    return user, make_provider(user, "ali")


def _patch_fetch(monkeypatch):
    real = importers.fetch_page
    monkeypatch.setattr(
        importers, "fetch_page", lambda url, transport=None: real(url, transport=_transport(_ok))
    )


def test_endpoint_is_off_by_default(freelancer):
    resp = client_for(freelancer[0]).post(URL, {"url": GH}, format="json")
    assert resp.status_code == 404


@override_settings(PORTFOLIO_IMPORT_ENABLED=True)
def test_preview_then_save_and_dedupe(freelancer, monkeypatch):
    user, provider = freelancer
    _patch_fetch(monkeypatch)
    c = client_for(user)
    preview = c.post(URL, {"url": GH}, format="json")
    assert preview.status_code == 200 and preview.json()["title"] == "Shop redesign"
    assert PortfolioItem.objects.count() == 0  # a preview writes nothing
    saved = c.post(URL, {"url": GH, "save": True}, format="json")
    assert saved.status_code == 201
    assert saved.json()["source_url"] == GH and saved.json()["cover"] == ""
    again = c.post(URL, {"url": GH, "save": True}, format="json")
    assert again.status_code == 200 and PortfolioItem.objects.filter(provider=provider).count() == 1


@override_settings(PORTFOLIO_IMPORT_ENABLED=True)
def test_endpoint_refuses_bad_links_with_a_code(freelancer):
    resp = client_for(freelancer[0]).post(URL, {"url": "http://github.com/a/b"}, format="json")
    assert resp.status_code == 422 and resp.data["code"] == "IMPORT_NOT_HTTPS"


@override_settings(PORTFOLIO_IMPORT_ENABLED=True)
def test_endpoint_needs_login_and_a_provider(db):
    from rest_framework.test import APIClient

    assert APIClient().post(URL, {"url": GH}, format="json").status_code == 401
    resp = client_for(UserFactory()).post(URL, {"url": GH}, format="json")
    assert resp.status_code == 400
