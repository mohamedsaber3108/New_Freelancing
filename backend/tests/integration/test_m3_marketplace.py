"""M3: service creation/publish, catalog lists, offering detail, provider.services linkage."""

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tests.factories import UserFactory

pytestmark = pytest.mark.integration


def _client_for(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


@pytest.fixture
def freelancer_provider(db):
    from apps.talent.models import ProfileVisibility, Provider

    user = UserFactory(role="freelancer")
    provider = Provider.objects.create(
        owner_user=user,
        provider_type="freelancer",
        slug="dev-one",
        name="Dev One",
        title="Full-stack dev",
        visibility=ProfileVisibility.MARKETPLACE,
        rating=4.7,
        review_count=10,
        response_time="2h",
    )
    return user, provider


def test_create_and_publish_service(freelancer_provider):
    user, provider = freelancer_provider
    c = _client_for(user)
    # Create draft.
    resp = c.post(
        "/api/v1/freelancer/services/save",
        {
            "title": "Next.js Landing Page",
            "description": "Fast marketing pages",
            "skills": ["Next.js"],
            "deliverables": ["Design", "Build"],
        },
        format="json",
    )
    assert resp.status_code == 200
    svc = resp.json()["data"]
    assert svc["status"] == "draft"
    assert svc["slug"] == "nextjs-landing-page"
    # Not published → not in public catalog yet.
    assert len(c.get("/api/v1/services").json()["data"]["results"]) == 0
    # Publish.
    # "Publish" now sends the service for staff review (SV-01); it stays hidden.
    pub = c.post(
        "/api/v1/freelancer/services/save", {"id": svc["id"], "status": "published"}, format="json"
    )
    assert pub.json()["data"]["status"] == "review"
    assert len(c.get("/api/v1/services").json()["data"]["results"]) == 0


def test_published_service_in_public_catalog(freelancer_provider, db):
    user, provider = freelancer_provider
    from apps.marketplace.models import Service, ServicePackage, ServiceStatus

    svc = Service.objects.create(
        provider=provider,
        slug="seo-audit",
        title="SEO Audit",
        status=ServiceStatus.PUBLISHED,
        engagement_type="service",
        outcome="+traffic",
        rating=4.8,
        review_count=5,
    )
    ServicePackage.objects.create(
        service=svc, tier="basic", name="Basic", price_amount=300, delivery_days=5, revisions=1
    )
    api = APIClient()
    resp = api.get("/api/v1/services")
    results = resp.json()["data"]["results"]
    assert len(results) == 1
    card = results[0]
    assert set(card.keys()) == {
        "id",
        "title",
        "titleAr",
        "summary",
        "category",
        "providerId",
        "price",
        "deliveryDays",
        "rating",
        "reviewCount",
        "engagementType",
        "outcome",
    }
    assert card["price"] == {"amount": 300.0, "currency": "USD"}
    assert card["deliveryDays"] == 5


def test_service_offering_detail(freelancer_provider, db):
    user, provider = freelancer_provider
    from apps.marketplace.models import Service, ServiceAddon, ServicePackage, ServiceStatus

    svc = Service.objects.create(
        provider=provider,
        slug="brand-kit",
        title="Brand Kit",
        status=ServiceStatus.PUBLISHED,
        summary="Logo + guidelines",
    )
    ServicePackage.objects.create(
        service=svc,
        tier="standard",
        name="Standard",
        price_amount=800,
        delivery_days=10,
        revisions=3,
        deliverables=["Logo", "Guide"],
    )
    ServiceAddon.objects.create(service=svc, label="Rush", price_amount=200, delivery_days=2)
    api = APIClient()
    resp = api.get("/api/v1/offerings/service/brand-kit")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["slug"] == "brand-kit"
    assert data["provider"]["name"] == "Dev One"
    assert len(data["packages"]) == 1
    assert data["packages"][0]["id"] == "standard"
    assert data["packages"][0]["price"] == {"amount": 800.0, "currency": "USD"}
    assert len(data["addons"]) == 1
    assert "customization" in data


def test_provider_services_appear_in_talent_profile(freelancer_provider, db):
    user, provider = freelancer_provider
    from apps.marketplace.models import Service, ServicePackage, ServiceStatus

    svc = Service.objects.create(
        provider=provider, slug="api-build", title="API Build", status=ServiceStatus.PUBLISHED
    )
    ServicePackage.objects.create(
        service=svc, tier="basic", name="Basic", price_amount=500, delivery_days=7
    )
    api = APIClient()
    profile = api.get(f"/api/v1/offerings/talent/{provider.slug}").json()["data"]
    assert any(s["slug"] == "api-build" for s in profile["services"])


def test_solutions_and_teams_public_lists(db):
    from apps.marketplace.models import ServiceStatus, Solution, Team, TeamMember

    Solution.objects.create(
        slug="mvp-launch",
        title="MVP Launch",
        problem="Need MVP",
        outcome="Launched",
        status=ServiceStatus.PUBLISHED,
        duration_weeks=8,
        price_from_amount=15000,
        confidence=90,
    )
    t = Team.objects.create(
        slug="squad-a",
        name="Squad A",
        focus="B2B SaaS",
        rating=4.9,
        availability="available",
        sprint_amount=12000,
        is_active=True,
    )
    TeamMember.objects.create(team=t, name="A", initials="A", role="PM", years=6)
    api = APIClient()
    sols = api.get("/api/v1/solutions").json()["data"]["results"]
    assert len(sols) == 1 and sols[0]["durationWeeks"] == 8
    teams = api.get("/api/v1/teams").json()["data"]["results"]
    assert len(teams) == 1 and teams[0]["size"] == 1
    assert teams[0]["startingPrice"] == {"amount": 12000.0, "currency": "USD"}


def test_individual_client_cannot_create_service(db):
    client_user = UserFactory(role="individual_client")
    from apps.talent.models import Provider

    Provider.objects.create(
        owner_user=client_user, provider_type="freelancer", slug="c-prov", name="C"
    )
    resp = _client_for(client_user).post(
        "/api/v1/freelancer/services/save", {"title": "X"}, format="json"
    )
    assert resp.status_code == 403
