"""M2: talent discovery, offering profile, catalog, skill ontology, availability/capacity."""

import pytest

pytestmark = pytest.mark.integration


@pytest.fixture
def taxonomy(db):
    from django.core.management import call_command

    call_command("seed_taxonomy")


@pytest.fixture
def provider(db, taxonomy):
    from apps.skills.models import Skill
    from apps.talent.models import AvailabilityPlan, ProfileVisibility, Provider, ProviderSkill
    from tests.factories import UserFactory

    owner = UserFactory(role="freelancer")
    p = Provider.objects.create(
        owner_user=owner,
        provider_type="expert",
        slug="yousef-amin",
        name="Yousef Amin",
        headline="Growth engineer",
        title="Growth Engineer",
        location="Cairo, EG",
        rating=4.9,
        review_count=128,
        completed_projects=74,
        success_rate=98,
        availability="available",
        capacity_pct=40,
        verification_level="identity",
        visibility=ProfileVisibility.MARKETPLACE,
        engagement_types=["consultation", "solution"],
        outcomes=["+18% activation"],
        hourly_rate_amount=95,
        currency="USD",
    )
    ProviderSkill.objects.create(
        provider=p, skill=Skill.objects.get(name="Next.js"), level="expert"
    )
    AvailabilityPlan.objects.create(provider=p, hours_per_week=40)
    return p


def test_provider_list_public(api_client, provider):
    resp = api_client.get("/api/v1/providers")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    results = body["data"]["results"]
    assert len(results) == 1
    card = results[0]
    # Frontend Provider contract keys.
    assert set(card.keys()) == {
        "id",
        "name",
        "nameAr",
        "headline",
        "headlineAr",
        "type",
        "avatarUrl",
        "location",
        "timezone",
        "skills",
        "rating",
        "reviewCount",
        "completedProjects",
        "successRate",
        "hourlyRate",
        "startingPrice",
        "availability",
        "capacityPct",
        "verification",
        "matchScore",
        "matchReasons",
        "engagementTypes",
        "outcomes",
    }
    assert card["type"] == "expert"
    assert card["hourlyRate"] == {"amount": 95.0, "currency": "USD"}
    assert "Next.js" in card["skills"]


def test_provider_list_filters_by_type(api_client, provider):
    assert len(api_client.get("/api/v1/providers?type=expert").json()["data"]["results"]) == 1
    assert len(api_client.get("/api/v1/providers?type=agency").json()["data"]["results"]) == 0


def test_private_provider_not_discoverable(api_client, provider, db):
    from apps.talent.models import ProfileVisibility, Provider

    Provider.objects.filter(pk=provider.pk).update(visibility=ProfileVisibility.PRIVATE)
    assert len(api_client.get("/api/v1/providers").json()["data"]["results"]) == 0


def test_talent_profile_detail(api_client, provider):
    resp = api_client.get(f"/api/v1/offerings/talent/{provider.slug}")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["slug"] == "yousef-amin"
    assert data["providerType"] == "expert"
    assert "availabilityDetail" in data and "rates" in data
    assert data["rates"][0]["price"] == {"amount": 95.0, "currency": "USD"}


def test_skills_catalog_from_ontology(api_client, taxonomy):
    resp = api_client.get("/api/v1/skills")
    names = resp.json()["data"]["results"]
    assert "React" in names and "Python" in names


def test_catalog_shells_return_empty_pages(api_client, db):
    for path in (
        "/api/v1/services",
        "/api/v1/solutions",
        "/api/v1/teams",
        "/api/v1/reviews",
        "/api/v1/proof-of-work",
    ):
        body = api_client.get(path).json()["data"]
        assert body == {"count": 0, "next": None, "previous": None, "results": []}
