"""Spec 15 task 5: referral codes, fraud checks, rewards that wait for an accepted milestone."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.models import OutboxEvent
from apps.engagement.models import Milestone, Project
from apps.engine import registry, runner, subscriptions
from apps.engine.dispatch import event_payload
from apps.finance import ledger
from apps.finance.models import AccountType, Credit, LedgerTransaction
from apps.growth import referrals
from apps.growth.models import Referral, ReferralReward, ReferralStatus
from apps.talent.models import Provider
from apps.trust import engines as trust_engines
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def on(settings):
    settings.REFERRALS_ENABLED = True
    settings.REFERRAL_REWARD_AMOUNT = "25.00"
    settings.REFERRAL_REWARD_CURRENCY = "USD"
    settings.REFERRAL_MAX_PER_IP_PER_DAY = 3
    settings.REFERRAL_MAX_REWARDS_PER_REFERRER = 10


def _auth(user, device=None):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    if device:
        c.credentials(
            HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}",
            HTTP_X_DEVICE_ID=device,
        )
    return c


def _accepted_milestone(client_user, provider_user=None, slug="pv"):
    provider_user = provider_user or UserFactory(role="freelancer")
    provider = Provider.objects.create(
        owner_user=provider_user, provider_type="freelancer", slug=slug, name="Pv"
    )
    project = Project.objects.create(
        client_user=client_user, provider=provider, reference=f"PRJ-{slug}", name="Build",
        state="in_progress", currency="USD", budget_amount=Decimal("500"),
        started_at=date(2026, 8, 1),
    )  # fmt: skip
    ms = Milestone.objects.create(
        project=project, name="One", amount=Decimal("500"), currency="USD",
        payment="funded", acceptance="in_review", position=0,
    )  # fmt: skip
    escrow = ledger.get_account("escrow", AccountType.ASSET)
    liability = ledger.get_account("client_funds", AccountType.LIABILITY, user=client_user)
    ledger.post(
        f"SEED-{slug}",
        [(escrow, Decimal("500"), Decimal("0")), (liability, Decimal("0"), Decimal("500"))],
        kind="escrow",
    )
    trust_engines.accept_milestone(ms, user=client_user)
    return ms


def _run_event_engine(ms):
    event = OutboxEvent.objects.filter(
        event_type="milestone.accepted", aggregate_id=str(ms.uuid)
    ).get()
    return runner.execute("growth.referral_milestone", event_payload(event))


def test_code_is_stable_and_unique_per_user():
    a, b = UserFactory(), UserFactory()
    code_a = referrals.get_or_create_code(a)
    assert referrals.get_or_create_code(a).code == code_a.code
    assert referrals.get_or_create_code(b).code != code_a.code
    assert len(code_a.code) == 8


def test_disabled_programme_hides_the_endpoints(settings):
    settings.REFERRALS_ENABLED = False
    user = UserFactory()
    assert _auth(user).get("/api/v1/growth/referrals/me").json()["data"] == {"enabled": False}
    resp = _auth(user).post("/api/v1/growth/referrals/attach", {"code": "ABCDEFGH"}, format="json")
    assert resp.status_code == 404


def test_self_referral_is_refused():
    user = UserFactory()
    code = referrals.get_or_create_code(user).code
    resp = _auth(user).post("/api/v1/growth/referrals/attach", {"code": code}, format="json")
    assert resp.status_code == 400
    assert not Referral.objects.exists()


def test_attach_once_only_and_unknown_code_refused():
    referrer, new = UserFactory(), UserFactory()
    code = referrals.get_or_create_code(referrer).code
    client = _auth(new)
    assert client.post("/api/v1/growth/referrals/attach", {"code": "NOPE1234"}).status_code == 400
    assert client.post("/api/v1/growth/referrals/attach", {"code": code}).status_code == 201
    assert client.post("/api/v1/growth/referrals/attach", {"code": code}).status_code == 400
    assert Referral.objects.get().status == ReferralStatus.PENDING


def test_old_account_cannot_attach(settings):
    settings.REFERRAL_ATTACH_WINDOW_DAYS = 7
    referrer, old = UserFactory(), UserFactory()
    old.date_joined = timezone.now() - timedelta(days=30)
    old.save()
    code = referrals.get_or_create_code(referrer).code
    resp = _auth(old).post("/api/v1/growth/referrals/attach", {"code": code}, format="json")
    assert resp.status_code == 400


def test_ip_burst_holds_the_referral_without_telling_the_caller():
    referrer = UserFactory()
    code = referrals.get_or_create_code(referrer).code
    statuses = []
    for _ in range(5):
        user = UserFactory()
        resp = _auth(user).post("/api/v1/growth/referrals/attach", {"code": code}, format="json")
        assert resp.json()["data"] == {"status": "pending"}
        statuses.append(Referral.objects.get(referred=user))
    held = [r for r in statuses if r.status == ReferralStatus.HELD]
    assert [r.status for r in statuses[:3]] == [ReferralStatus.PENDING] * 3
    assert len(held) == 2 and all("ip_burst" in r.flags for r in held)
    assert all(r.ip_hash and "127.0.0.1" not in r.ip_hash for r in statuses)


def test_device_reuse_holds_the_referral():
    referrer = UserFactory()
    code = referrals.get_or_create_code(referrer).code
    for i in range(2):
        user = UserFactory()
        _auth(user, device="same-device").post("/api/v1/growth/referrals/attach", {"code": code})
    first, second = Referral.objects.order_by("created_at")
    assert first.status == ReferralStatus.PENDING
    assert second.status == ReferralStatus.HELD and "device_reuse" in second.flags


def test_reward_is_pending_until_the_first_accepted_milestone():
    referrer, referred = UserFactory(), UserFactory()
    referrals.attach(referred=referred, code=referrals.get_or_create_code(referrer).code)
    assert not ReferralReward.objects.exists()
    assert not Credit.objects.exists()
    assert not LedgerTransaction.objects.filter(kind="referral_reward").exists()

    ms = _accepted_milestone(client_user=referred)
    _run_event_engine(ms)

    referral = Referral.objects.get()
    assert referral.status == ReferralStatus.REWARDED and referral.milestone_uuid == str(ms.uuid)
    assert ReferralReward.objects.count() == 2
    assert Credit.objects.filter(user=referrer, amount=Decimal("25.00")).count() == 1
    assert Credit.objects.filter(user=referred, amount=Decimal("25.00")).count() == 1
    txns = LedgerTransaction.objects.filter(kind="referral_reward")
    assert txns.count() == 2
    for txn in txns:  # every posting balances: money never appears without a counter entry
        entries = txn.entries.all()
        assert sum(e.debit for e in entries) == sum(e.credit for e in entries) == Decimal("25.00")


def test_running_the_engine_twice_pays_once():
    referrer, referred = UserFactory(), UserFactory()
    referrals.attach(referred=referred, code=referrals.get_or_create_code(referrer).code)
    ms = _accepted_milestone(client_user=referred)
    _run_event_engine(ms)
    event = OutboxEvent.objects.get(event_type="milestone.accepted", aggregate_id=str(ms.uuid))
    again = runner.execute("growth.referral_milestone", event_payload(event))
    assert again.status == "skipped_duplicate"
    referrals.grant_rewards(Referral.objects.get())  # direct second call is also a no-op
    assert Credit.objects.count() == 2
    assert LedgerTransaction.objects.filter(kind="referral_reward").count() == 2


def test_held_referral_never_pays_out():
    referrer = UserFactory()
    code = referrals.get_or_create_code(referrer).code
    referred = UserFactory()
    referrals.attach(referred=referred, code=code, device_id="d1")
    other = UserFactory()
    referrals.attach(referred=other, code=code, device_id="d1")  # device reuse -> held
    ms = _accepted_milestone(client_user=other, slug="held")
    _run_event_engine(ms)
    assert Referral.objects.get(referred=other).status == ReferralStatus.HELD
    assert not ReferralReward.objects.exists()


def test_referrer_trading_with_the_referred_user_is_held():
    referrer, referred = UserFactory(), UserFactory(role="freelancer")
    referrals.attach(referred=referred, code=referrals.get_or_create_code(referrer).code)
    ms = _accepted_milestone(client_user=referrer, provider_user=referred, slug="collude")
    _run_event_engine(ms)
    referral = Referral.objects.get()
    assert referral.status == ReferralStatus.HELD
    assert "referrer_is_counterparty" in referral.flags
    assert not ReferralReward.objects.exists()


def test_referrer_cap_stops_the_referrer_reward_only(settings):
    settings.REFERRAL_MAX_REWARDS_PER_REFERRER = 1
    referrer = UserFactory()
    code = referrals.get_or_create_code(referrer).code
    users = [UserFactory() for _ in range(2)]
    for i, u in enumerate(users):
        referrals.attach(referred=u, code=code, device_id=f"dev{i}", ip=f"10.0.0.{i}")
        _run_event_engine(_accepted_milestone(client_user=u, slug=f"cap{i}"))
    assert ReferralReward.objects.filter(beneficiary=referrer).count() == 1
    assert ReferralReward.objects.filter(role="referred").count() == 2


def test_zero_amount_marks_rewarded_but_posts_nothing(settings):
    settings.REFERRAL_REWARD_AMOUNT = "0"
    referrer, referred = UserFactory(), UserFactory()
    referrals.attach(referred=referred, code=referrals.get_or_create_code(referrer).code)
    _run_event_engine(_accepted_milestone(client_user=referred))
    assert not Credit.objects.exists()
    assert not LedgerTransaction.objects.filter(kind="referral_reward").exists()


def test_engines_are_registered_and_subscribed():
    names = {s.name for s in registry.all_engines()}
    assert {"growth.referral_milestone", "growth.capture_funnel_event"} <= names
    assert "growth.referral_milestone" in subscriptions.subscribers("milestone.accepted")
    assert subscriptions.validate() == []
