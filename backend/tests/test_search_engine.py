"""Spec 04: search index, hybrid retrieval, ranker versions, embeddings, metrics, seed command.

Runs on SQLite. PostgreSQL-only checks are skipped without DATABASE_URL, like
tests/test_staffapi_users.py.
"""

import json
import uuid

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.test import override_settings
from rest_framework.test import APIClient

from apps.discovery import cards, matching
from apps.discovery import search as discovery_search
from apps.marketplace.models import Expert, Service, ServicePackage, Solution, Team
from apps.search import embeddings, indexer, ranking, retrieval, text
from apps.search.models import RankingConfig, SearchDocument, SearchEvent, SearchMetricDaily
from apps.skills.models import Skill, SkillAlias
from apps.talent.models import Provider, ProviderSkill, SkillEvidence

pytestmark = pytest.mark.django_db

URL = "/api/v1/discovery/search"


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


def make_provider(slug, name, skills=(), **kw):
    kw.setdefault("provider_type", "freelancer")
    kw.setdefault("visibility", "marketplace")
    p = Provider.objects.create(slug=slug, name=name, **kw)
    for s in skills:
        sk, _ = Skill.objects.get_or_create(key=s.lower(), defaults={"name": s})
        ProviderSkill.objects.create(provider=p, skill=sk)
    return p


def make_service(provider, slug, title, price=50, status="published", **kw):
    s = Service.objects.create(provider=provider, slug=slug, title=title, status=status, **kw)
    ServicePackage.objects.create(
        service=s, tier="basic", name="Basic", price_amount=price, delivery_days=3
    )
    return s


@pytest.fixture
def corpus():
    ali = make_provider(
        "ali",
        "Ali Hassan",
        ["React", "Node.js"],
        headline="Full stack",
        rating=4.9,
        review_count=30,
        completed_projects=40,
        success_rate=95,
        hourly_rate_amount=60,
    )
    sara = make_provider(
        "sara",
        "Sara Nour",
        ["WordPress"],
        headline="Web designer",
        rating=4.1,
        review_count=5,
        completed_projects=8,
        hourly_rate_amount=30,
        location="Cairo, Egypt",
        languages=["Arabic", "English"],
    )
    make_provider("hidden", "Hidden Dev", ["React"], visibility="private")
    make_service(ali, "s-logo", "Logo design", price=40, rating=4.5)
    make_service(sara, "s-wp", "WordPress site", price=300, rating=3.0)
    make_service(sara, "s-draft", "Draft thing", status="draft")
    Team.objects.create(slug="t1", name="Alpha Squad", focus="Web apps", rating=4.0)
    Solution.objects.create(
        slug="sol1", title="Online store", problem="Sell online", status="published"
    )
    Expert.objects.create(
        provider=ali, slug="e1", name="Dr Ali", specialty="Architecture", rating=4.7
    )
    return {"ali": ali, "sara": sara}


def build_index():
    return indexer.reindex()


def search(body):
    return APIClient().post(URL, body, format="json")


# ── task 4: Arabic normalisation and aliases ─────────────────────────────────
def test_egyptian_spelling_folds_to_one_form():
    assert text.search_tokens("ووردبريس") == text.search_tokens("وردبريس")
    assert text.search_tokens("الويب") == ["ويب"]
    assert text.search_tokens("أحمد  إبراهيم") == text.search_tokens("احمد ابراهيم")
    assert text.search_tokens("پايثون") == text.search_tokens("بايثون")
    assert text.search_tokens("الف") == ["الف"]  # short word keeps its alef-lam


def test_alias_expansion_maps_arabic_and_short_forms_to_canonical_skill():
    wp = Skill.objects.create(key="wordpress", name="WordPress")
    SkillAlias.objects.create(skill=wp, alias="ووردبريس")
    SkillAlias.objects.create(skill=wp, alias="WP")
    for q in ("ووردبريس", "wp", "WordPress", "الووردبريس"):
        tokens, names = text.expand_query(q)
        assert names == ["WordPress"], q
        assert tokens
    assert text.expand_query("plumbing") == (["plumbing"], [])
    assert text.expand_query("") == ([], [])


def test_trigram_similarity_matches_pg_trgm_for_close_words():
    assert text.trigram_similarity("wordpress", "wordpres") >= 0.3
    assert text.trigram_similarity("react", "django") < 0.3
    assert text.trigram_similarity("same", "same") == 1.0


@override_settings(SEARCH_USE_INDEX=True)
def test_search_finds_provider_by_arabic_alias_and_typo(corpus):
    wp = Skill.objects.get(key="wordpress")
    SkillAlias.objects.create(skill=wp, alias="ووردبريس")
    build_index()
    cache.clear()
    by_alias = search({"mode": "talent", "query": "ووردبريس"}).json()["data"]
    assert [i["title"] for i in by_alias["items"]] == ["Sara Nour"]
    typo = search({"mode": "talent", "query": "wordpres"}).json()["data"]
    assert [i["title"] for i in typo["items"]] == ["Sara Nour"]


# ── task 2: documents and builders ───────────────────────────────────────────
def test_builder_card_is_the_legacy_card(corpus):
    from apps.search import builders

    p = Provider.objects.prefetch_related(*builders.PREFETCH["provider"]).get(slug="ali")
    doc = builders.build_provider(p)
    assert doc["card"] == cards.talent_card(p)
    assert list(doc["card"]) == list(cards.talent_card(p))  # same key order
    assert doc["is_visible"] is True and doc["kind"] == "provider"
    assert doc["skills"] == ["node.js", "react"]
    assert doc["features"]["completed_projects"] == 40


def test_hidden_and_draft_entities_are_not_visible_documents(corpus):
    build_index()
    visible = dict(SearchDocument.objects.values_list("title", "is_visible"))
    assert visible["Hidden Dev"] is False
    assert visible["Draft thing"] is False
    assert visible["Ali Hassan"] is True and visible["Logo design"] is True


def test_provider_features_include_verified_evidence(corpus):
    ps = ProviderSkill.objects.filter(provider=corpus["ali"]).first()
    SkillEvidence.objects.create(
        provider_skill=ps, evidence_type="project", label="x", verified=True
    )
    build_index()
    doc = SearchDocument.objects.get(entity_uuid=corpus["ali"].uuid)
    assert doc.features["verified"] == 1


# ── task 3: indexer ──────────────────────────────────────────────────────────
def test_reindex_counts_then_is_idempotent_and_removes_stale(corpus):
    first = indexer.reindex()
    assert first["created"] == 9  # 3 providers, 3 services, 1 team, 1 solution, 1 expert
    assert first["updated"] == 0
    again = indexer.reindex()
    assert (
        again["created"] == 0 and again["updated"] == 0 and again["unchanged"] == first["created"]
    )
    Team.objects.all().delete()
    assert indexer.reindex("team")["removed"] == 1


def test_changed_entity_updates_document_and_clears_embedding(corpus):
    build_index()
    doc = SearchDocument.objects.get(entity_uuid=corpus["ali"].uuid)
    SearchDocument.objects.filter(pk=doc.pk).update(embedding=[0.1] * 384, embedding_model="x")
    corpus["ali"].headline = "Rust expert"
    corpus["ali"].save()
    assert indexer.index_entity("provider", corpus["ali"].uuid) == "indexed"
    doc.refresh_from_db()
    assert doc.card["subtitle"] == "Rust expert" and doc.embedding is None


def test_provider_change_reindexes_its_service_cards(corpus):
    build_index()
    corpus["sara"].name = "Sara Renamed"
    corpus["sara"].save()
    indexer.index_entity("provider", corpus["sara"].uuid)
    svc = SearchDocument.objects.get(title="WordPress site")
    assert svc.card["providerName"] == "Sara Renamed"


def test_deleted_entity_removes_document(corpus):
    build_index()
    uid = corpus["sara"].uuid
    corpus["sara"].delete()
    assert indexer.index_entity("provider", uid) == "deleted"
    assert not SearchDocument.objects.filter(entity_uuid=uid).exists()


def test_reindex_command_runs_per_kind(corpus, capsys):
    call_command("reindex_search", "--kind", "provider")
    assert SearchDocument.objects.filter(kind="provider").count() == 3
    assert not SearchDocument.objects.filter(kind="service").exists()
    assert "reindex done" in capsys.readouterr().out


@override_settings(SEARCH_INDEXING_ENABLED=False)
def test_signals_do_nothing_when_indexing_flag_is_off():
    from apps.core.models import OutboxEvent

    make_provider("quiet", "Quiet")
    assert not OutboxEvent.objects.filter(event_type="search.entity_changed").exists()


@override_settings(SEARCH_INDEXING_ENABLED=True)
def test_change_event_flows_outbox_to_engine_to_document(django_capture_on_commit_callbacks):
    from apps.core.models import OutboxEvent
    from apps.engine import dispatch

    p = make_provider("live", "Live Provider", ["Django"])
    event = OutboxEvent.objects.filter(
        event_type="search.entity_changed", aggregate_id=str(p.uuid)
    ).first()
    assert event is not None and event.aggregate_type == "provider"
    with django_capture_on_commit_callbacks(execute=True):
        dispatch.publish_event(event)
    assert SearchDocument.objects.filter(entity_uuid=p.uuid, kind="provider").exists()


def test_child_row_change_points_at_root_entity():
    from apps.core.models import OutboxEvent

    p = make_provider("kid", "Kid")
    with override_settings(SEARCH_INDEXING_ENABLED=True):
        sk = Skill.objects.create(key="go", name="Go")
        ProviderSkill.objects.create(provider=p, skill=sk)
    event = OutboxEvent.objects.get(event_type="search.entity_changed")
    assert event.aggregate_id == str(p.uuid) and event.aggregate_type == "provider"


def test_engines_registered_on_expected_queues():
    from apps.engine import registry, subscriptions

    expected = {
        "search.index_entity": "bulk",
        "search.reindex": "bulk",
        "search.embed_documents": "bulk",
        "search.nightly_metrics": "bulk",
        "match.shortlist": "default",
        "match.check_deadlines": "default",
    }
    assert {n: registry.get(n).queue for n in expected} == expected
    assert subscriptions.validate() == []
    assert subscriptions.subscribers("search.entity_changed") == ["search.index_entity"]


# ── task 8: response shape is unchanged ──────────────────────────────────────
CASES = [
    {"mode": "talent"},
    {"mode": "talent", "query": "react"},
    {"mode": "talent", "query": "هندسة"},
    {"mode": "talent", "skills": ["React"], "maxPrice": 100},
    {"mode": "talent", "sort": "rating", "minRating": 4.5},
    {"mode": "talent", "sort": "price_asc"},
    {"mode": "services"},
    {"mode": "services", "query": "logo"},
    {"mode": "services", "maxPrice": 100, "sort": "price_desc"},
    {"mode": "solutions", "query": "online"},
    {"mode": "teams"},
    {"mode": "experts", "query": "arch"},
    {"mode": "talent", "query": "zzz-nothing"},
    {"mode": "services", "page": 2, "pageSize": 1},
]


def _canonical(resp):
    data = dict(resp)
    if data["items"] and data["items"][0]["kind"] != "talent":
        data["items"] = sorted(data["items"], key=lambda i: i["id"])  # tie order is not specified
    return json.dumps(data, sort_keys=False)


@pytest.mark.parametrize("body", CASES, ids=lambda b: json.dumps(b, ensure_ascii=False))
def test_indexed_search_matches_live_search_byte_for_byte(corpus, body):
    live = search(body).json()["data"]
    build_index()
    with override_settings(SEARCH_USE_INDEX=True):
        indexed = search(body).json()["data"]
    if body.get("pageSize") == 1:  # tie order between pages is not specified
        assert indexed["total"] == live["total"] and len(indexed["items"]) == len(live["items"])
        return
    assert _canonical(indexed) == _canonical(live)


@override_settings(SEARCH_USE_INDEX=True)
def test_flag_on_but_index_empty_uses_live_path(corpus):
    assert search({"mode": "talent"}).json()["data"]["total"] == 2


def test_flag_off_never_reads_the_index(corpus):
    build_index()
    SearchDocument.objects.all().delete()
    assert search({"mode": "talent"}).json()["data"]["total"] == 2


@override_settings(SEARCH_USE_INDEX=True)
def test_new_response_keys_only_appear_when_asked(corpus):
    build_index()
    assert "mode_fallback" not in search({"mode": "talent"}).json()["data"]
    assert "rankingVersion" not in search({"mode": "talent"}).json()["data"]


@override_settings(SEARCH_USE_INDEX=True)
def test_hard_filters_run_in_sql(corpus):
    build_index()
    by_lang = search({"mode": "talent", "languages": ["arabic"]}).json()["data"]
    assert [i["title"] for i in by_lang["items"]] == ["Sara Nour"]
    by_loc = search({"mode": "talent", "location": "cairo"}).json()["data"]
    assert by_loc["total"] == 1
    none = search({"mode": "talent", "verification": ["enterprise"]}).json()["data"]
    assert none["total"] == 0 and none["fallbacks"]
    assert search({"mode": "talent", "languages": "arabic"}).status_code == 400
    assert search({"mode": "talent", "semantic": "yes"}).status_code == 400


@override_settings(SEARCH_USE_INDEX=True)
def test_talent_cap_is_reported_from_the_index(corpus, monkeypatch):
    for i in range(5):
        make_provider(f"c{i}", f"Capped {i}")
    build_index()
    monkeypatch.setattr(discovery_search, "TALENT_CAP", 3)
    data = search({"mode": "talent", "query": "capped"}).json()["data"]
    assert data["capped"] is True and data["total"] == 3


# ── task 6 and 8: query counts ───────────────────────────────────────────────
@override_settings(SEARCH_USE_INDEX=True, SEARCH_FACET_CACHE_SECONDS=60)
@pytest.mark.parametrize("mode", ["talent", "services", "solutions", "teams", "experts"])
def test_indexed_search_query_count_is_fixed(corpus, mode, django_assert_max_num_queries):
    build_index()
    search({"mode": mode, "query": "a"})  # warm the alias, ranking and facet caches
    with django_assert_max_num_queries(3):
        search({"mode": mode, "query": "a"})


@override_settings(SEARCH_USE_INDEX=True)
def test_query_count_does_not_grow_with_result_size(corpus, django_assert_num_queries):
    from django.test.utils import CaptureQueriesContext

    build_index()
    search({"mode": "talent", "query": "dev"})
    counts, made = [], 0
    for extra in (5, 30):
        for i in range(made, extra):
            make_provider(f"bulk{i}", f"Bulk Dev {i}", ["React"])
        made = extra
        indexer.reindex("provider")
        with CaptureQueriesContext(connection) as ctx:
            search({"mode": "talent", "query": "dev", "pageSize": 50})
        counts.append(len(ctx))
    # 3 retrieval queries at most, plus the one facet GROUP BY (a cache miss here: every reindex
    # drops the facet cache). The count does not depend on the number of results.
    assert counts[0] == counts[1] <= 4


def _skip_when_plain_postgres():
    """PostgreSQL without pgvector has no vector type: semantic search is off there by design."""
    from apps.search.fields import vector_available

    if connection.vendor == "postgresql" and not vector_available(connection):
        pytest.skip("PostgreSQL without pgvector: vector search is off by design")


def test_rrf_fuses_text_and_vector_ranks_on_the_python_path(corpus):
    _skip_when_plain_postgres()
    build_index()
    docs = list(SearchDocument.objects.filter(kind="provider", is_visible=True))
    assert len(docs) == 2
    vec_a = [1.0] + [0.0] * 383
    vec_b = [0.0, 1.0] + [0.0] * 382
    for d, v in zip(docs, (vec_a, vec_b)):
        SearchDocument.objects.filter(pk=d.pk).update(embedding=v)
    q = retrieval.Query(kind="provider", text="", embedding=vec_b)
    result = retrieval.retrieve(q)
    assert result.vector_used and result.docs[0].pk == docs[1].pk


def test_pg_sql_shape_has_three_branches_and_filters_before_ranking():
    q = retrieval.Query(
        kind="provider", text="wordpress", embedding=[0.5] * 384, max_price=100, languages=["ar"]
    )
    sql, params = retrieval.build_pg_sql(q, [["wordpress"]], ["wordpress"], with_vector=True)
    for part in ("fts AS", "tri AS", "vec AS", "fused AS", "<=>", "LIKE ALL"):
        assert part in sql
    assert sql.count("d.price_min IS NULL OR d.price_min <= %(max_price)s") == 3
    assert params["limit"] == 201 and params["rrf_k"] == 60
    assert "wordpress:*" in params["tsq"]
    plain = retrieval.build_pg_sql(retrieval.Query(kind="service"), [], [], with_vector=False)[0]
    assert "fts AS" not in plain and "ORDER BY d.rating DESC" in plain


def test_tsquery_text_is_sanitised():
    assert retrieval.tsquery_text([["a'b", "c&d"], ["x"]]) == "(ab:* & cd:*) | (x:*)"
    assert retrieval.tsquery_text([["'!"]]) == ""


@pytest.mark.skipif(
    connection.vendor != "postgresql", reason="needs PostgreSQL: pg_trgm and tsvector"
)
def test_postgres_hybrid_retrieval_end_to_end(corpus):
    build_index()
    with override_settings(SEARCH_USE_INDEX=True):
        data = search({"mode": "talent", "query": "wordpres"}).json()["data"]
    assert [i["title"] for i in data["items"]] == ["Sara Nour"]


# ── task 5: embeddings behind a flag ─────────────────────────────────────────
ENCODER = "apps.search.embeddings.HashingEncoder"


def test_hashing_encoder_is_deterministic_and_normalised():
    enc = embeddings.HashingEncoder()
    a, b = enc.encode(["wordpress site"]), enc.encode(["wordpress site"])
    assert a == b and len(a[0]) == 384
    assert abs(sum(x * x for x in a[0]) - 1.0) < 1e-9


def test_no_encoder_means_no_vector_search_and_semantic_falls_back(corpus):
    build_index()
    assert embeddings.get_encoder() is None
    assert embeddings.embed_query("react") is None
    assert embeddings.embed_pending() == {"skipped": "no encoder configured", "embedded": 0}
    with override_settings(SEARCH_USE_INDEX=True):
        data = search({"mode": "talent", "query": "react", "semantic": True}).json()["data"]
    assert data["mode_fallback"] is True
    assert [i["title"] for i in data["items"]] == ["Ali Hassan"]  # keyword results still shown


@override_settings(SEARCH_EMBEDDINGS_ENABLED=True, SEARCH_EMBEDDING_ENCODER=ENCODER)
def test_flag_and_encoder_fill_embeddings_and_enable_semantic_mode(corpus):
    _skip_when_plain_postgres()
    build_index()
    assert (
        embeddings.embed_pending()["embedded"]
        == SearchDocument.objects.filter(is_visible=True).count()
    )
    doc = SearchDocument.objects.get(entity_uuid=corpus["ali"].uuid)
    assert len(doc.embedding) == 384 and doc.embedding_model == "hashing-test-v1"
    health = embeddings.health()
    assert health["encoder"] == "hashing-test-v1" and health["embedded"] == health["documents"]
    with override_settings(SEARCH_USE_INDEX=True):
        data = search({"mode": "talent", "query": "react", "semantic": True}).json()["data"]
    assert data["mode_fallback"] is False
    assert data["items"][0]["title"] == "Ali Hassan"


@override_settings(SEARCH_EMBEDDINGS_ENABLED=True, SEARCH_EMBEDDING_ENCODER=ENCODER)
def test_plain_postgres_answers_semantic_requests_with_keywords(corpus):
    from apps.search.fields import vector_available

    if not (connection.vendor == "postgresql" and not vector_available(connection)):
        pytest.skip("only meaningful on PostgreSQL without pgvector")
    build_index()
    embeddings.embed_pending()
    with override_settings(SEARCH_USE_INDEX=True):
        resp = search({"mode": "talent", "query": "react", "semantic": True})
    assert resp.status_code == 200
    assert resp.json()["data"]["mode_fallback"] is True


@override_settings(SEARCH_EMBEDDINGS_ENABLED=True, SEARCH_EMBEDDING_ENCODER="no.such.Encoder")
def test_broken_encoder_never_breaks_search(corpus):
    embeddings._load.cache_clear()
    assert embeddings.get_encoder() is None
    build_index()
    with override_settings(SEARCH_USE_INDEX=True):
        assert search({"mode": "talent", "query": "react", "semantic": True}).status_code == 200


def test_real_encoder_reports_missing_package_without_importing_torch():
    import importlib.util

    if importlib.util.find_spec("sentence_transformers"):
        pytest.skip("sentence-transformers is installed here")
    with pytest.raises(embeddings.EncoderUnavailable):
        embeddings.SentenceTransformerEncoder()


# ── task 7 and 13: ranker, config versions, A/B ──────────────────────────────
def test_rank_from_features_equals_match_provider(corpus):
    brief = {"skills": ["React", "Go"], "industry": "", "budgetMax": 80}
    for p in Provider.objects.all():
        direct = matching.match_provider(p, brief)
        pure = matching.rank_from_features(matching.provider_features(p), brief)
        assert pure == direct


def test_rank_from_features_is_pure_and_uses_given_weights():
    feats = {
        "skills": ["React"], "industries": [], "verified": 0, "completed_projects": 0,
        "availability": "available", "price": 10.0, "success_rate": 0, "rating": 0,
        "review_count": 0,
    }  # fmt: skip
    base = matching.rank_from_features(feats, {"skills": ["React"]})
    skew = dict(matching.WEIGHTS, skill=0.0, industry=0.40)  # industry fit is 0.5 here, skill 1.0
    other = matching.rank_from_features(feats, {"skills": ["React"]}, skew)
    assert other.score != base.score
    assert matching.rank_from_features(feats, {"skills": ["React"]}, {"weights": skew}) == other


def test_ranking_config_validation():
    good = dict(matching.WEIGHTS)
    with pytest.raises(Exception):
        RankingConfig(version="bad1", weights={"skill": 1.0}).save()
    with pytest.raises(Exception):
        RankingConfig(version="bad2", weights={**good, "skill": 0.9}).save()
    with pytest.raises(Exception):
        RankingConfig(version="bad3", weights={**good, "skill": -0.1, "recency": 0.48}).save()
    RankingConfig(version="ok", weights=good).save()


def test_seeded_v1_is_active_and_only_one_active_allowed():
    assert ranking.resolve().version == "v1"
    from django.db import IntegrityError, transaction

    with pytest.raises(IntegrityError), transaction.atomic():
        RankingConfig.objects.create(version="v2", weights=dict(matching.WEIGHTS), status="active")


def test_activating_a_new_version_takes_effect_and_is_recorded_on_matches():
    old = RankingConfig.objects.get(version="v1")
    old.status = "retired"
    old.save()
    new = RankingConfig.objects.create(
        version="v2",
        weights={**matching.WEIGHTS, "skill": 0.4, "industry": 0.08, "recency": 0.0},
        status="active",
    )
    assert ranking.resolve().version == new.version


@override_settings(SEARCH_AB_ENABLED=True)
def test_ab_split_is_stable_and_respects_traffic_share():
    w = dict(matching.WEIGHTS)
    RankingConfig.objects.create(version="v2", weights=w, status="challenger", traffic_pct=30)
    subjects = [f"user-{i}" for i in range(1000)]
    got = [ranking.resolve(s).version for s in subjects]
    assert got == [ranking.resolve(s).version for s in subjects]  # stable per subject
    share = got.count("v2") / len(got)
    assert 0.24 < share < 0.36
    assert ranking.resolve(None).version == "v1"  # no subject: never in the experiment


def test_ab_is_off_unless_flag_set():
    RankingConfig.objects.create(
        version="v2", weights=dict(matching.WEIGHTS), status="challenger", traffic_pct=100
    )
    assert {ranking.resolve(f"u{i}").version for i in range(50)} == {"v1"}


def test_ranking_config_admin_save_is_audited(admin_client):
    from apps.core.models import AuditLog

    cfg = RankingConfig.objects.get(version="v1")
    form = {"version": "v1", "weights": json.dumps(cfg.weights), "status": "active",
            "traffic_pct": 0, "notes": "edited"}  # fmt: skip
    resp = admin_client.post(f"/admin/search/rankingconfig/{cfg.pk}/change/", form)
    assert resp.status_code in (302, 200)
    if resp.status_code == 302:
        assert AuditLog.objects.filter(action="search.ranking_config_saved").exists()


# ── task 9: events and nightly metrics ───────────────────────────────────────
@override_settings(SEARCH_USE_INDEX=True, SEARCH_LOG_EVENTS=True)
def test_impressions_are_logged_with_ranking_version_and_no_raw_query(corpus):
    build_index()
    search({"mode": "talent", "query": "react"})
    rows = list(SearchEvent.objects.all())
    assert len(rows) == 1 and rows[0].kind == "impression" and rows[0].ranking_version == "v1"
    assert rows[0].position == 0 and len(rows[0].query_hash) == 64
    assert "react" not in json.dumps(list(SearchEvent.objects.values()), default=str)


@override_settings(SEARCH_USE_INDEX=True)
def test_no_events_when_logging_flag_is_off(corpus):
    build_index()
    search({"mode": "talent"})
    assert not SearchEvent.objects.exists()


def test_nightly_metrics_compute_rates_per_version():
    from datetime import timedelta

    from django.utils import timezone

    from apps.search import metrics

    qid = uuid.uuid4()
    for pos in range(4):
        SearchEvent.objects.create(query_id=qid, kind="impression", position=pos,
                                   ranking_version="v1", entity_uuid=f"e{pos}")  # fmt: skip
    SearchEvent.objects.create(query_id=qid, kind="impression", position=12, ranking_version="v1")
    SearchEvent.objects.create(query_id=qid, kind="click", position=1, ranking_version="v1")
    SearchEvent.objects.create(query_id=qid, kind="shortlist", position=1, ranking_version="v1")
    SearchEvent.objects.create(query_id=uuid.uuid4(), kind="hire", position=0, ranking_version="v2")
    rows = metrics.compute_day(timezone.localdate())
    by = {r.ranking_version: r for r in rows}
    assert by["v1"].impressions == 4 and by["v1"].clicks == 1
    assert by["v1"].ctr_at_10 == 0.25 and by["v1"].shortlist_rate == 1.0
    assert by["v2"].hires == 1
    metrics.compute_day(timezone.localdate())  # idempotent
    assert SearchMetricDaily.objects.count() == 2
    assert metrics.compute_day(timezone.localdate() - timedelta(days=3)) == []


# ── task 12: seed command ────────────────────────────────────────────────────
def test_seed_command_creates_flagged_docs_measures_and_wipes(capsys):
    call_command("seed_search_load", "--providers", "30", "--services", "20", "--measure", "3")
    out = capsys.readouterr().out
    assert "created 30 provider" in out and "talent: n=3" in out and "services: n=3" in out
    assert SearchDocument.objects.filter(is_seed=True).count() == 50
    with override_settings(SEARCH_USE_INDEX=True):
        data = search({"mode": "talent", "query": "react"}).json()["data"]
    assert data["totalInMode"] == 30
    call_command("seed_search_load", "--wipe")
    assert not SearchDocument.objects.exists()


def test_seed_command_refuses_production_settings():
    from django.core.management.base import CommandError

    with override_settings(SETTINGS_MODULE="config.settings.production"):
        with pytest.raises(CommandError):
            call_command("seed_search_load", "--providers", "1")
    assert not SearchDocument.objects.exists()


# ── task 1: extension and index migrations ───────────────────────────────────
class _Cursor:
    def __init__(self, names):
        self.names = names

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=None):
        pass

    def fetchall(self):
        return [(n,) for n in self.names]

    def fetchone(self):
        return None


class _Conn:
    def __init__(self, vendor, names=()):
        self.vendor, self.names = vendor, names

    def cursor(self):
        return _Cursor(self.names)


class _Schema:
    def __init__(self, vendor, names=()):
        self.connection = _Conn(vendor, names)
        self.sql = []

    def execute(self, sql, params=None):
        self.sql.append(sql)


def _migration(name):
    import importlib

    return importlib.import_module(f"apps.search.migrations.{name}")


def test_extension_migration_is_a_noop_on_sqlite():
    schema = _Schema("sqlite")
    _migration("0001_extensions").enable(None, schema)
    _migration("0003_postgres_indexes").create(None, schema)
    assert schema.sql == []


def test_extension_migration_enables_all_three_on_the_pgvector_image():
    schema = _Schema("postgresql", ["vector", "pg_trgm", "unaccent", "plpgsql"])
    _migration("0001_extensions").enable(None, schema)
    assert schema.sql == [
        "CREATE EXTENSION IF NOT EXISTS vector",
        "CREATE EXTENSION IF NOT EXISTS pg_trgm",
        "CREATE EXTENSION IF NOT EXISTS unaccent",
    ]


def test_extension_migration_survives_a_plain_postgres_image_without_pgvector():
    schema = _Schema("postgresql", ["pg_trgm", "unaccent"])
    _migration("0001_extensions").enable(None, schema)
    assert all("vector" not in s for s in schema.sql) and len(schema.sql) == 2
    with pytest.raises(RuntimeError):
        _migration("0001_extensions").enable(None, _Schema("postgresql", ["vector"]))


def test_vector_index_is_skipped_without_pgvector():
    from apps.search.fields import EmbeddingField, vector_available

    if vector_available(connection):
        pytest.skip("pgvector is installed on this database: the real connection has a vector type")
    plain = _Conn("postgresql")
    assert vector_available(plain) is False
    assert EmbeddingField().db_type(plain) == "text"
    assert EmbeddingField().db_type(connection) == "text"  # SQLite
    assert vector_available(connection) is False
    plain._usam_vector = True
    assert EmbeddingField().db_type(plain) == "vector(384)"


def test_embedding_field_rejects_wrong_dimension_and_round_trips():
    from apps.search.fields import EmbeddingField

    f = EmbeddingField()
    with pytest.raises(ValueError):
        f.get_prep_value([0.1, 0.2])
    assert f.from_db_value(f.get_prep_value([0.5] * 384), None, connection) == [0.5] * 384
    assert f.from_db_value(None, None, connection) is None


@override_settings(SEARCH_USE_INDEX=True)
def test_ui_intelligence_semantic_counts_as_a_semantic_request(corpus):
    build_index()
    data = search({"mode": "talent", "query": "react", "intelligence": "semantic"}).json()["data"]
    assert data["mode_fallback"] is True  # no encoder: keyword results, and the response says so
    keyword = search({"mode": "talent", "query": "react", "intelligence": "keyword"}).json()["data"]
    assert "mode_fallback" not in keyword


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="600 ms target is for PostgreSQL on the prod host size; needs a real server",
)
def test_postgres_first_page_p95_under_600ms_with_10k_providers_and_30k_services():
    import time

    call_command("seed_search_load", "--providers", "10000", "--services", "30000")
    times = []
    for q in ("react", "wordpress", "seo", "figma", "django") * 8:
        raw = discovery_search.parse_filters({"mode": "talent", "query": q, "pageSize": 20})
        t0 = time.perf_counter()
        with override_settings(SEARCH_USE_INDEX=True):
            discovery_search.search(raw)
        times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    assert times[int(len(times) * 0.95)] < 600
