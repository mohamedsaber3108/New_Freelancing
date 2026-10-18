"""M4 integration: discovery search, engagement journey (analyze/reply/route/blueprint/matches)."""

import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.integration


@pytest.fixture
def seeded_corpus(db):
    from apps.skills.models import Industry, Skill
    from apps.talent.models import ProfileVisibility, Provider, ProviderSkill

    fintech = Industry.objects.create(key="fintech", name="Fintech")
    react = Skill.objects.create(key="react", name="React")
    node = Skill.objects.create(key="node", name="Node.js")

    p = Provider.objects.create(
        provider_type="freelancer",
        slug="ada",
        name="Ada Lovelace",
        headline="Senior React engineer",
        visibility=ProfileVisibility.MARKETPLACE,
        rating=4.9,
        review_count=25,
        completed_projects=50,
        success_rate=96,
        repeat_hire_rate=70,
        availability="available",
        hourly_rate_amount=90,
        currency="USD",
    )
    ProviderSkill.objects.create(provider=p, skill=react)
    ProviderSkill.objects.create(provider=p, skill=node)
    p.industries.add(fintech)

    hidden = Provider.objects.create(
        provider_type="freelancer",
        slug="hidden",
        name="Hidden Dev",
        visibility=ProfileVisibility.PRIVATE,
        rating=5.0,
        review_count=1,
    )
    return p, hidden


def test_discovery_search_talent_shape(seeded_corpus):
    api = APIClient()
    resp = api.post("/api/v1/discovery/search", {"mode": "talent", "query": "react"}, format="json")
    assert resp.status_code == 200
    data = resp.json()["data"]
    for key in (
        "items",
        "total",
        "totalInMode",
        "interpretation",
        "relaxedFilters",
        "fallbacks",
        "facetCounts",
    ):
        assert key in data
    assert data["total"] >= 1
    item = data["items"][0]
    for key in ("id", "kind", "title", "matchScore", "matchReasons", "rating", "price"):
        assert key in item
    assert item["kind"] == "talent"
    assert item["matchScore"] > 0


def test_discovery_search_excludes_private(seeded_corpus):
    api = APIClient()
    data = api.post("/api/v1/discovery/search", {"mode": "talent"}, format="json").json()["data"]
    names = [i["title"] for i in data["items"]]
    assert "Hidden Dev" not in names


def test_discovery_search_no_match_returns_fallbacks(db):
    api = APIClient()
    data = api.post(
        "/api/v1/discovery/search", {"mode": "talent", "query": "zzz-nonexistent"}, format="json"
    ).json()["data"]
    assert data["total"] == 0
    assert len(data["fallbacks"]) > 0
    for fb in data["fallbacks"]:
        assert set(fb.keys()) == {"id", "label", "body", "kind"}


def test_discovery_item_detail(seeded_corpus):
    provider = seeded_corpus[0]
    api = APIClient()
    resp = api.get(f"/api/v1/discovery/{provider.uuid}")
    assert resp.status_code == 200
    assert resp.json()["data"]["id"] == str(provider.uuid)


def test_engagement_analyze_returns_brief_and_turn(db):
    api = APIClient()
    resp = api.post(
        "/api/v1/engagement/analyze",
        {"text": "Build a React fintech dashboard in 6 weeks, budget $20000"},
        format="json",
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    brief, turn = data["brief"], data["turn"]
    assert brief["confidence"] > 0
    assert "_intent" not in brief  # internal field stripped? (it is kept in brief for routing)
    assert turn["role"] == "assistant"
    assert "at" in turn


def test_engagement_route_returns_options(db):
    api = APIClient()
    brief = {"goal": "build an app", "skills": ["React"], "budgetMax": 25000}
    resp = api.post("/api/v1/engagement/route", {"brief": brief}, format="json")
    assert resp.status_code == 200
    results = resp.json()["data"]["results"]
    assert len(results) >= 1
    assert any(o["recommended"] for o in results)


def test_engagement_blueprint_shape(db):
    api = APIClient()
    brief = {
        "goal": "Build a fintech platform",
        "skills": ["React", "Node.js"],
        "budgetMin": 20000,
        "budgetMax": 60000,
        "currency": "USD",
    }
    resp = api.post("/api/v1/engagement/blueprint", {"brief": brief, "path": "team"}, format="json")
    assert resp.status_code == 200
    bp = resp.json()["data"]
    for key in (
        "id",
        "title",
        "summary",
        "scope",
        "outOfScope",
        "deliverables",
        "roles",
        "teamSize",
        "milestones",
        "weeks",
        "budget",
        "risks",
        "dependencies",
        "acceptanceCriteria",
    ):
        assert key in bp
    assert bp["budget"]["currency"] == "USD"
    assert sum(m["payoutPct"] for m in bp["milestones"]) == 100
    assert bp["teamSize"] >= 1


def test_engagement_matches_shape(seeded_corpus):
    api = APIClient()
    brief = {"goal": "React work", "skills": ["React", "Node.js"], "budgetMax": 20000}
    resp = api.post("/api/v1/engagement/matches", {"brief": brief, "path": "talent"}, format="json")
    assert resp.status_code == 200
    results = resp.json()["data"]["results"]
    assert len(results) >= 1
    c = results[0]
    for key in (
        "id",
        "discoveryId",
        "name",
        "kind",
        "score",
        "why",
        "evidence",
        "relevantProjects",
        "outcomeHistory",
        "availability",
        "startWithinDays",
        "budgetFit",
        "risk",
        "rating",
        "reviewCount",
    ):
        assert key in c
    assert c["risk"]["level"] in ("low", "medium", "high")
    assert c["budgetFit"] in ("under", "within", "above")


def test_unified_search_get(seeded_corpus):
    api = APIClient()
    resp = api.get("/api/v1/search?type=talent&q=react")
    assert resp.status_code == 200
    assert resp.json()["data"]["total"] >= 1
