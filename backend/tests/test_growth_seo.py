"""Spec 15 tasks 1-4: page meta feed, sitemap index split by kind, programmatic landing rule."""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from apps.growth import seo
from apps.marketplace.models import Service, ServicePackage, ServiceStatus, Solution
from apps.skills.models import Skill
from apps.talent.models import ProfileVisibility, Provider, ProviderSkill
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}


@pytest.fixture(autouse=True)
def _cfg(settings):
    settings.SITE_PUBLIC_URL = "https://site.example.test"
    settings.SEO_MIN_PROVIDERS_FOR_LANDING = 3
    settings.SEO_SITEMAP_PAGE_SIZE = 45000


def _provider(slug, location="Cairo, EG", **kw):
    defaults = dict(
        owner_user=UserFactory(role="freelancer"), provider_type="freelancer", slug=slug,
        name=slug.title(), name_ar="اسم " + slug, headline="Growth", location=location,
        visibility=ProfileVisibility.MARKETPLACE, about="About <b>me</b> text",
    )  # fmt: skip
    return Provider.objects.create(**{**defaults, **kw})


@pytest.fixture
def skill(db):
    return Skill.objects.create(key="react", name="React")


def _get(client, path):
    return client.get(path)


# ── meta ─────────────────────────────────────────────────────────────────────
def test_talent_meta_has_title_description_path_and_breadcrumbs(api_client):
    _provider("ada")
    data = _get(api_client, "/api/v1/seo/meta/talent/ada").json()["data"]
    assert data["title"] == "Ada — Growth"
    assert data["description"] == "About me text"  # tags stripped
    assert data["path"] == "/talent/ada" and data["noindex"] is False
    assert [c["path"] for c in data["breadcrumbs"]] == ["/", "/talent", "/talent/ada"]
    assert data["entity"]["type"] == "Person"


def test_meta_follows_the_requested_language(api_client):
    _provider("ada")
    data = _get(api_client, "/api/v1/seo/meta/talent/ada?lang=ar").json()["data"]
    assert data["title"].startswith("اسم ada")
    assert data["breadcrumbs"][0]["name"] == "الرئيسية"


def test_hidden_and_unpublished_pages_have_no_meta(api_client):
    _provider("secret", visibility=ProfileVisibility.PRIVATE)
    suspended = _provider("gone")
    suspended.owner_user.status = "suspended"
    suspended.owner_user.save()
    provider = _provider("ok")
    Service.objects.create(
        provider=provider, slug="draft-svc", title="D", status=ServiceStatus.DRAFT
    )
    for path in (
        "talent/secret",
        "talent/gone",
        "service/draft-svc",
        "solution/nope",
        "team/not-a-uuid",
    ):
        assert _get(api_client, f"/api/v1/seo/meta/{path}").status_code == 404


def test_service_meta_offers_price_only_from_real_packages(api_client):
    provider = _provider("ada")
    svc = Service.objects.create(
        provider=provider, slug="seo-audit", title="SEO Audit", summary="An audit",
        status=ServiceStatus.PUBLISHED, rating=4.9, review_count=40,
    )  # fmt: skip
    data = _get(api_client, "/api/v1/seo/meta/service/seo-audit").json()["data"]
    assert data["entity"]["priceFrom"] == ""
    ServicePackage.objects.create(
        service=svc, tier="basic", name="B", price_amount=300, delivery_days=5, revisions=1
    )
    ServicePackage.objects.create(
        service=svc, tier="standard", name="S", price_amount=800, delivery_days=5, revisions=1
    )
    data = _get(api_client, "/api/v1/seo/meta/service/seo-audit").json()["data"]
    assert data["entity"]["priceFrom"] == "300.00"
    # No rating fields at all: the counters on Service are not verified reviews.
    assert "rating" not in str(data).lower()


def test_meta_query_count(api_client, django_assert_max_num_queries):
    _provider("ada")
    with django_assert_max_num_queries(6):
        _get(api_client, "/api/v1/seo/meta/talent/ada")


def test_meta_image_is_the_provider_avatar_or_empty(api_client):
    """Spec 15 task 1: og:image per entity. No avatar means "" so the page uses the site default."""
    provider = _provider("ada")
    Service.objects.create(
        provider=provider, slug="seo-audit", title="SEO Audit", status=ServiceStatus.PUBLISHED
    )
    assert _get(api_client, "/api/v1/seo/meta/talent/ada").json()["data"]["image"] == ""
    assert _get(api_client, "/api/v1/seo/meta/service/seo-audit").json()["data"]["image"] == ""
    owner = provider.owner_user
    owner.avatar = "avatars/ada.png"
    owner.save(update_fields=["avatar"])
    url = _get(api_client, "/api/v1/seo/meta/talent/ada").json()["data"]["image"]
    assert url.startswith("https://site.example.test/") and url.endswith("avatars/ada.png")
    svc = _get(api_client, "/api/v1/seo/meta/service/seo-audit").json()["data"]["image"]
    assert svc == url


# ── sitemap ──────────────────────────────────────────────────────────────────
def _locs(xml):
    return [
        e.text for e in ET.fromstring(xml).iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
    ]


def test_index_lists_one_file_per_kind_and_parts_list_urls(api_client):
    _provider("ada")
    provider = Provider.objects.get(slug="ada")
    Service.objects.create(provider=provider, slug="svc", title="S", status=ServiceStatus.PUBLISHED)
    Solution.objects.create(slug="sol", title="Sol", status=ServiceStatus.PUBLISHED)
    resp = _get(api_client, "/api/v1/seo/sitemap.xml")
    assert resp.status_code == 200 and "xml" in resp["Content-Type"]
    index = _locs(resp.content)
    assert "https://site.example.test/sitemaps/pages/1" in index
    assert "https://site.example.test/sitemaps/talent/1" in index
    assert "https://site.example.test/sitemaps/services/1" in index
    assert "https://site.example.test/sitemaps/solutions/1" in index
    assert not any("/teams/" in loc for loc in index)  # empty kinds are not listed

    talent = _locs(_get(api_client, "/api/v1/seo/sitemap/talent/1").content)
    assert talent == ["https://site.example.test/talent/ada"]
    body = _get(api_client, "/api/v1/seo/sitemap/talent/1").content.decode()
    assert 'hreflang="ar" href="https://site.example.test/talent/ada?lang=ar"' in body
    assert 'hreflang="x-default"' in body


def test_sitemap_excludes_private_suspended_and_unpublished(api_client):
    _provider("public")
    _provider("private", visibility=ProfileVisibility.PRIVATE)
    _provider("matching", visibility=ProfileVisibility.MATCHING_ONLY)
    gone = _provider("suspended")
    gone.owner_user.status = "suspended"
    gone.owner_user.save()
    pub = Provider.objects.get(slug="public")
    Service.objects.create(provider=pub, slug="live", title="L", status=ServiceStatus.PUBLISHED)
    for status in ("draft", "review", "paused", "archived"):
        Service.objects.create(provider=pub, slug=f"s-{status}", title="x", status=status)
    everything = " ".join(
        " ".join(_locs(_get(api_client, f"/api/v1/seo/sitemap/{k}/1").content))
        for k in ("talent", "services")
    )
    assert "/talent/public" in everything and "/services/live" in everything
    for hidden in (
        "private",
        "matching",
        "suspended",
        "s-draft",
        "s-review",
        "s-paused",
        "s-archived",
    ):
        assert f"/{hidden}" not in everything


def test_unknown_kind_or_empty_page_is_404(api_client):
    assert _get(api_client, "/api/v1/seo/sitemap/secrets/1").status_code == 404
    assert _get(api_client, "/api/v1/seo/sitemap/talent/1").status_code == 404  # nothing listed
    assert _get(api_client, "/api/v1/seo/sitemap/pages/2").status_code == 404
    assert _get(api_client, "/api/v1/seo/sitemap/pages/1").status_code == 200


def test_big_kinds_split_into_several_files(api_client, settings):
    settings.SEO_SITEMAP_PAGE_SIZE = 2
    for i in range(5):
        _provider(f"p{i}")
    index = _locs(_get(api_client, "/api/v1/seo/sitemap.xml").content)
    assert [u for u in index if "/talent/" in u] == [
        f"https://site.example.test/sitemaps/talent/{n}" for n in (1, 2, 3)
    ]
    sizes = [
        len(_locs(_get(api_client, f"/api/v1/seo/sitemap/talent/{n}").content)) for n in (1, 2, 3)
    ]
    assert sizes == [2, 2, 1]


def test_sitemap_query_count_does_not_grow_with_rows(api_client, django_assert_max_num_queries):
    for i in range(20):
        _provider(f"p{i}")
    with django_assert_max_num_queries(25):
        _get(api_client, "/api/v1/seo/sitemap.xml")
    with django_assert_max_num_queries(4):
        _get(api_client, "/api/v1/seo/sitemap/talent/1")


def test_static_paths_are_all_real_pages_in_the_route_matrix():
    matrix = Path(__file__).resolve().parents[2] / "docs" / "route-matrix.md"
    if not matrix.exists():
        pytest.skip("docs/route-matrix.md is not available in this checkout")
    status = dict(re.findall(r"^\| `([^`]+)` \| `[^`]+` \| (\w+) \|", matrix.read_text(), re.M))
    for path in seo.STATIC_PUBLIC_PATHS:
        assert status.get(path) == "real", f"{path} is {status.get(path)!r} in the route matrix"
    private = ("/admin", "/account", "/settings", "/client", "/freelancer", "/business", "/finance")
    assert not [p for p in seo.STATIC_PUBLIC_PATHS if p.startswith(private)]


# ── programmatic landing rule ────────────────────────────────────────────────
def test_landing_rule_threshold_is_exact():
    assert seo.landing_decision(2) == {
        "indexable": False, "robots": "noindex, nofollow", "providers": 2, "minimum": 3,
    }  # fmt: skip
    assert seo.landing_decision(3)["indexable"] is True
    assert seo.landing_decision(3)["robots"] == "index, follow"
    assert seo.landing_decision(0)["indexable"] is False


def test_landing_needs_three_visible_providers_to_be_indexable_and_listed(api_client, skill):
    for i in range(2):
        ProviderSkill.objects.create(provider=_provider(f"a{i}"), skill=skill)
    page = _get(api_client, "/api/v1/seo/landing/react/cairo").json()["data"]
    assert page["providerCount"] == 2 and page["indexable"] is False
    assert page["robots"] == "noindex, nofollow"
    assert "/hire/react/cairo" not in " ".join(
        _locs(_get(api_client, "/api/v1/seo/sitemap.xml").content)
    )
    assert _get(api_client, "/api/v1/seo/sitemap/landing/1").status_code == 404

    ProviderSkill.objects.create(provider=_provider("a2"), skill=skill)
    page = _get(api_client, "/api/v1/seo/landing/react/cairo").json()["data"]
    assert page["providerCount"] == 3 and page["indexable"] is True
    assert page["skill"]["name"] == "React" and page["city"]["name"] == "Cairo"
    assert {p["slug"] for p in page["providers"]} == {"a0", "a1", "a2"}
    landing = _locs(_get(api_client, "/api/v1/seo/sitemap/landing/1").content)
    assert landing == ["https://site.example.test/hire/react/cairo"]


def test_hidden_providers_do_not_count_toward_the_threshold(api_client, skill):
    for i in range(2):
        ProviderSkill.objects.create(provider=_provider(f"v{i}"), skill=skill)
    ProviderSkill.objects.create(
        provider=_provider("hidden", visibility=ProfileVisibility.PRIVATE), skill=skill
    )
    page = _get(api_client, "/api/v1/seo/landing/react/cairo").json()["data"]
    assert page["providerCount"] == 2 and page["indexable"] is False
    assert "hidden" not in str(page["providers"])


def test_unknown_landing_is_empty_and_noindex(api_client):
    page = _get(api_client, "/api/v1/seo/landing/nothing/nowhere").json()["data"]
    assert page["providerCount"] == 0 and page["indexable"] is False and page["providers"] == []


# ── service category x industry pages (spec 15 task 4) ───────────────────────
def _sector(count, *, industry, category, prefix="s", **provider_kw):
    for i in range(count):
        prov = _provider(f"{prefix}{i}", **provider_kw)
        prov.industries.add(industry)
        Service.objects.create(
            provider=prov, slug=f"{prefix}-svc-{i}", title=f"Svc {i}", category=category,
            status=ServiceStatus.PUBLISHED,
        )  # fmt: skip


@pytest.fixture
def sector_rows(db):
    from apps.marketplace.models import ServiceCategory
    from apps.skills.models import Industry

    cat = ServiceCategory.objects.create(key="design", name="Design")
    ind = Industry.objects.create(key="health", name="Health")
    return cat, ind


def test_sector_page_below_threshold_is_noindex_and_not_in_the_sitemap(api_client, sector_rows):
    cat, ind = sector_rows
    _sector(2, industry=ind, category=cat)
    page = _get(api_client, "/api/v1/seo/sector/design/health").json()["data"]
    assert page["providerCount"] == 2 and page["indexable"] is False
    assert page["robots"] == "noindex, nofollow"
    assert len(page["services"]) == 2  # the page exists for users, it is only kept out of search
    assert _get(api_client, "/api/v1/seo/sitemap/sectors/1").status_code == 404
    assert "/services/for/" not in " ".join(
        _locs(_get(api_client, "/api/v1/seo/sitemap.xml").content)
    )


def test_sector_page_at_threshold_is_indexable_and_listed(api_client, sector_rows):
    cat, ind = sector_rows
    _sector(3, industry=ind, category=cat)
    page = _get(api_client, "/api/v1/seo/sector/design/health").json()["data"]
    assert page["providerCount"] == 3 and page["indexable"] is True
    assert page["robots"] == "index, follow"
    assert page["category"]["name"] == "Design" and page["industry"]["name"] == "Health"
    assert page["path"] == "/services/for/design/health"
    locs = _locs(_get(api_client, "/api/v1/seo/sitemap/sectors/1").content)
    assert locs == ["https://site.example.test/services/for/design/health"]


def test_sector_hidden_providers_and_unpublished_services_do_not_count(api_client, sector_rows):
    cat, ind = sector_rows
    _sector(2, industry=ind, category=cat)
    _sector(1, industry=ind, category=cat, prefix="h", visibility=ProfileVisibility.PRIVATE)
    draft = _provider("draft")
    draft.industries.add(ind)
    Service.objects.create(
        provider=draft, slug="draft-svc", title="D", category=cat, status=ServiceStatus.DRAFT
    )
    page = _get(api_client, "/api/v1/seo/sector/design/health").json()["data"]
    assert page["providerCount"] == 2 and page["indexable"] is False
    assert "Svc" in str(page["services"]) and "draft-svc" not in str(page["services"])


def test_unknown_sector_is_empty_and_noindex(api_client):
    page = _get(api_client, "/api/v1/seo/sector/nothing/nowhere").json()["data"]
    assert page["providerCount"] == 0 and page["indexable"] is False and page["services"] == []


def test_city_slug():
    assert seo.city_of("Cairo, EG") == "cairo"
    assert seo.city_of("  New Cairo ,Egypt") == "new-cairo"
    assert seo.city_of("") == ""
