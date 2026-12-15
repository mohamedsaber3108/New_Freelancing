"""Spec 10 tasks 2, 4, 5: profile strength, opportunities feed over the index, saved searches."""

import pytest
from django.core.cache import cache
from django.test import override_settings

from apps.engagement.models import ClientRequest
from apps.platform import freelancer_alerts, freelancer_profile
from apps.platform.models import PlatformNotification, SavedSearch, SavedSearchHit
from apps.search import indexer
from apps.search.models import DocKind, SearchDocument
from apps.talent.models import AvailabilityPlan, PortfolioItem, SkillEvidence
from tests.factories import UserFactory
from tests.growth_helpers import client_for, make_provider

pytestmark = pytest.mark.integration

FEED = "/api/v1/freelancer/opportunities"


@pytest.fixture(autouse=True)
def _cache():
    cache.clear()
    yield
    cache.clear()


def make_request(owner, ref, title, problem="", status="matching", budget=""):
    return ClientRequest.objects.create(
        owner_user=owner, reference=ref, title=title, problem=problem, status=status, budget=budget
    )


# ── profile strength ────────────────────────────────────────────────────────────────────
def test_new_user_scores_zero_and_lists_every_action_biggest_first(db):
    data = freelancer_profile.strength(UserFactory())
    assert data["score"] == 0
    assert data["nextActions"][0] == "portfolio"  # weight 20
    assert len(data["items"]) == 8 and sum(i["weight"] for i in data["items"]) == 100


def test_each_fact_adds_its_own_weight(db):
    user = UserFactory()
    p = make_provider(
        user, "ali", ["React", "Node", "Go"], headline="Full stack", hourly_rate_amount=40
    )
    AvailabilityPlan.objects.create(provider=p, hours_per_week=30)
    PortfolioItem.objects.create(provider=p, title="Shop")
    ps = p.provider_skills.first()
    SkillEvidence.objects.create(provider_skill=ps, evidence_type="project", label="x")
    data = freelancer_profile.strength(user)
    done = {i["id"] for i in data["items"] if i["done"]}
    assert done == {"headline", "skills", "skill_evidence", "portfolio", "rates", "availability"}
    assert data["score"] == 15 + 15 + 15 + 20 + 10 + 5
    assert data["nextActions"] == ["photo", "verification"]


def test_strength_endpoint_is_scoped_to_the_caller(db):
    a, b = UserFactory(), UserFactory()
    make_provider(a, "a", headline="Full stack")
    assert client_for(a).get("/api/v1/freelancer/profile-strength").json()["score"] == 15
    assert client_for(b).get("/api/v1/freelancer/profile-strength").json()["score"] == 0


# ── opportunities feed ──────────────────────────────────────────────────────────────────
@pytest.fixture
def world(db):
    client_user, other_client = UserFactory(), UserFactory()
    me = UserFactory(role="freelancer")
    make_provider(me, "me", ["WordPress", "PHP"], availability="available")
    make_request(
        client_user,
        "R1",
        "WordPress shop fix",
        "Fix my WordPress shop. Budget 5,000",
        budget="5000",
    )
    make_request(client_user, "R2", "Logo needed", "Design a logo in Illustrator")
    make_request(client_user, "R3", "Draft WordPress", "WordPress plugin", status="draft")
    make_request(me, "R4", "My own WordPress job", "WordPress")
    return me, client_user


def test_flag_off_keeps_the_live_list(world):
    me, _ = world
    rows = client_for(me).get(FEED).json()["results"]
    assert {r["title"] for r in rows} == {
        "WordPress shop fix",
        "Logo needed",
        "My own WordPress job",
    }
    assert all(r["matchScore"] == 70 for r in rows)  # the old fixed score


@override_settings(FREELANCER_FEED_USE_INDEX=True)
def test_flag_on_without_documents_falls_back_to_live(world):
    me, _ = world
    assert SearchDocument.objects.filter(kind=DocKind.REQUEST).count() == 0
    assert len(client_for(me).get(FEED).json()["results"]) == 3


@override_settings(FREELANCER_FEED_USE_INDEX=True)
def test_index_feed_ranks_by_skills_and_hides_drafts_and_own(world, django_assert_max_num_queries):
    me, _ = world
    indexer.reindex("request")
    assert SearchDocument.objects.filter(kind="request", is_visible=True).count() == 3
    with django_assert_max_num_queries(12):
        rows = client_for(me).get(FEED).json()["results"]
    # A request that names no known skill is listed after the matches, with no skills reason.
    assert [r["title"] for r in rows] == ["WordPress shop fix", "Logo needed"]
    assert rows[1]["whyMatched"] == ["You have room for new work"]
    top = rows[0]
    assert top["matchScore"] == 60 + 15 + 15  # skills, availability, budget
    assert top["whyMatched"] == [
        "Matches your skills",
        "You have room for new work",
        "Budget meets your minimum",
    ]
    assert top["skills"] == ["wordpress"]


@override_settings(FREELANCER_FEED_USE_INDEX=True)
def test_unavailable_provider_is_flagged_not_hidden(world):
    me, _ = world
    me.providers.update(availability="unavailable")
    indexer.reindex("request")
    row = client_for(me).get(FEED).json()["results"][0]
    assert row["availabilityFit"]["fits"] is False
    assert "You have room for new work" not in row["whyMatched"]


@override_settings(FREELANCER_FEED_USE_INDEX=True)
def test_min_budget_preference_is_respected(world):
    from apps.platform.models import MatchPreferences

    me, _ = world
    MatchPreferences.objects.create(user=me, min_budget=9000)
    indexer.reindex("request")
    row = client_for(me).get(FEED).json()["results"][0]
    assert "Budget meets your minimum" not in row["whyMatched"]


@override_settings(SEARCH_INDEXING_ENABLED=True)
def test_request_changes_emit_a_search_event(db):
    from apps.core.models import OutboxEvent

    make_request(UserFactory(), "R9", "WordPress")
    assert OutboxEvent.objects.filter(
        event_type="search.entity_changed", aggregate_type="request"
    ).exists()


# ── saved searches ──────────────────────────────────────────────────────────────────────
SEARCHES = "/api/v1/freelancer/saved-searches"


def test_saved_search_crud_is_private(db):
    a, b = UserFactory(), UserFactory()
    ca, cb = client_for(a), client_for(b)
    created = ca.post(
        SEARCHES,
        {"name": "wp", "filters": {"skills": ["WordPress"], "junk": 1}, "alertMode": "instant"},
        format="json",
    )
    assert created.status_code == 201
    sid = created.json()["id"]
    assert created.json()["filters"] == {"skills": ["wordpress"]}
    assert cb.get(SEARCHES).json()["results"] == []
    assert cb.patch(f"{SEARCHES}/{sid}", {"active": False}, format="json").status_code == 404
    assert cb.delete(f"{SEARCHES}/{sid}").status_code == 404
    assert ca.patch(f"{SEARCHES}/{sid}", {"active": False}, format="json").json()["active"] is False
    assert ca.delete(f"{SEARCHES}/{sid}").json() == {"deleted": True}


@pytest.mark.parametrize(
    "body",
    [
        {"filters": {}},
        {"filters": {"skills": ["a"] * 11}},
        {"filters": {"minBudget": "lots"}},
        {"filters": {"query": "x"}, "alertMode": "sms"},
    ],
)
def test_saved_search_validation(db, body):
    assert client_for(UserFactory()).post(SEARCHES, body, format="json").status_code == 400


def test_saved_search_limit(db):
    user = UserFactory()
    for i in range(freelancer_alerts.MAX_SEARCHES_PER_USER):
        SavedSearch.objects.create(user=user, filters={"query": str(i)})
    resp = client_for(user).post(SEARCHES, {"filters": {"query": "x"}}, format="json")
    assert resp.status_code == 400


@pytest.fixture
def alert_world(db):
    owner = UserFactory()
    strong = UserFactory(role="freelancer")
    make_provider(strong, "strong", ["WordPress"])
    weak = UserFactory(role="freelancer")
    make_provider(weak, "weak", ["WordPress"], availability="unavailable")
    SavedSearch.objects.create(user=strong, filters={"skills": ["wordpress"]}, alert_mode="instant")
    SavedSearch.objects.create(user=weak, filters={"skills": ["wordpress"]}, alert_mode="instant")
    SavedSearch.objects.create(user=owner, filters={"skills": ["wordpress"]}, alert_mode="instant")
    other = UserFactory()
    SavedSearch.objects.create(user=other, filters={"skills": ["figma"]}, alert_mode="instant")
    req = make_request(owner, "R1", "WordPress fix", "Fix it. Budget 3000", budget="3000")
    return owner, strong, weak, other, req


def test_strong_instant_match_notifies_now_and_the_rest_wait_for_the_digest(alert_world):
    owner, strong, weak, other, req = alert_world
    out = freelancer_alerts.match_new({"aggregate_id": str(req.uuid)})
    assert out == {"matched": 2, "instant": 1}  # owner's own search and the figma one are skipped
    assert PlatformNotification.objects.filter(
        user=strong, type="opportunity.strong_match"
    ).exists()
    assert not PlatformNotification.objects.filter(user=weak).exists()
    assert SavedSearchHit.objects.filter(delivered_at__isnull=True).count() == 1
    # Running the same event again sends nothing new.
    assert freelancer_alerts.match_new({"aggregate_id": str(req.uuid)}) == {
        "matched": 0,
        "instant": 0,
    }
    freelancer_alerts.send_digest({})
    assert PlatformNotification.objects.filter(user=weak, type="opportunity.digest").count() == 1
    assert SavedSearchHit.objects.filter(delivered_at__isnull=True).count() == 0
    assert freelancer_alerts.send_digest({}) == {"users": 0}


def test_inactive_search_and_closed_request_do_not_alert(alert_world):
    _, strong, _, _, req = alert_world
    SavedSearch.objects.filter(user=strong).update(active=False)
    ClientRequest.objects.filter(pk=req.pk).update(status="closed")
    assert freelancer_alerts.match_new({"aggregate_id": str(req.uuid)})["matched"] == 0


def test_min_budget_filter(db):
    assert (
        freelancer_alerts._filters_match(
            {"minBudget": 5000}, {"skills": [], "title": "t", "summary": "", "budgetText": "3000"}
        )
        is False
    )
    assert (
        freelancer_alerts._filters_match(
            {"minBudget": 5000}, {"skills": [], "title": "t", "summary": "", "budgetText": ""}
        )
        is True
    )  # an unknown budget is not a mismatch


@override_settings(FREELANCER_ALERTS_ENABLED=True)
def test_opening_a_request_emits_the_event_once(db):
    from apps.core.models import OutboxEvent

    r = make_request(UserFactory(), "R5", "WordPress", status="draft")
    assert not OutboxEvent.objects.filter(event_type="request.published").exists()
    r.status = "matching"
    r.save()
    r.title = "WordPress 2"
    r.save()
    assert OutboxEvent.objects.filter(event_type="request.published").count() == 1


def test_no_event_when_alerts_are_off(db):
    from apps.core.models import OutboxEvent

    make_request(UserFactory(), "R6", "WordPress")
    assert not OutboxEvent.objects.filter(event_type="request.published").exists()


def test_alert_engines_are_registered_and_subscribed():
    from apps.engine import registry, subscriptions

    assert registry.get("alerts.match_new").queue == "default"
    assert subscriptions.SUBSCRIPTIONS["request.published"] == ["alerts.match_new"]
    assert subscriptions.validate() == []


@override_settings(FREELANCER_FEED_USE_INDEX=True)
def test_request_with_only_other_skills_is_hidden(world):
    from apps.skills.models import Skill

    me, client_user = world
    Skill.objects.create(key="illustrator", name="Illustrator")
    cache.clear()
    indexer.reindex("request")
    titles = [r["title"] for r in client_for(me).get(FEED).json()["results"]]
    assert titles == ["WordPress shop fix"]
