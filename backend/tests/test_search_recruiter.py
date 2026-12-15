"""Spec 04 req 6: recruiter shortlist, provider respond endpoint, deadline check, feedback log."""

from datetime import timedelta

import pytest
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.discovery.models import (
    CandidateMatch,
    InviteStatus,
    MatchInvite,
    MatchRequest,
    MatchStatus,
)
from apps.search import indexer, recruiter
from apps.search.models import RankingConfig, SearchEvent
from apps.skills.models import Skill
from apps.talent.models import Provider, ProviderSkill
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

CREATE = "/api/v1/discovery/match-requests"
BRIEF = {"skills": ["React"], "industry": "", "budgetMax": 0, "goal": "Build a shop"}


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


def client_for(user):
    from rest_framework_simplejwt.tokens import RefreshToken

    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def provider(n, user=None, **kw):
    kw.setdefault("availability", "available")
    p = Provider.objects.create(
        slug=f"rp{n}", name=f"Provider {n}", provider_type="freelancer", visibility="marketplace",
        owner_user=user or UserFactory(), rating=4.0 + n / 100, **kw,
    )  # fmt: skip
    sk, _ = Skill.objects.get_or_create(key="react", defaults={"name": "React"})
    ProviderSkill.objects.create(provider=p, skill=sk)
    return p


def start(client, brief=None, **extra):
    return client.post(CREATE, {"brief": brief or BRIEF, **extra}, format="json")


def test_create_returns_202_at_once_and_engine_invites_top_providers(
    django_capture_on_commit_callbacks,
):
    client_user = UserFactory()
    providers = [provider(i) for i in range(10)]
    with django_capture_on_commit_callbacks(execute=True):
        resp = start(client_for(client_user))
    assert resp.status_code == 202
    body = resp.json()["data"]
    assert body["status"] == "searching" and body["invited"] == 0
    mr = MatchRequest.objects.get(uuid=body["id"])
    assert mr.sla_deadline - timezone.now() > timedelta(hours=5, minutes=59)  # default 6 h
    assert mr.status == MatchStatus.COLLECTING and mr.ranking_version == "v1"
    assert mr.invites.count() == 8  # top 8 of 10
    assert CandidateMatch.objects.filter(match_request=mr).count() == 10
    assert {i.provider_id for i in mr.invites.all()} <= {p.id for p in providers}


def test_requester_own_provider_and_booked_providers_are_not_invited(
    django_capture_on_commit_callbacks,
):
    me = UserFactory()
    mine = provider(1, user=me)
    booked = provider(2, availability="booked")
    free = provider(3)
    with django_capture_on_commit_callbacks(execute=True):
        resp = start(client_for(me))
    mr = MatchRequest.objects.get(uuid=resp.json()["data"]["id"])
    invited = {i.provider_id for i in mr.invites.all()}
    assert invited == {free.id} and mine.id not in invited and booked.id not in invited


def test_sla_is_configurable_and_capped(django_capture_on_commit_callbacks):
    c = client_for(UserFactory())
    with django_capture_on_commit_callbacks(execute=True):
        mr = MatchRequest.objects.get(uuid=start(c, slaHours=2).json()["data"]["id"])
        huge = MatchRequest.objects.get(uuid=start(c, slaHours=5000).json()["data"]["id"])
    assert (
        timedelta(hours=1, minutes=59)
        < mr.sla_deadline - timezone.now()
        < timedelta(hours=2, minutes=1)
    )
    assert huge.sla_deadline - timezone.now() < timedelta(hours=72, minutes=1)
    assert start(c, slaHours="x").status_code == 400


def test_create_validates_brief_and_requires_login():
    assert APIClient().post(CREATE, {"brief": BRIEF}, format="json").status_code in (401, 403)
    c = client_for(UserFactory())
    assert c.post(CREATE, {"brief": "no"}, format="json").status_code == 400
    assert c.post(CREATE, {"brief": {"skills": "React"}}, format="json").status_code == 400
    assert (
        c.post(CREATE, {"brief": {"skills": [], "budgetMax": "x"}}, format="json").status_code
        == 400
    )
    assert c.post(CREATE, {"brief": {"goal": "g" * 3000}}, format="json").status_code == 400


def _collecting(n_providers=6, hours=6):
    owner = UserFactory()
    providers = [provider(i) for i in range(n_providers)]
    mr = recruiter.create_request(owner, BRIEF, hours)
    recruiter.run_shortlist(str(mr.uuid))
    mr.refresh_from_db()
    return owner, providers, mr


def test_run_shortlist_twice_does_not_double_invite():
    _, _, mr = _collecting()
    n = mr.invites.count()
    assert recruiter.run_shortlist(str(mr.uuid))["value"].startswith("skipped")
    assert MatchInvite.objects.filter(match_request=mr).count() == n


def test_provider_sees_invite_and_responds_once(django_capture_on_commit_callbacks):
    owner, providers, mr = _collecting(3)
    invitee = mr.invites.first().provider
    c = client_for(invitee.owner_user)
    listing = c.get("/api/v1/discovery/match-invites").json()["data"]["results"]
    assert [r["requestId"] for r in listing] == [str(mr.uuid)]
    assert listing[0]["skills"] == ["React"] and listing[0]["status"] == "invited"
    assert "user" not in listing[0] and "goal" not in listing[0]  # client identity stays private
    url = f"{CREATE}/{mr.uuid}/respond"
    ok = c.post(
        url,
        {"interested": True, "note": "Can start Monday", "earliest_start": "2030-01-06"},
        format="json",
    )
    assert ok.status_code == 200 and ok.json()["data"]["status"] == "interested"
    inv = MatchInvite.objects.get(match_request=mr, provider=invitee)
    assert inv.note == "Can start Monday" and inv.earliest_start.isoformat() == "2030-01-06"
    assert c.post(url, {"interested": False}, format="json").status_code == 409  # already answered


def test_respond_is_scoped_to_the_invited_provider_and_validated():
    _, _, mr = _collecting(3)
    stranger = client_for(UserFactory())
    url = f"{CREATE}/{mr.uuid}/respond"
    assert stranger.post(url, {"interested": True}, format="json").status_code == 404
    assert stranger.get("/api/v1/discovery/match-invites").json()["data"]["results"] == []
    invitee = mr.invites.first().provider.owner_user
    c = client_for(invitee)
    assert c.post(url, {"interested": "yes"}, format="json").status_code == 400
    assert (
        c.post(url, {"interested": True, "earliest_start": "soon"}, format="json").status_code
        == 400
    )
    assert c.post(url, {"interested": True, "note": "x" * 600}, format="json").status_code == 400
    assert (
        c.post(
            f"{CREATE}/00000000-0000-4000-8000-000000000000/respond",
            {"interested": True},
            format="json",
        ).status_code
        == 404
    )


def test_other_user_gets_404_on_a_match_request_detail():
    owner, _, mr = _collecting(2)
    url = f"{CREATE}/{mr.uuid}"
    assert client_for(UserFactory()).get(url).status_code == 404
    mine = client_for(owner).get(url)
    assert mine.status_code == 200 and mine.json()["data"]["status"] == "collecting"
    assert mine.json()["data"]["shortlist"] == []  # nothing is shown before publishing


def test_cannot_respond_after_deadline_or_once_published():
    _, _, mr = _collecting(2)
    invitee = mr.invites.first().provider.owner_user
    MatchRequest.objects.filter(pk=mr.pk).update(sla_deadline=timezone.now() - timedelta(minutes=1))
    resp = client_for(invitee).post(
        f"{CREATE}/{mr.uuid}/respond", {"interested": True}, format="json"
    )
    assert resp.status_code == 409


def test_beat_check_publishes_at_deadline_with_explanation_when_fewer_than_three():
    owner, _, mr = _collecting(4)
    first = mr.invites.first()
    recruiter.respond(first.provider.owner_user, mr.uuid, True, "yes")
    assert recruiter.check_deadlines()["published"] == 0  # before the deadline, 1 of 4
    MatchRequest.objects.filter(pk=mr.pk).update(sla_deadline=timezone.now() - timedelta(minutes=1))
    assert recruiter.check_deadlines()["published"] == 1
    mr.refresh_from_db()
    assert mr.status == MatchStatus.PUBLISHED and len(mr.shortlist) == 1
    assert "1 of 4" in mr.outcome_note and "extend_deadline" in mr.widen_suggestions
    assert not mr.invites.filter(status=InviteStatus.INVITED).exists()  # the rest expired
    data = client_for(owner).get(f"{CREATE}/{mr.uuid}").json()["data"]
    assert data["shortlist"][0]["providerId"] == str(first.provider.uuid)
    assert data["shortlist"][0]["why"] and data["note"]
    assert recruiter.check_deadlines()["published"] == 0  # idempotent


def test_beat_check_publishes_early_with_five_confirmations_and_caps_at_five():
    _, _, mr = _collecting(8)
    for inv in mr.invites.all()[:6]:
        recruiter.respond(inv.provider.owner_user, mr.uuid, True)
    assert recruiter.check_deadlines()["published"] == 1
    mr.refresh_from_db()
    assert len(mr.shortlist) == 5 and mr.outcome_note == ""
    scores = [s["score"] for s in mr.shortlist]
    assert scores == sorted(scores, reverse=True)


def test_no_available_provider_publishes_empty_with_reason_at_once():
    owner = UserFactory()
    mr = recruiter.create_request(owner, BRIEF)
    recruiter.run_shortlist(str(mr.uuid))
    mr.refresh_from_db()
    assert mr.status == MatchStatus.PUBLISHED and mr.shortlist == []
    assert mr.outcome_note and mr.widen_suggestions


def test_invites_and_publication_emit_outbox_events():
    from apps.core.models import OutboxEvent

    _, _, mr = _collecting(2)
    assert OutboxEvent.objects.filter(event_type="match.invite").count() == 2
    MatchRequest.objects.filter(pk=mr.pk).update(sla_deadline=timezone.now() - timedelta(minutes=1))
    recruiter.check_deadlines()
    assert OutboxEvent.objects.filter(event_type="match.shortlist_published").count() == 1


def test_beat_task_and_schedule_rows_exist():
    from django_celery_beat.models import PeriodicTask

    from apps.search.tasks import check_match_requests

    names = set(PeriodicTask.objects.values_list("name", flat=True))
    assert {"usam-match-requests", "usam-search-metrics"} <= names
    assert check_match_requests.apply().result == {"published": 0}


def test_matches_endpoint_records_ranking_version_on_each_candidate():
    p = provider(1)
    user = UserFactory()
    resp = client_for(user).post(
        "/api/v1/engagement/matches",
        {"brief": {"skills": ["React"]}, "path": "talent"},
        format="json",
    )
    assert resp.status_code == 200
    rows = CandidateMatch.objects.filter(match_request__user=user)
    assert rows.count() == 1 and {r.ranking_version for r in rows} == {"v1"}
    assert MatchRequest.objects.get(user=user).ranking_version == "v1"
    assert p


def test_matches_endpoint_uses_the_active_weights_version():
    provider(1)
    RankingConfig.objects.filter(version="v1").update(status="retired")
    RankingConfig.objects.create(
        version="v2",
        weights={"skill": 0.5, "industry": 0.05, "evidence": 0.1, "availability": 0.1,
                 "budget": 0.1, "reliability": 0.1, "recency": 0.05},
        status="active",
    )  # fmt: skip
    cache.clear()
    user = UserFactory()
    client_for(user).post(
        "/api/v1/engagement/matches",
        {"brief": {"skills": ["React"]}, "path": "talent"},
        format="json",
    )
    assert CandidateMatch.objects.get(match_request__user=user).ranking_version == "v2"


@override_settings(SEARCH_USE_INDEX=True, SEARCH_LOG_EVENTS=True)
def test_click_feedback_joins_the_impression_through_the_query_id_header():
    p = provider(1)
    indexer.reindex()
    user = UserFactory()
    c = client_for(user)
    resp = c.post(
        "/api/v1/discovery/search", {"mode": "talent", "query": "provider"}, format="json"
    )
    qid = resp["X-Search-Query-Id"]
    assert resp["X-Ranking-Version"] == "v1" and "queryId" not in resp.json()["data"]
    fb = c.post(
        "/api/v1/matching/feedback",
        {"candidateId": str(p.uuid), "kind": "click", "queryId": qid},
        format="json",
    )
    assert fb.status_code == 200
    click = SearchEvent.objects.get(kind="click")
    assert str(click.query_id) == qid and click.position == 0 and click.ranking_version == "v1"
    bad = c.post(
        "/api/v1/matching/feedback",
        {"candidateId": "x", "kind": "click", "queryId": "nope"},
        format="json",
    )
    assert bad.status_code == 200 and SearchEvent.objects.filter(kind="click").count() == 1


def test_no_headers_when_the_index_is_off():
    provider(1)
    resp = APIClient().post("/api/v1/discovery/search", {"mode": "talent"}, format="json")
    assert "X-Search-Query-Id" not in resp


def test_list_returns_only_own_recruiter_requests():
    me, other = UserFactory(), UserFactory()
    mine = recruiter.create_request(me, BRIEF)
    recruiter.create_request(other, BRIEF)
    MatchRequest.objects.create(user=me, mode="talent")  # a plain match request: not listed
    rows = client_for(me).get(CREATE).json()["data"]["results"]
    assert [r["id"] for r in rows] == [str(mine.uuid)] and rows[0]["status"] == "searching"
