"""Spec 10 tasks 6, 10, 11: proposal quota, Pro entitlements, Promoted boost, exploration, launchpad."""

from decimal import Decimal

import pytest
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from apps.billing.models import Subscription
from apps.engagement.models import ClientRequest, Proposal
from apps.platform import freelancer_entitlements as ent
from apps.platform.models import FreelancerPlanPrice
from apps.search import postprocess
from tests.factories import UserFactory
from tests.growth_helpers import client_for, make_provider

pytestmark = pytest.mark.integration

LETTER = "I can deliver this redesign in three weeks with weekly demos."


@pytest.fixture(autouse=True)
def _cache():
    cache.clear()
    yield
    cache.clear()


def _draft(user, n):
    req = ClientRequest.objects.create(
        owner_user=UserFactory(), reference=f"R-{n}", title="Shop", status="matching"
    )
    return Proposal.objects.create(
        freelancer=user, request=req, cover_letter=LETTER, price=Decimal("100"), currency="EGP"
    )


def _send(user, proposal):
    return client_for(user).post(f"/api/v1/freelancer/proposals/{proposal.uuid}/send")


def _pro(user, status="active"):
    return Subscription.objects.create(user=user, plan=ent.PRO_PLAN, status=status)


# ── quota ───────────────────────────────────────────────────────────────────────────────
def test_default_is_no_limit_while_pro_is_off(db):
    assert ent.monthly_limit() == 0
    with override_settings(FREELANCER_PRO_ENABLED=True):
        assert ent.monthly_limit() == 30  # the spec default once Pro exists to lift it
    user = UserFactory(role="freelancer")
    for i in range(5):
        assert _send(user, _draft(user, i)).status_code == 200
    assert ent.proposal_quota(user) == {
        "unlimited": True,
        "limit": None,
        "used": 5,
        "remaining": None,
    }


@override_settings(FREELANCER_FREE_PROPOSALS_PER_MONTH=2, FREELANCER_PRO_ENABLED=True)
def test_free_limit_blocks_the_next_send_and_keeps_the_draft(db):
    user = UserFactory(role="freelancer")
    assert _send(user, _draft(user, 1)).status_code == 200
    assert _send(user, _draft(user, 2)).status_code == 200
    third = _draft(user, 3)
    resp = _send(user, third)
    assert resp.status_code == 403 and resp.data["code"] == "PROPOSAL_QUOTA_REACHED"
    third.refresh_from_db()
    assert third.status == "draft" and third.sent_at is None
    assert ent.proposal_quota(user)["remaining"] == 0


@override_settings(FREELANCER_FREE_PROPOSALS_PER_MONTH=1, FREELANCER_PRO_ENABLED=True)
def test_withdrawing_does_not_give_the_proposal_back(db):
    user = UserFactory(role="freelancer")
    first = _draft(user, 1)
    _send(user, first)
    client_for(user).post(f"/api/v1/freelancer/proposals/{first.uuid}/withdraw")
    assert _send(user, _draft(user, 2)).status_code == 403


@override_settings(FREELANCER_FREE_PROPOSALS_PER_MONTH=1, FREELANCER_PRO_ENABLED=True)
def test_last_months_sends_do_not_count(db):
    user = UserFactory(role="freelancer")
    old = _draft(user, 1)
    Proposal.objects.filter(pk=old.pk).update(
        status="sent", sent_at=timezone.now() - timezone.timedelta(days=45)
    )
    assert _send(user, _draft(user, 2)).status_code == 200


@override_settings(FREELANCER_FREE_PROPOSALS_PER_MONTH=1, FREELANCER_PRO_ENABLED=True)
def test_pro_lifts_the_limit_and_only_while_the_feature_is_on(db):
    user = UserFactory(role="freelancer")
    _pro(user)
    assert _send(user, _draft(user, 1)).status_code == 200
    assert _send(user, _draft(user, 2)).status_code == 200
    # Feature off: no entitlement, but the limit is off too (nothing could lift it).
    with override_settings(FREELANCER_PRO_ENABLED=False):
        assert ent.has_entitlement(user, "unlimited_proposals") is False
        assert ent.monthly_limit() == 0


@override_settings(FREELANCER_FREE_PROPOSALS_PER_MONTH=1, FREELANCER_PRO_ENABLED=True)
def test_cancelled_subscription_has_no_entitlement(db):
    user = UserFactory(role="freelancer")
    _pro(user, "cancelled")
    assert ent.has_entitlement(user, "unlimited_proposals") is False
    assert ent.has_entitlement(UserFactory(), "nonsense") is False


# ── Pro offer ───────────────────────────────────────────────────────────────────────────
URL = "/api/v1/freelancer/entitlements"


def test_feature_off_shows_nothing(db):
    data = client_for(UserFactory()).get(URL).json()
    assert data["pro"] == {"enabled": False, "prices": [], "active": False, "entitlements": []}


@override_settings(FREELANCER_PRO_ENABLED=True)
def test_no_price_is_shown_until_the_owner_sets_one(db):
    user = UserFactory()
    assert client_for(user).get(URL).json()["pro"]["prices"] == []
    FreelancerPlanPrice.objects.create(interval="monthly", amount=None, active=True)
    assert client_for(user).get(URL).json()["pro"]["prices"] == []
    FreelancerPlanPrice.objects.create(interval="annual", amount=Decimal("100"), active=False)
    assert client_for(user).get(URL).json()["pro"]["prices"] == []
    FreelancerPlanPrice.objects.filter(interval="annual").update(active=True)
    assert client_for(user).get(URL).json()["pro"]["prices"] == [
        {"interval": "annual", "amount": "100.00", "currency": "EGP"}
    ]


@override_settings(FREELANCER_PRO_ENABLED=True)
def test_subscriber_sees_their_entitlements(db):
    user = UserFactory()
    _pro(user)
    pro = client_for(user).get(URL).json()["pro"]
    assert pro["active"] is True and set(pro["entitlements"]) == set(ent.ENTITLEMENTS)


def test_no_price_rows_are_seeded(db):
    assert FreelancerPlanPrice.objects.count() == 0


# ── Promoted boost ──────────────────────────────────────────────────────────────────────
def _card(provider, score, completed=5):
    return {
        "id": str(provider.uuid),
        "matchScore": score,
        "talent": {"completedProjects": completed},
    }


@pytest.fixture
def three(db):
    users = [UserFactory() for _ in range(3)]
    return users, [make_provider(u, f"p{i}") for i, u in enumerate(users)]


def test_boost_is_off_without_the_flag(three):
    users, ps = three
    _pro(users[1])
    cards = [_card(ps[0], 80), _card(ps[1], 75)]
    assert [c["id"] for c in postprocess.boost(cards)] == [c["id"] for c in cards]
    assert "promoted" not in cards[1]


@override_settings(FREELANCER_PRO_ENABLED=True)
def test_boost_reorders_close_scores_and_labels_the_boosted_card(three):
    users, ps = three
    _pro(users[1])
    cards = [_card(ps[0], 80), _card(ps[1], 75), _card(ps[2], 60)]
    out = postprocess.boost(cards)
    assert [c["id"] for c in out] == [str(ps[1].uuid), str(ps[0].uuid), str(ps[2].uuid)]
    assert out[0]["promoted"] is True
    assert not any("promoted" in c for c in out[1:])


@override_settings(FREELANCER_PRO_ENABLED=True)
def test_boost_never_lifts_an_unqualified_provider(three):
    users, ps = three
    _pro(users[2])
    cards = [_card(ps[0], 80), _card(ps[1], 55), _card(ps[2], 40)]
    out = postprocess.boost(cards)
    assert [c["id"] for c in out] == [c["id"] for c in cards]
    assert not any("promoted" in c for c in out)


@override_settings(FREELANCER_PRO_ENABLED=True)
def test_boost_only_reorders_what_the_search_already_returned(three):
    users, ps = three
    _pro(users[2])  # a subscriber who was filtered out is simply not in the list
    out = postprocess.boost([_card(ps[0], 80), _card(ps[1], 70)])
    assert len(out) == 2 and str(ps[2].uuid) not in {c["id"] for c in out}


@override_settings(FREELANCER_PRO_ENABLED=True)
def test_search_endpoint_marks_boosted_talent_promoted(db):
    a, b = UserFactory(), UserFactory()
    make_provider(a, "aa", ["React"], rating=4.5, review_count=10, completed_projects=10)
    make_provider(b, "bb", ["React"], rating=4.4, review_count=10, completed_projects=10)
    _pro(b)
    resp = client_for(UserFactory()).post(
        "/api/v1/discovery/search", {"mode": "talent", "skills": ["React"]}, format="json"
    )
    items = resp.json()["items"]
    promoted = [i for i in items if i.get("promoted")]
    assert len(items) == 2 and len(promoted) == 1 and promoted[0]["providerName"] == "Bb"


# ── exploration slots ───────────────────────────────────────────────────────────────────
def _cards(n, new_at=()):
    return [
        {
            "id": f"c{i}",
            "matchScore": 100 - i,
            "talent": {"completedProjects": 0 if i in new_at else 9},
        }
        for i in range(n)
    ]


def test_exploration_is_off_by_default(db):  # the share is read through runtime config (a table)
    cards = _cards(30, new_at={20})
    assert [c["id"] for c in postprocess.explore(cards)] == [c["id"] for c in cards]


@override_settings(RANKING_EXPLORATION_SHARE=0.1)
def test_exploration_fills_fixed_slots_after_the_top_three(
    db,
):  # the share is read through runtime config (a table)
    cards = _cards(33, new_at={10, 20, 25})
    out = postprocess.explore(cards)
    ids = [c["id"] for c in out]
    assert ids[:3] == ["c0", "c1", "c2"]  # top 3 untouched
    # 30 slots after the top 3 at 10% = 3 slots, 10 apart: positions 12, 22, 32
    # (c10 is already above slot 12, so it is not moved down; c20 and c25 move up)
    assert ids.index("c20") == 12 and ids.index("c25") == 22
    assert [c["id"] for c in out if c.get("exploration")] == ["c20", "c25"]
    assert sorted(ids) == sorted(c["id"] for c in cards)  # nothing lost or duplicated


@override_settings(RANKING_EXPLORATION_SHARE=0.1)
def test_exploration_skips_low_scores_and_experienced_providers(
    db,
):  # the share is read through runtime config (a table)
    cards = _cards(40, new_at={30})
    cards[30]["matchScore"] = 10
    cards[35]["talent"]["completedProjects"] = 4
    assert [c["id"] for c in postprocess.explore(cards)] == [c["id"] for c in cards]


@override_settings(RANKING_EXPLORATION_SHARE=9)
def test_share_is_capped_at_half(db):  # the share is read through runtime config (a table)
    assert postprocess.share() == 0.5


@override_settings(RANKING_EXPLORATION_SHARE=0.1, SEARCH_LOG_EVENTS=True)
def test_exploration_impressions_are_logged_apart(db):
    from apps.search import metrics, service
    from apps.search.models import SearchEvent

    cards = postprocess.explore(_cards(33, new_at={20}))
    service.log_impressions("talent", {}, [cards[12], *cards[:9]], "v1")
    assert SearchEvent.objects.filter(mode="talent:explore").count() == 1
    report = metrics.exploration_report(timezone.localdate(), timezone.localdate())
    assert report["exploration"]["impressions"] == 1 and report["other"]["impressions"] == 9


# ── launchpad ───────────────────────────────────────────────────────────────────────────
LP = "/api/v1/freelancer/launchpad"


def test_launchpad_for_a_brand_new_user_is_an_honest_empty_state(db):
    data = client_for(UserFactory()).get(LP).json()
    assert data["isNew"] is True and data["stage"] == "profile"
    assert data["mentor"] == {
        "request": None,
        "canRequest": False,
        "proposalId": None,
        "canReview": False,
    }
    assert data["supervisedWork"] == [] and data["learningModules"] == []
    assert [p["met"] for p in data["progression"]] == [False] * 4
    assert data["portfolioEvidence"] == []
    assert len(data["quickServiceTemplates"]) == 5


def test_launchpad_follows_real_progress(db):
    user = UserFactory(role="freelancer")
    p = make_provider(user, "newbie", ["A", "B", "C"], headline="Dev", hourly_rate_amount=10)
    from apps.talent.models import AvailabilityPlan, PortfolioItem, VerificationLevel

    AvailabilityPlan.objects.create(provider=p, hours_per_week=20)
    PortfolioItem.objects.create(provider=p, title="Site")
    p.verification_level = VerificationLevel.EMAIL
    p.save()
    data = client_for(user).get(LP).json()
    assert data["stage"] == "first_proposal" and data["portfolioEvidence"] == ["Site"]
    _send(user, _draft(user, 1))
    data = client_for(user).get(LP).json()
    assert data["stage"] == "first_project"
    assert [x["met"] for x in data["progression"]] == [True, False, False, False]
    p.completed_projects = 1
    p.save()
    data = client_for(user).get(LP).json()
    assert data["stage"] == "established" and data["isNew"] is False
