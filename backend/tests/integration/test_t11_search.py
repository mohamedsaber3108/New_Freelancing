"""T11 search: Arabic/English matching, visibility, pagination, input validation."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from apps.discovery.textnorm import normalize

pytestmark = pytest.mark.integration

URL = "/api/v1/discovery/search"


def _provider(slug, name, visibility="marketplace", **kw):
    from apps.talent.models import Provider

    return Provider.objects.create(
        provider_type="freelancer", slug=slug, name=name, visibility=visibility, **kw
    )


def _service(provider, slug, title, status="published", title_ar="", price=50, **kw):
    from apps.marketplace.models import Service, ServicePackage

    s = Service.objects.create(
        provider=provider, slug=slug, title=title, title_ar=title_ar, status=status, **kw
    )
    ServicePackage.objects.create(
        service=s, tier="basic", name="Basic", price_amount=price, delivery_days=3
    )
    return s


@pytest.fixture
def services(db):
    p = _provider("ali", "Ali")
    return [
        _service(p, "logo-ar", "تصميم شعارات", price=40, rating=4.5),
        _service(p, "logo-en", "Logo design", price=90, rating=3.0),
        _service(p, "draft", "Draft logo design", status="draft"),
        _service(p, "paused", "Paused logo design", status="paused"),
    ]


def _post(body):
    return APIClient().post(URL, body, format="json")


def test_normalize_arabic_forms():
    assert normalize("أحمد") == normalize("احمد") == normalize("إحمد")
    assert normalize("مدرسة") == normalize("مدرسه")
    assert normalize("مُصَمِّم") == normalize("مصمم")
    assert normalize("على") == normalize("علي")
    assert normalize("ABC ١٢٣") == "abc 123"


def test_arabic_query_matches_with_variant_spelling(services):
    # query spelled with hamza/diacritics/taa marbuta differences from the stored title
    resp = _post({"mode": "services", "query": "تَصميم شِعارات"})
    assert resp.status_code == 200
    titles = [i["title"] for i in resp.json()["data"]["items"]]
    assert titles == ["تصميم شعارات"]


def test_arabic_title_ar_field_and_multiword(services):
    from apps.marketplace.models import Service

    Service.objects.filter(slug="logo-en").update(title_ar="مصمم شعارات محترف")
    data = _post({"mode": "services", "query": "مصمم شعارات"}).json()["data"]
    assert [i["title"] for i in data["items"]] == ["Logo design"]


def test_english_match_is_case_insensitive_and_multiword(services):
    data = _post({"mode": "services", "query": "DESIGN logo"}).json()["data"]
    assert [i["title"] for i in data["items"]] == ["Logo design"]


def test_unpublished_services_never_returned(services):
    data = _post({"mode": "services"}).json()["data"]
    assert sorted(i["title"] for i in data["items"]) == ["Logo design", "تصميم شعارات"]
    assert data["totalInMode"] == 2


def test_private_provider_never_returned_by_text_search(db):
    _provider("pub", "Sara Designer", headline="logo expert")
    _provider("priv", "Sara Private", visibility="private", headline="logo expert")
    data = _post({"mode": "talent", "query": "sara"}).json()["data"]
    assert [i["title"] for i in data["items"]] == ["Sara Designer"]
    one = _post({"mode": "talent", "query": "private"}).json()["data"]
    assert one["items"] == []


def test_talent_match_not_cut_by_top_n_limit(db):
    for i in range(60):
        _provider(f"p{i}", f"Dev {i}", rating=5.0)
    _provider("needle", "Needle Person", rating=0)
    data = _post({"mode": "talent", "query": "needle", "pageSize": 5}).json()["data"]
    assert [i["title"] for i in data["items"]] == ["Needle Person"]


def test_pagination(services):
    p = services[0].provider
    for i in range(5):
        _service(p, f"extra{i}", f"Extra {i}")
    first = _post({"mode": "services", "pageSize": 3, "page": 1}).json()["data"]
    last = _post({"mode": "services", "pageSize": 3, "page": 3}).json()["data"]
    assert first["total"] == 7 and len(first["items"]) == 3 and first["hasMore"] is True
    assert len(last["items"]) == 1 and last["hasMore"] is False
    beyond = _post({"mode": "services", "pageSize": 3, "page": 9}).json()["data"]
    assert beyond["items"] == [] and beyond["total"] == 7


def test_filters_min_rating_and_max_price(services):
    data = _post({"mode": "services", "minRating": 4}).json()["data"]
    assert [i["title"] for i in data["items"]] == ["تصميم شعارات"]
    data = _post({"mode": "services", "maxPrice": 50}).json()["data"]
    assert [i["title"] for i in data["items"]] == ["تصميم شعارات"]


@pytest.mark.parametrize(
    "body",
    [
        {"mode": "nope"},
        {"mode": "services", "sort": "random"},
        {"query": "x" * 101},
        {"query": ["a"]},
        {"page": 0},
        {"page": "abc"},
        {"pageSize": 51},
        {"minRating": 9},
        {"maxPrice": -1},
        {"maxPrice": True},
        {"skills": "react"},
        {"skills": ["a"] * 21},
    ],
)
def test_bad_input_returns_400(db, body):
    assert _post(body).status_code == 400


def test_non_object_body_returns_400(db):
    assert _post([1, 2]).status_code == 400


def test_unified_get_validates_and_paginates(services):
    api = APIClient()
    assert api.get("/api/v1/search?type=services&page=x").status_code == 400
    assert api.get("/api/v1/search?type=bogus").status_code == 400
    ok = api.get("/api/v1/search?type=services&q=%D8%B4%D8%B9%D8%A7%D8%B1%D8%A7%D8%AA&pageSize=1")
    assert ok.status_code == 200
    assert ok.json()["data"]["total"] == 1


def test_services_query_count_does_not_grow_with_rows(services):
    with CaptureQueriesContext(connection) as small:
        _post({"mode": "services"})
    p = services[0].provider
    for i in range(10):
        _service(p, f"more{i}", f"More {i}")
    with CaptureQueriesContext(connection) as big:
        _post({"mode": "services"})
    assert len(big) <= len(small) + 1
