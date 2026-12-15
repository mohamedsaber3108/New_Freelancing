"""Spec 09 gap closing: badges, the three fraud rules that had no test, and the spec 08 'Open
dispute' button reaching the spec 09 dispute function."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import VerificationCase
from apps.engagement.models import Dispute, Milestone
from apps.finance.models import Chargeback, PayoutDestination
from apps.platform.models import Conversation, Message
from apps.trust import fraud, levels
from apps.trust.models import BadgeKind, FraudSignal, ProviderBadge
from tests.factories import UserFactory
from tests.payments_helpers import auth, make_project, make_provider

pytestmark = pytest.mark.django_db


# ── 3. Fast responder badge ───────────────────────────────────────────────────────
def _talk(provider_user, minutes_to_reply, rounds):
    client = UserFactory()
    conv = Conversation.objects.create(title="chat", last_at=timezone.now())
    conv.members.add(client, provider_user)
    base = timezone.now() - timedelta(days=2)
    for i in range(rounds):
        t0 = base + timedelta(hours=i * 3)
        a = Message.objects.create(conversation=conv, sender=client, body=f"q{i}")
        b = Message.objects.create(conversation=conv, sender=provider_user, body=f"a{i}")
        Message.objects.filter(pk=a.pk).update(created_at=t0)
        Message.objects.filter(pk=b.pk).update(created_at=t0 + timedelta(minutes=minutes_to_reply))


def test_fast_responder_badge_is_awarded_for_quick_replies_and_revoked_when_slow():
    user, provider = make_provider(slug="fast")
    _talk(user, 10, 6)
    med, n = levels.median_first_reply_hours(provider)
    assert n == 6 and med < levels.FAST_REPLY_HOURS
    levels.sync_badges(provider)
    assert ProviderBadge.objects.filter(
        provider=provider, kind=BadgeKind.FAST_RESPONDER, revoked_at__isnull=True
    ).exists()
    for reply in Message.objects.filter(sender=user):
        asked = Message.objects.get(body=reply.body.replace("a", "q"))
        Message.objects.filter(pk=reply.pk).update(created_at=asked.created_at + timedelta(hours=5))
    levels.sync_badges(provider)
    assert not ProviderBadge.objects.filter(
        provider=provider, kind=BadgeKind.FAST_RESPONDER, revoked_at__isnull=True
    ).exists()


def test_fast_responder_needs_enough_samples():
    user, provider = make_provider(slug="few")
    _talk(user, 5, 2)
    assert levels.median_first_reply_hours(provider)[0] is None
    levels.sync_badges(provider)
    assert not provider.badges.filter(kind=BadgeKind.FAST_RESPONDER).exists()


def test_verified_pro_badge_is_idempotent_and_listed_in_the_public_view():
    _, provider = make_provider(slug="vp")
    assert levels.award(provider, BadgeKind.VERIFIED_PRO) is True
    assert levels.award(provider, BadgeKind.VERIFIED_PRO) is False
    assert [b["kind"] for b in levels.badges_view(provider)] == [BadgeKind.VERIFIED_PRO]
    assert levels.revoke(provider, BadgeKind.VERIFIED_PRO) is True
    assert levels.badges_view(provider) == []


# ── 9. the three fraud rules without a direct test ────────────────────────────────
def test_fund_and_cancel_rule_needs_three_refunded_milestones():
    client = UserFactory()
    _, provider = make_provider(slug="fc")
    _, ms = make_project(client, provider, ("10.00", "10.00", "10.00"), seed_ledger=False)
    Milestone.objects.filter(pk__in=[m.pk for m in ms[:2]]).update(state="refunded")
    assert fraud.rule_fund_and_cancel(timezone.now()) == 0
    Milestone.objects.filter(pk=ms[2].pk).update(state="refunded")
    assert fraud.rule_fund_and_cancel(timezone.now()) == 1
    sig = FraudSignal.objects.get(signal="fund_and_cancel")
    assert sig.subject_id == str(client.uuid) and sig.weight == 20
    assert fraud.rule_fund_and_cancel(timezone.now()) == 0  # same week: no copy


def test_chargeback_rule_flags_the_payer_once_and_ignores_unknown_orders():
    client = UserFactory()
    _, provider = make_provider(slug="cb")
    project, _ = make_project(client, provider)
    cb = Chargeback.objects.create(order_reference=str(project.order.uuid), amount="10")
    Chargeback.objects.create(order_reference="not-a-uuid")
    Chargeback.objects.create(order_reference="")
    assert fraud.rule_chargebacks(timezone.now()) == 1
    sig = FraudSignal.objects.get(signal="chargeback")
    assert sig.subject_id == str(client.uuid) and sig.weight == 40
    assert sig.evidence == {"chargeback": str(cb.uuid)}
    assert fraud.rule_chargebacks(timezone.now()) == 0


def test_kyc_payout_name_rule_flags_a_different_name_only_for_verified_people():
    user = UserFactory(first_name="Mona", last_name="Hassan")
    PayoutDestination.objects.create(user=user, label="Karim Adel", is_active=True)
    assert fraud.rule_kyc_payout_name(timezone.now()) == 0  # not identity-verified: no signal
    VerificationCase.objects.create(user=user, tier="identity", status="verified")
    assert fraud.rule_kyc_payout_name(timezone.now()) == 1
    assert FraudSignal.objects.get(signal="kyc_payout_name_mismatch").weight == 30
    PayoutDestination.objects.all().update(label="Mona M Hassan")
    other = UserFactory(first_name="Sara", last_name="Nabil")
    VerificationCase.objects.create(user=other, tier="identity", status="verified")
    PayoutDestination.objects.create(user=other, label="Sara Nabil", is_active=True)
    assert fraud.rule_kyc_payout_name(timezone.now()) == 0  # names share a word: no new signal


# ── 8 + spec 08: the workspace 'Open dispute' button uses the spec 09 function ──
def test_workspace_open_dispute_goes_through_the_spec_09_function():
    client = UserFactory()
    puser, provider = make_provider(slug="wd")
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    url = f"/api/v1/engagement/milestones/{ms[0].uuid}/dispute"
    r = auth(client).post(
        url,
        {"reason": "The delivered work is not what we agreed.", "reasonCode": "scope"},
        format="json",
    )
    assert r.status_code == 201, r.content
    d = Dispute.objects.get()  # exactly one; the response names it
    assert r.json()["data"]["disputeId"] == str(d.uuid)
    # Only the spec 09 function sets these two fields: the milestone link and the stage deadline.
    assert d.milestone_id == ms[0].pk and d.reason_code == "scope" and d.stage_due_at is not None
    ms[0].refresh_from_db()
    assert ms[0].state == "disputed"
    again = auth(client).post(
        url, {"reason": "The delivered work is not what we agreed."}, format="json"
    )
    assert again.status_code == 409


def test_workspace_open_dispute_defaults_the_reason_code_and_refuses_strangers():
    client = UserFactory()
    _, provider = make_provider(slug="wd2")
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    url = f"/api/v1/engagement/milestones/{ms[0].uuid}/dispute"
    body = {"reason": "Nothing was delivered at all."}
    assert auth(UserFactory()).post(url, body, format="json").status_code == 404
    r = auth(client).post(url, {**body, "reasonCode": "nonsense"}, format="json")
    assert r.status_code == 400
    assert auth(client).post(url, body, format="json").status_code == 201
    assert Dispute.objects.get().reason_code == "other"
