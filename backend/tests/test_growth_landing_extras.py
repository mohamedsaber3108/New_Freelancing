"""Spec 15 task 4 / req 2.2: price statistics and help-centre FAQs on /hire/<skill>/<city>."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.helpcentre.models import ArticleStatus, HelpArticle
from apps.platform.models import PriceStat
from apps.skills.models import Skill, SkillCluster
from apps.talent.models import ProfileVisibility, Provider, ProviderSkill
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

URL = "/api/v1/seo/landing/react/cairo"


@pytest.fixture(autouse=True)
def _cfg(settings):
    settings.SEO_MIN_PROVIDERS_FOR_LANDING = 3
    settings.PRICE_STATS_MIN_SAMPLE = 10


@pytest.fixture
def skill():
    cluster = SkillCluster.objects.create(key="web-frontend", label="Web frontend")
    return Skill.objects.create(key="react", name="React", cluster=cluster)


def _providers(skill, count=1):
    for i in range(count):
        p = Provider.objects.create(
            owner_user=UserFactory(role="freelancer"),
            provider_type="freelancer",
            slug=f"p{i}",
            name=f"P{i}",
            headline="Dev",
            location="Cairo, EG",
            visibility=ProfileVisibility.MARKETPLACE,
        )
        ProviderSkill.objects.create(provider=p, skill=skill)


def _stat(scope, n, cluster="web-frontend", currency="USD"):
    return PriceStat.objects.create(
        skill_cluster=cluster,
        scope_size=scope,
        currency=currency,
        p25=Decimal("100"),
        p50=Decimal("200"),
        p75=Decimal("300"),
        n=n,
    )


def _faq(slug, status=ArticleStatus.PUBLISHED, category="faq", excerpt="Short answer.", staff=None):
    return HelpArticle.objects.create(
        slug=slug,
        category=category,
        title_en=f"Question {slug}?",
        title_ar=f"سؤال {slug}؟",
        excerpt_en=excerpt,
        excerpt_ar="إجابة قصيرة.",
        body_en="Body",
        status=status,
        published_by=staff if status == ArticleStatus.PUBLISHED else None,
    )


@pytest.fixture
def staff():
    return UserFactory(is_staff=True)


def _page(api_client):
    return api_client.get(URL).json()["data"]


def test_price_rows_need_the_minimum_sample_and_show_nothing_below_it(api_client, skill):
    _providers(skill)
    _stat("small", 9)
    page = _page(api_client)
    assert page["priceStats"]["available"] is False
    assert page["priceStats"]["rows"] == []
    assert "200" not in str(page["priceStats"])  # no figure leaks from a thin sample
    _stat("medium", 10)
    stats = _page(api_client)["priceStats"]
    assert stats["available"] is True
    assert [r["scope"] for r in stats["rows"]] == ["medium"]
    assert stats["rows"][0]["sample"] == 10 and stats["rows"][0]["p50"] == "200.00"
    assert stats["minSample"] == 10 and stats["cluster"] == "web-frontend"


def test_price_rows_are_sorted_by_scope_and_never_mix_currencies(api_client, skill):
    _providers(skill)
    _stat("large", 12)
    _stat("small", 15)
    _stat("small", 11, currency="EGP")
    rows = _page(api_client)["priceStats"]["rows"]
    assert [(r["currency"], r["scope"]) for r in rows] == [
        ("EGP", "small"),
        ("USD", "small"),
        ("USD", "large"),
    ]


def test_other_clusters_do_not_leak_into_the_page(api_client, skill):
    _providers(skill)
    _stat("small", 50, cluster="data-science")
    assert _page(api_client)["priceStats"]["available"] is False


def test_a_skill_without_a_cluster_uses_its_own_key(api_client):
    solo = Skill.objects.create(key="react", name="React")
    _providers(solo)
    _stat("small", 10, cluster="react")
    assert _page(api_client)["priceStats"]["available"] is True


def test_faqs_are_published_faq_articles_with_an_answer_only(api_client, skill, staff):
    _providers(skill)
    _faq("how-escrow-works", staff=staff)
    _faq("draft-one", status=ArticleStatus.DRAFT)
    _faq("other-category", category="billing", staff=staff)
    _faq("no-answer", excerpt="", staff=staff)
    faqs = _page(api_client)["faqs"]
    assert [f["slug"] for f in faqs] == ["how-escrow-works"]
    assert faqs[0]["questionEn"] == "Question how-escrow-works?"
    assert faqs[0]["answerAr"] == "إجابة قصيرة."


def test_at_most_six_faqs(api_client, skill, staff):
    _providers(skill)
    for i in range(8):
        _faq(f"q{i}", staff=staff)
    assert len(_page(api_client)["faqs"]) == 6


def test_an_unknown_landing_has_no_stats_and_no_faqs(api_client, staff):
    _faq("how-escrow-works", staff=staff)
    page = api_client.get("/api/v1/seo/landing/nothing/nowhere").json()["data"]
    assert page["priceStats"] is None and page["faqs"] == []
