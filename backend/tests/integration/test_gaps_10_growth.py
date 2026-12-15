"""Spec 10 gap closing: buying Freelancer Pro through the billing engine, the custom profile URL,
and the optional peer review of a first proposal."""

from datetime import date
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.test import override_settings

from apps.billing.models import Subscription
from apps.core.models import AuditLog
from apps.engagement.models import ClientRequest, Proposal
from apps.platform import freelancer_entitlements as ent
from apps.platform.models import FreelancerPlanPrice, PlatformNotification, ProposalReviewRequest
from apps.talent.models import Provider
from tests.factories import UserFactory
from tests.growth_helpers import client_for, make_provider

pytestmark = pytest.mark.integration

LETTER = "I can deliver this redesign in three weeks with weekly demos and clear hand-over notes."
API = "/api/v1/freelancer/"


@pytest.fixture(autouse=True)
def _cache():
    cache.clear()
    yield
    cache.clear()


def _price(interval="monthly", amount="199.00", active=True):
    return FreelancerPlanPrice.objects.create(
        interval=interval, amount=Decimal(amount), currency="EGP", active=active
    )


def _proposal(user, n=1, letter=LETTER):
    req = ClientRequest.objects.create(
        owner_user=UserFactory(), reference=f"G-{n}", title="Shop", status="matching"
    )
    return Proposal.objects.create(freelancer=user, request=req, cover_letter=letter)


# ── buying Pro ────────────────────────────────────────────────────────────────────────
def test_pro_cannot_be_bought_while_the_feature_is_off_or_without_a_price(db):
    user = UserFactory(role="freelancer")
    c = client_for(user)
    _price()
    assert c.post(API + "pro/subscribe", {"interval": "monthly"}, format="json").status_code == 409
    with override_settings(FREELANCER_PRO_ENABLED=True):
        assert (
            c.post(API + "pro/subscribe", {"interval": "annual"}, format="json").status_code == 409
        )
        _price("annual", active=False)
        assert (
            c.post(API + "pro/subscribe", {"interval": "annual"}, format="json").status_code == 409
        )
    assert not Subscription.objects.exists()


@override_settings(FREELANCER_PRO_ENABLED=True)
def test_subscribing_charges_the_owner_price_and_grants_every_entitlement(db):
    user = UserFactory(role="freelancer")
    _price(amount="199.00")
    r = client_for(user).post(API + "pro/subscribe", {"interval": "monthly"}, format="json")
    assert r.status_code == 200, r.content
    sub = Subscription.objects.get(user=user)
    assert (sub.plan, sub.amount, sub.currency, sub.status) == (
        "freelancer_pro",
        Decimal("199.00"),
        "EGP",
        "active",
    )
    assert sub.next_bill_at > date.today()  # the first charge ran and moved the date on
    assert set(r.json()["pro"]["entitlements"]) == set(ent.ENTITLEMENTS)
    assert AuditLog.objects.filter(action="freelancer_pro.subscribed").exists()
    again = client_for(user).post(API + "pro/subscribe", {"interval": "monthly"}, format="json")
    assert again.status_code == 400 and Subscription.objects.count() == 1


@override_settings(FREELANCER_PRO_ENABLED=True)
def test_a_failed_first_charge_keeps_nothing(db, monkeypatch):
    from apps.billing import engine

    real = engine._charge
    monkeypatch.setattr(engine, "_charge", lambda *a, **k: _failed(real, *a, **k))
    user = UserFactory(role="freelancer")
    _price()
    r = client_for(user).post(API + "pro/subscribe", {"interval": "monthly"}, format="json")
    assert r.status_code == 402
    assert not Subscription.objects.exists()
    assert ent.summary(user)["pro"]["active"] is False


def _failed(real, user, amount, currency, memo=""):
    from apps.finance.models import PaymentIntent, PaymentStatus

    return PaymentIntent.objects.create(
        user=user, reference="fail:x", method="card", amount=amount, currency=currency,
        status=PaymentStatus.FAILED,
    )  # fmt: skip


@override_settings(FREELANCER_PRO_ENABLED=True)
def test_cancel_keeps_pro_until_the_period_ends_and_stops_billing(db):
    from apps.billing import engine

    user = UserFactory(role="freelancer")
    _price()
    c = client_for(user)
    assert c.post(API + "pro/cancel").status_code == 404  # nothing to cancel
    c.post(API + "pro/subscribe", {"interval": "monthly"}, format="json")
    r = c.post(API + "pro/cancel")
    assert r.status_code == 200 and r.json()["pro"]["active"] is True  # paid until the end
    sub = Subscription.objects.get(user=user)
    assert sub.status == "ending"
    Subscription.objects.filter(pk=sub.pk).update(next_bill_at=date.today())
    assert engine.run_billing_cycle()["subscriptions"] == 0  # never billed again


# ── custom profile URL ────────────────────────────────────────────────────────────────
@override_settings(FREELANCER_PRO_ENABLED=True)
def test_custom_profile_url_needs_pro_and_checks_the_address(db):
    user = UserFactory(role="freelancer")
    provider = make_provider(user, "old-name", ["A"], headline="Dev")
    other = make_provider(UserFactory(role="freelancer"), "taken-name", ["A"], headline="Dev")
    c = client_for(user)
    assert c.post(API + "pro/profile-url", {"slug": "new-name"}, format="json").status_code == 409
    Subscription.objects.create(user=user, plan=ent.PRO_PLAN, status="active")
    for bad in (
        "ab",
        "Has Space",
        "-lead",
        "trail-",
        "double--hyphen",
        "admin",
        "x" * 41,
        "taken-name",
        "TAKEN-name",
        "",
    ):
        r = c.post(API + "pro/profile-url", {"slug": bad}, format="json")
        assert r.status_code == 400, bad
    provider.refresh_from_db()
    assert provider.slug == "old-name"
    r = c.post(API + "pro/profile-url", {"slug": "New-Name"}, format="json")
    assert r.status_code == 200 and r.json()["slug"] == "new-name"
    provider.refresh_from_db()
    assert provider.slug == "new-name" and other.slug == "taken-name"
    assert (
        c.post(API + "pro/profile-url", {"slug": "new-name"}, format="json").status_code == 200
    )  # own address
    assert AuditLog.objects.filter(action="freelancer_pro.profile_url").exists()
    assert Provider.objects.filter(slug="new-name").count() == 1


# ── peer review of the first proposal ────────────────────────────────────────────────
def _reviewer():
    u = UserFactory(role="freelancer")
    p = make_provider(u, f"senior-{Provider.objects.count()}", ["A"], headline="Senior")
    p.completed_projects = 3
    p.save()
    return u


def test_a_new_provider_can_ask_for_a_review_of_the_first_proposal_only_once(db):
    user = UserFactory(role="freelancer")
    make_provider(user, "newbie-one", ["A"], headline="Dev")
    c = client_for(user)
    assert c.get(API + "review-requests").json()["state"]["canRequest"] is False  # no proposal yet
    first = _proposal(user, 1)
    state = c.get(API + "review-requests").json()["state"]
    assert state["canRequest"] is True and state["canReview"] is False
    assert state["proposalId"] == str(first.uuid)
    short = _proposal(UserFactory(role="freelancer"), 9, letter="short")
    assert (
        client_for(short.freelancer)
        .post(API + "review-requests", {"proposalId": str(short.uuid)}, format="json")
        .status_code
        == 400
    )
    r = c.post(API + "review-requests", {"proposalId": str(first.uuid)}, format="json")
    assert r.status_code == 201 and r.json()["status"] == "open"
    assert (
        c.post(API + "review-requests", {"proposalId": str(first.uuid)}, format="json").status_code
        == 400
    )
    assert c.get(API + "review-requests").json()["state"]["canRequest"] is False
    second = _proposal(user, 2)  # the second proposal is not the first
    assert (
        c.post(API + "review-requests", {"proposalId": str(second.uuid)}, format="json").status_code
        == 403
    )
    assert client_for(user).get(API + "launchpad").json()["mentor"]["request"]["status"] == "open"


def test_someone_with_a_delivery_cannot_ask_and_a_stranger_proposal_is_not_found(db):
    senior = _reviewer()
    prop = _proposal(senior, 3)
    assert (
        client_for(senior)
        .post(API + "review-requests", {"proposalId": str(prop.uuid)}, format="json")
        .status_code
        == 403
    )
    newbie = UserFactory(role="freelancer")
    make_provider(newbie, "newbie-two", ["A"], headline="Dev")
    assert (
        client_for(newbie)
        .post(API + "review-requests", {"proposalId": str(prop.uuid)}, format="json")
        .status_code
        == 404
    )


def test_an_experienced_provider_reads_only_the_cover_letter_and_leaves_one_comment(db):
    newbie = UserFactory(role="freelancer")
    make_provider(newbie, "newbie-three", ["A"], headline="Dev")
    prop = _proposal(newbie, 4)
    client_for(newbie).post(API + "review-requests", {"proposalId": str(prop.uuid)}, format="json")
    reviewer = _reviewer()
    c = client_for(reviewer)
    rows = c.get(API + "review-queue").json()["results"]
    assert len(rows) == 1 and rows[0]["coverLetter"] == LETTER
    assert set(rows[0]) == {"id", "status", "comment", "createdAt", "reviewedAt", "coverLetter"}
    rid = rows[0]["id"]
    url = f"{API}review-queue/{rid}/answer"
    assert c.post(url, {"comment": "too short"}, format="json").status_code == 400
    comment = "Lead with the outcome, then the plan. Name the first demo date."
    assert c.post(url, {"comment": comment}, format="json").status_code == 200
    assert c.post(url, {"comment": comment}, format="json").status_code == 404  # one comment only
    assert ProposalReviewRequest.objects.get().reviewer_id == reviewer.pk
    assert PlatformNotification.objects.filter(user=newbie, type="proposal_review.done").exists()
    seen = client_for(newbie).get(API + "review-requests").json()["state"]["request"]
    assert seen["status"] == "done" and seen["comment"] == comment
    assert c.get(API + "review-queue").json()["results"] == []


def test_review_queue_is_closed_to_new_providers_and_to_the_requester(db):
    newbie = UserFactory(role="freelancer")
    make_provider(newbie, "newbie-four", ["A"], headline="Dev")
    client_for(newbie).post(
        API + "review-requests", {"proposalId": str(_proposal(newbie, 5).uuid)}, format="json"
    )
    assert client_for(newbie).get(API + "review-queue").status_code == 403
    assert client_for(UserFactory()).get(API + "review-queue").status_code == 403
    me = _reviewer()
    own = _proposal(me, 6)
    ProposalReviewRequest.objects.create(proposal=own, requester=me)
    assert [
        r["id"] for r in client_for(me).get(API + "review-queue").json()["results"]
    ] != []  # newbie's
    mine = ProposalReviewRequest.objects.get(requester=me)
    assert (
        client_for(me)
        .post(f"{API}review-queue/{mine.uuid}/answer", {"comment": "x" * 30}, format="json")
        .status_code
        == 404
    )  # cannot review yourself
