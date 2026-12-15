"""Spec 04 gap closing: SQL facet counts with a cache (5.3), embeddings health (task 5),
the match.invite notification consumer (6.4) and the gateway-worded 'why' line (design, step 6).

Runs on SQLite. The PostgreSQL statement for the facets is checked by shape here and run for real
only when DATABASE_URL points at PostgreSQL (skipped otherwise, like tests/test_search_engine.py).
"""

from datetime import timedelta

import pytest
from django.core.cache import cache
from django.db import connection
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.ai.models import AICall
from apps.discovery import search as discovery_search
from apps.discovery.models import InviteStatus, MatchRequest
from apps.platform.models import PlatformNotification
from apps.search import embeddings, facets, indexer, recruiter
from apps.search.models import SearchDocument
from apps.skills.models import Skill
from apps.talent.models import Provider, ProviderMember, ProviderSkill
from tests.ai_helpers import enable
from tests.factories import UserFactory
from tests.test_search_engine import (  # noqa: F401
    ENCODER,
    build_index,
    corpus,
    make_provider,
    search,
)
from tests.test_search_recruiter import _collecting, client_for, provider, start

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


# ── facet counts in SQL ──────────────────────────────────────────────────────
@pytest.fixture
def indexed(corpus):  # noqa: F811
    make_provider(
        "omar",
        "Omar Fathy",
        ["React", "Django"],
        location="Cairo, Egypt",
        languages=["Arabic"],
        rating=4.2,
    )
    make_provider(
        "lina",
        "Lina Saad",
        ["React"],
        location="Dubai, UAE",
        languages=["English"],
        rating=4.0,
    )
    build_index()
    docs = list(SearchDocument.objects.filter(kind="provider", is_visible=True))
    return docs, [d.card for d in docs], [str(d.card["id"]) for d in docs]


def test_sql_facet_counts_equal_the_python_counts(indexed):
    _, cards_, ids = indexed
    got = facets.count_in_sql("provider", ids)
    assert got == discovery_search._facets(cards_)
    assert got["skills"][0] == {"value": "React", "count": 3}
    assert got["countries"][0] == {"value": "Egypt", "count": 2}  # highest count first


def test_ties_are_ordered_by_value_in_both_paths(indexed):
    _, cards_, ids = indexed
    skills = [s["value"] for s in facets.count_in_sql("provider", ids)["skills"]]
    assert skills == ["React", "Django", "Node.js", "WordPress"]  # React 3, the rest 1 each, A-Z
    assert skills == [s["value"] for s in discovery_search._facets(cards_)["skills"]]


def test_facets_only_count_the_given_items_and_an_empty_list_runs_no_query(
    indexed, django_assert_num_queries
):
    _, _, ids = indexed
    omar = next(
        d for d in SearchDocument.objects.filter(kind="provider") if d.title == "Omar Fathy"
    )
    one = facets.count_in_sql("provider", [str(omar.card["id"])])
    assert {s["value"] for s in one["skills"]} == {"React", "Django"}
    assert one["countries"] == [{"value": "Egypt", "count": 1}]
    with django_assert_num_queries(0):
        empty = facets.count_in_sql("provider", [])
    assert empty == {"skills": [], "industries": [], "languages": [], "countries": []}


def test_sqlite_chunks_give_the_same_answer(indexed, monkeypatch):
    _, _, ids = indexed
    whole = facets.count_in_sql("provider", ids)
    monkeypatch.setattr(facets, "_SQLITE_CHUNK", 1)
    assert facets.count_in_sql("provider", ids) == whole


def test_non_provider_kinds_have_empty_facets(corpus):  # noqa: F811
    build_index()
    docs = SearchDocument.objects.filter(kind="service")
    ids = [str(d.card["id"]) for d in docs]
    assert ids
    assert facets.count_in_sql("service", ids) == discovery_search._facets([d.card for d in docs])


def test_indexed_search_response_has_the_same_facets_as_the_live_path(indexed):
    live = search({"mode": "talent"}).json()["data"]["facetCounts"]
    with override_settings(SEARCH_USE_INDEX=True):
        via_index = search({"mode": "talent"}).json()["data"]["facetCounts"]
    assert via_index == live and live["skills"]


def test_postgres_statement_has_four_group_bys_and_binds_two_values_each():
    sql = facets.sql_postgres()
    assert sql.count("GROUP BY") == 4 and sql.count("UNION ALL") == 3
    assert sql.count("%s") == 8 and "= ANY(%s::uuid[])" in sql
    assert "jsonb_typeof" in sql  # a scalar or missing facet must not raise


@pytest.mark.skipif(connection.vendor != "postgresql", reason="needs PostgreSQL: jsonb")
def test_postgres_facets_equal_the_python_counts(indexed):
    _, cards_, ids = indexed
    assert facets.count_in_sql("provider", ids) == discovery_search._facets(cards_)


@override_settings(SEARCH_FACET_CACHE_SECONDS=60)
def test_facets_are_cached_per_filter_hash_and_dropped_when_the_index_changes(
    indexed, django_assert_num_queries
):
    _, cards_, _ = indexed
    base = {"mode": "talent", "query": "", "page": 1}
    with django_assert_num_queries(1):
        first = facets.facet_counts("talent", "provider", base, cards_, "v1")
    with django_assert_num_queries(0):  # same filters; page, page size and sort do not count
        again = facets.facet_counts(
            "talent", "provider", {**base, "page": 3, "pageSize": 5, "sort": "rating"}, cards_, "v1"
        )
    assert again == first
    with django_assert_num_queries(1):  # other filters: other key
        facets.facet_counts("talent", "provider", {**base, "query": "react"}, cards_, "v1")
    with django_assert_num_queries(1):  # other ranking version: other key
        facets.facet_counts("talent", "provider", base, cards_, "v2")
    ali = Provider.objects.get(slug="ali")
    ProviderSkill.objects.create(
        provider=ali, skill=Skill.objects.get_or_create(key="vue", defaults={"name": "Vue"})[0]
    )
    assert indexer.index_entity("provider", ali.uuid) == "indexed"
    with django_assert_num_queries(1):  # the index changed: the old answer is gone
        fresh = facets.facet_counts("talent", "provider", base, cards_, "v1")
    assert {"value": "Vue", "count": 1} in fresh["skills"] and fresh != first


@override_settings(SEARCH_FACET_CACHE_SECONDS=60)
def test_deleting_a_document_drops_the_cached_facets(indexed):
    _, cards_, _ = indexed
    base = {"mode": "talent"}
    first = facets.facet_counts("talent", "provider", base, cards_, "v1")
    ali = Provider.objects.get(slug="ali")
    assert indexer.delete_document("provider", ali.uuid) == 1
    second = facets.facet_counts("talent", "provider", base, cards_, "v1")
    assert second["skills"] != first["skills"]  # Ali's skills no longer counted


def test_cache_off_means_a_query_every_time(indexed, django_assert_num_queries):
    _, cards_, _ = indexed
    for _ in range(2):
        with django_assert_num_queries(1):
            facets.facet_counts("talent", "provider", {"mode": "talent"}, cards_, "v1")


# ── embeddings health on the health endpoint ─────────────────────────────────
READY = "/api/v1/health/ready/"


def _ready():
    resp = APIClient().get(READY)
    return resp.status_code, resp.json()["data"]["checks"]


def test_health_reports_embeddings_off_by_default_and_runs_no_query_for_it(corpus):  # noqa: F811
    assert embeddings.health() == {
        "enabled": False,
        "state": "off",
        "encoder": None,
        "documents": 0,
        "embedded": 0,
    }
    assert _ready() == (200, {"database": "ok", "embeddings": "off"})


@override_settings(SEARCH_EMBEDDINGS_ENABLED=True)
def test_health_says_no_encoder_when_the_flag_is_on_but_nothing_loads(corpus):  # noqa: F811
    build_index()
    assert embeddings.health()["state"] == "no_encoder"
    assert _ready() == (200, {"database": "ok", "embeddings": "no_encoder"})  # readiness stays up


@override_settings(SEARCH_EMBEDDINGS_ENABLED=True, SEARCH_EMBEDDING_ENCODER=ENCODER)
def test_health_goes_from_partial_to_ok_as_documents_are_embedded(corpus):  # noqa: F811
    build_index()
    h = embeddings.health()
    assert h["state"] == "partial" and h["embedded"] == 0 and h["documents"] > 0
    assert _ready()[1]["embeddings"] == "partial"
    embeddings.embed_pending()
    assert embeddings.health()["state"] == "ok"
    assert _ready() == (200, {"database": "ok", "embeddings": "ok"})


def test_a_failing_embeddings_check_does_not_fail_readiness(monkeypatch):
    def boom():
        raise RuntimeError("index tables missing")

    monkeypatch.setattr(embeddings, "health", boom)
    assert _ready() == (200, {"database": "ok", "embeddings": "error"})


# ── match.invite -> notification ─────────────────────────────────────────────
def test_invite_event_becomes_a_matches_notification_for_each_invited_provider(
    django_capture_on_commit_callbacks,
):
    requester = UserFactory()
    for i in range(3):
        provider(i)
    with django_capture_on_commit_callbacks(execute=True):
        resp = start(client_for(requester))
    mr = MatchRequest.objects.get(uuid=resp.json()["data"]["id"])
    invites = list(mr.invites.select_related("provider__owner_user"))
    assert len(invites) == 3
    for inv in invites:
        n = PlatformNotification.objects.get(user=inv.provider.owner_user, type="match.invite")
        assert n.category == "matches" and n.entity == str(mr.uuid)
        assert n.data["requestId"] == str(mr.uuid) and n.data["path"] == "/freelancer/opportunities"
        assert n.data["deadline"] and n.title and n.body
    assert not PlatformNotification.objects.filter(user=requester, type="match.invite").exists()


def test_the_notification_leads_to_the_one_click_answer(django_capture_on_commit_callbacks):
    for i in range(2):
        provider(i)
    with django_capture_on_commit_callbacks(execute=True):
        resp = start(client_for(UserFactory()))
    mr = MatchRequest.objects.get(uuid=resp.json()["data"]["id"])
    invite = mr.invites.select_related("provider__owner_user").first()
    n = PlatformNotification.objects.get(user=invite.provider.owner_user, type="match.invite")
    answer = client_for(invite.provider.owner_user).post(
        f"/api/v1/discovery/match-requests/{n.data['requestId']}/respond",
        {"interested": True},
        format="json",
    )
    assert answer.status_code == 200 and answer.json()["data"]["status"] == "interested"


def _event(inv):
    return {
        "aggregate_id": str(inv.provider.uuid),
        "payload": {"request_uuid": str(inv.match_request.uuid), "deadline": "2030-01-01"},
    }


def test_notification_text_follows_the_users_language_and_is_sent_once():
    _, _, mr = _collecting(1)
    inv = mr.invites.select_related("provider__owner_user", "match_request").first()
    inv.provider.owner_user.locale = "ar"
    inv.provider.owner_user.save(update_fields=["locale"])
    assert recruiter.notify_invite(_event(inv)) == {"value": "notified", "recipients": 1}
    n = PlatformNotification.objects.get(user=inv.provider.owner_user, type="match.invite")
    assert n.title == recruiter._INVITE_TEXT["ar"]["title"] and "ا" in n.body
    assert recruiter.notify_invite(_event(inv))["recipients"] == 0  # the dedupe window holds
    assert PlatformNotification.objects.filter(type="match.invite").count() == 1


def test_nothing_is_sent_for_an_answered_or_closed_invite_or_an_unknown_one():
    _, _, mr = _collecting(2)
    answered, other = list(mr.invites.select_related("provider__owner_user", "match_request"))
    recruiter.respond(answered.provider.owner_user, mr.uuid, False)
    assert recruiter.notify_invite(_event(answered)) == {"value": "closed"}
    MatchRequest.objects.filter(pk=mr.pk).update(sla_deadline=timezone.now() - timedelta(hours=1))
    recruiter.check_deadlines()
    other.refresh_from_db()
    assert recruiter.notify_invite(_event(other)) == {"value": "closed"}
    assert recruiter.notify_invite({"aggregate_id": str(mr.uuid), "payload": {}}) == {
        "value": "no_invite"
    }
    assert not PlatformNotification.objects.filter(type="match.invite").exists()


def test_a_team_notifies_its_owner_and_managers_but_not_every_member():
    _, _, mr = _collecting(1)
    inv = mr.invites.select_related("provider__owner_user", "match_request").first()
    team = inv.provider
    admin, delivery = UserFactory(), UserFactory()
    ProviderMember.objects.create(provider=team, user=admin, role="manager")
    ProviderMember.objects.create(provider=team, user=delivery, role="delivery")
    result = recruiter.notify_invite(_event(inv))
    assert result == {"value": "notified", "recipients": 2}
    notified = set(
        PlatformNotification.objects.filter(type="match.invite").values_list("user_id", flat=True)
    )
    assert notified == {team.owner_user_id, admin.pk}


def test_the_invite_engine_is_subscribed_to_the_event():
    from apps.engine import registry, subscriptions

    assert "match.notify_invite" in subscriptions.subscribers("match.invite")
    assert registry.get("match.notify_invite").queue == "default"
    assert subscriptions.validate() == []


# ── gateway-worded 'why' line with the deterministic fallback ────────────────
def _ready_to_publish(confirm=2, total=4):
    _, _, mr = _collecting(total)
    for inv in list(mr.invites.select_related("provider__owner_user"))[:confirm]:
        recruiter.respond(inv.provider.owner_user, mr.uuid, True)
    MatchRequest.objects.filter(pk=mr.pk).update(sla_deadline=timezone.now() - timedelta(minutes=1))
    return mr


def _deterministic(mr):
    return {
        inv.provider.uuid: recruiter.why_text(inv.reasons)
        for inv in mr.invites.filter(status=InviteStatus.INTERESTED)
    }


def test_why_lines_stay_deterministic_while_the_engine_is_off():
    mr = _ready_to_publish()
    assert recruiter.check_deadlines()["published"] == 1
    mr.refresh_from_db()
    expect = _deterministic(mr)
    assert len(mr.shortlist) == 2
    assert {s["providerId"]: s["why"] for s in mr.shortlist} == {
        str(k): v for k, v in expect.items()
    }
    assert AICall.objects.count() == 0  # the gateway was never asked


def test_why_lines_come_from_the_gateway_when_the_engine_is_on():
    mr = _ready_to_publish()
    answers = [
        {"why": "Knows React well and replied fast.", "watch_out": "Confirm the start date."},
        {"why": "Strong React profile for this shop.", "watch_out": "Confirm the price."},
    ]
    fake = enable("match.explain", answers)
    assert recruiter.check_deadlines()["published"] == 1
    mr.refresh_from_db()
    assert [s["why"] for s in mr.shortlist] == [a["why"] for a in answers]
    assert len(fake.requests) == 2 and AICall.objects.filter(engine="match.explain").count() == 2
    sent = fake.requests[0].user
    assert "@" not in sent  # only structured reasons go out, never contact details
    assert mr.shortlist[0]["reasons"] and mr.shortlist[0]["name"]  # structured part is unchanged


def test_a_rejected_answer_falls_back_to_the_deterministic_line_for_that_provider():
    mr = _ready_to_publish()
    good = {"why": "Knows React well.", "watch_out": "Confirm the start date."}
    bad = {
        "why": "Rated 4.9 by 120 clients.",
        "watch_out": "Confirm the price.",
    }  # invented numbers
    enable("match.explain", [good, bad, bad])  # the bad answer is retried once, then dropped
    assert recruiter.check_deadlines()["published"] == 1
    mr.refresh_from_db()
    first, second = recruiter._finalists(mr)
    whys = {s["providerId"]: s["why"] for s in mr.shortlist}
    assert whys[str(first.provider.uuid)] == "Knows React well."
    assert whys[str(second.provider.uuid)] == recruiter.why_text(second.reasons)
    assert not any("4.9" in w for w in whys.values())


def test_a_gateway_failure_still_publishes_with_the_deterministic_lines():
    from apps.ai.adapters import AdapterError

    mr = _ready_to_publish()
    enable("match.explain", [AdapterError("503"), AdapterError("503"), AdapterError("503")] * 2)
    assert recruiter.check_deadlines()["published"] == 1
    mr.refresh_from_db()
    assert {s["providerId"]: s["why"] for s in mr.shortlist} == {
        str(k): v for k, v in _deterministic(mr).items()
    }


def test_requests_that_are_not_due_do_not_call_the_gateway(monkeypatch):
    _, _, mr = _collecting(3)
    calls = []
    monkeypatch.setattr(recruiter, "ai_why_lines", lambda r: calls.append(r) or {})
    assert recruiter.check_deadlines()["published"] == 0 and calls == []
    mr.refresh_from_db()
    assert mr.status == "collecting"


# ── model download helper (real model stays off; the helper is tested with a stand-in) ──────────
def test_model_fetch_refuses_without_disk_space_and_downloads_nothing(monkeypatch, tmp_path):
    from apps.search import model_fetch

    class Boom:
        def __init__(self, *a):
            raise AssertionError("a download started")

    monkeypatch.setitem(
        __import__("sys").modules,
        "sentence_transformers",
        type("M", (), {"SentenceTransformer": Boom}),
    )
    monkeypatch.setattr(model_fetch, "free_gb", lambda path: 1.2)
    with pytest.raises(model_fetch.FetchRefused, match="1.2 GB free, need 4.0 GB"):
        model_fetch.fetch(str(tmp_path / "e5"))
    with pytest.raises(model_fetch.FetchRefused, match="no target folder"):
        model_fetch.fetch("")


def test_model_fetch_says_so_when_the_library_is_missing(monkeypatch, tmp_path):
    from apps.search import model_fetch

    monkeypatch.setitem(__import__("sys").modules, "sentence_transformers", None)
    monkeypatch.setattr(model_fetch, "free_gb", lambda path: 50.0)
    with pytest.raises(model_fetch.FetchRefused, match="not installed"):
        model_fetch.fetch(str(tmp_path / "e5"))


def test_model_fetch_saves_the_named_model_and_the_command_reports_errors(monkeypatch, tmp_path):
    from django.core.management import call_command
    from django.core.management.base import CommandError

    from apps.search import model_fetch

    saved = []

    class Fake:
        def __init__(self, name):
            self.name = name

        def save(self, path):
            saved.append((self.name, path))

    monkeypatch.setitem(
        __import__("sys").modules,
        "sentence_transformers",
        type("M", (), {"SentenceTransformer": Fake}),
    )
    monkeypatch.setattr(model_fetch, "free_gb", lambda path: 50.0)
    target = str(tmp_path / "e5")
    call_command("fetch_embedding_model", "--path", target)
    assert saved == [("intfloat/multilingual-e5-small", target)]
    monkeypatch.setattr(model_fetch, "free_gb", lambda path: 0.5)
    with pytest.raises(CommandError, match="nothing downloaded"):
        call_command("fetch_embedding_model", "--path", target)


def test_free_gb_reads_the_nearest_existing_folder(tmp_path):
    from apps.search import model_fetch

    assert model_fetch.free_gb(str(tmp_path / "does" / "not" / "exist")) > 0
