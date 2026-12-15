"""Spec 09 tasks 7-9: dispute workflow and money outcomes, the staff Dispute Desk, fraud signals,
risk score and payout hold."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import step_up
from apps.accounts.models import AccountStatus, LoginEvent, Role
from apps.core.models import AuditLog
from apps.engagement.models import Dispute, Milestone
from apps.finance import ledger
from apps.finance.payout_safety import payouts_allowed
from apps.trust import disputes, engines, fraud
from apps.trust.models import DisputeDecision, FraudSignal, RiskProfile
from tests.factories import UserFactory
from tests.payments_helpers import auth, make_project, make_provider

pytestmark = pytest.mark.django_db

API = "/api/v1/"


def _staff(**kw):
    kw.setdefault("role", Role.PLATFORM_ADMIN)
    return UserFactory(is_staff=True, status=AccountStatus.ACTIVE, **kw)


def _stepped(user):
    c = APIClient()
    c.credentials(
        HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}",
        HTTP_X_STEP_UP_TOKEN=step_up.issue(user),
    )
    return c


def bal(code, user=None):
    return ledger.account_balance(code, user=user)


@pytest.fixture(autouse=True)
def _fresh_throttles():
    from django.core.cache import cache

    cache.clear()  # the dispute_open scope is per hour


def _setup():
    client = UserFactory()
    provider_user, provider = make_provider(slug=f"p{UserFactory._meta.model.objects.count()}")
    project, ms = make_project(client, provider, ("100.00",), fee="0.00", seed_ledger=False)
    from apps.finance.models import AccountType

    escrow = ledger.get_account("escrow", AccountType.ASSET)
    liab = ledger.get_account("client_funds", AccountType.LIABILITY, user=client)
    ledger.post(
        f"SEED-{project.uuid.hex}",
        [(escrow, Decimal("100.00"), Decimal("0")), (liab, Decimal("0"), Decimal("100.00"))],
        kind="escrow",
    )
    return client, provider_user, project, ms[0]


def _open(client, m):
    resp = auth(client).post(
        API + "trust/disputes/open",
        {"milestoneId": str(m.uuid), "reasonCode": "quality", "reason": "Not what we agreed."},
        format="json",
    )
    assert resp.status_code == 200, resp.content
    return Dispute.objects.get(uuid=resp.json()["data"]["id"])


# ── 7. dispute workflow ────────────────────────────────────────────────────────────
def test_open_freezes_the_milestone_and_blocks_accept():
    client, provider_user, project, m = _setup()
    d = _open(client, m)
    m.refresh_from_db()
    assert m.state == "disputed" and d.stage_due_at is not None
    with pytest.raises(engines.MilestoneDisputed):
        engines.accept_milestone(m, user=client)
    again = auth(provider_user).post(
        API + "trust/disputes/open",
        {"milestoneId": str(m.uuid), "reasonCode": "late", "reason": "x"},
        format="json",
    )
    assert again.status_code == 409


def test_only_parties_can_open_or_read():
    client, _, _, m = _setup()
    stranger = UserFactory()
    r = auth(stranger).post(
        API + "trust/disputes/open",
        {"milestoneId": str(m.uuid), "reasonCode": "quality", "reason": "x"},
        format="json",
    )
    assert r.status_code == 404
    d = _open(client, m)
    assert auth(stranger).get(API + f"trust/disputes/{d.uuid}").status_code == 404
    assert auth(client).get(API + f"trust/disputes/{d.uuid}").status_code == 200


def test_unfunded_milestone_cannot_be_disputed():
    client = UserFactory()
    _, provider = make_provider()
    _, ms = make_project(client, provider, funded=False)
    with pytest.raises(disputes.DisputeRefused):
        disputes.open_dispute(client, ms[0].uuid, "quality", "x")


def test_evidence_and_settlement_split_go_through_the_ledger():
    client, provider_user, _, m = _setup()
    d = _open(client, m)
    disputes.add_evidence(provider_user, d.uuid, text="Delivered on time, see the files.")
    d.refresh_from_db()
    assert d.status == "evidence"
    # The client tries to send a fake amount to the provider: the server works it out.
    r = auth(client).post(
        API + f"trust/disputes/{d.uuid}/proposals",
        {"amountToClient": "40.00", "amountToProvider": "999"},
        format="json",
    )
    proposal_id = r.json()["data"]["id"]
    # Accepting a split moves money: step-up first.
    assert (
        auth(provider_user)
        .post(
            API + f"trust/dispute-proposals/{proposal_id}/respond", {"accept": True}, format="json"
        )
        .status_code
        == 403
    )
    assert auth(client).post(
        API + f"trust/dispute-proposals/{proposal_id}/respond", {"accept": True}, format="json"
    ).status_code in (
        403,
        409,
    )  # own proposal
    ok = _stepped(provider_user).post(
        API + f"trust/dispute-proposals/{proposal_id}/respond", {"accept": True}, format="json"
    )
    assert ok.status_code == 200
    d.refresh_from_db()
    assert d.status == "resolved"
    assert bal("provider_earnings", provider_user) == Decimal("60.00")
    assert bal("escrow") == Decimal("60.00")  # 40 went back to the client
    assert Milestone.objects.get(pk=m.pk).state == "split"
    assert AuditLog.objects.filter(action="dispute.dispute_resolved").exists()


def test_proposal_amount_is_bounded():
    client, _, _, m = _setup()
    d = _open(client, m)
    with pytest.raises(Exception):
        disputes.propose_split(client, d.uuid, "150.00")
    with pytest.raises(Exception):
        disputes.propose_split(client, d.uuid, "-1")


def test_mediator_decision_needs_maker_checker_and_step_up():
    client, provider_user, _, m = _setup()
    d = _open(client, m)
    maker, checker = _staff(), _staff()
    assert _stepped(maker).post(API + f"staff/disputes/{d.uuid}/mediation").status_code == 200
    # no step-up: refused
    plain = APIClient()
    plain.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(maker).access_token}")
    body = {"refundAmount": "100.00", "rationale": "Nothing was delivered."}
    assert (
        plain.post(API + f"staff/disputes/{d.uuid}/decision", body, format="json").status_code
        == 403
    )
    r = _stepped(maker).post(API + f"staff/disputes/{d.uuid}/decision", body, format="json")
    assert r.status_code == 200 and r.json()["data"]["dispute"] == "escalated"
    assert bal("escrow") == Decimal("100.00")  # nothing moved yet
    # the maker cannot approve their own decision
    same = _stepped(maker).post(
        API + f"staff/disputes/{d.uuid}/approval", {"approve": True}, format="json"
    )
    assert same.status_code == 403
    ok = _stepped(checker).post(
        API + f"staff/disputes/{d.uuid}/approval", {"approve": True}, format="json"
    )
    assert ok.status_code == 200 and ok.json()["data"]["status"] == "executed"
    assert bal("escrow") == Decimal("0.00")
    assert bal("provider_earnings", provider_user) == Decimal("0.00")
    assert Milestone.objects.get(pk=m.pk).state == "refunded"
    # a repeat does nothing
    again = _stepped(checker).post(
        API + f"staff/disputes/{d.uuid}/approval", {"approve": True}, format="json"
    )
    assert again.status_code == 409


def test_checker_can_send_a_decision_back_to_mediation():
    client, provider_user, _, m = _setup()
    d = _open(client, m)
    maker, checker = _staff(), _staff()
    disputes.start_mediation(maker, d.uuid)
    disputes.propose_decision(maker, d.uuid, "0", "Work matches the brief.")
    disputes.approve_decision(checker, d.uuid, False, "Look at the evidence again.")
    d.refresh_from_db()
    assert d.status == "mediation"
    # a new decision can be proposed after a rejection
    disputes.propose_decision(maker, d.uuid, "0", "Second look: still matches.")
    disputes.approve_decision(checker, d.uuid, True)
    assert bal("provider_earnings", provider_user) == Decimal("100.00")


def test_no_checker_below_threshold(settings):
    settings.DISPUTE_CHECKER_MIN_AMOUNT = "500"
    client, provider_user, _, m = _setup()
    d = _open(client, m)
    staff = _staff()
    disputes.start_mediation(staff, d.uuid)
    decision = disputes.propose_decision(staff, d.uuid, "30.00", "Partly delivered.")
    decision.refresh_from_db()
    assert decision.status == "executed"
    assert bal("provider_earnings", provider_user) == Decimal("70.00")


def test_party_staff_cannot_mediate_own_dispute():
    client, provider_user, _, m = _setup()
    provider_user.is_staff = True
    provider_user.role = Role.PLATFORM_ADMIN
    provider_user.save()
    d = _open(client, m)
    with pytest.raises(Exception):
        disputes.start_mediation(provider_user, d.uuid)


def test_failed_execution_rolls_back(monkeypatch):
    client, provider_user, _, m = _setup()
    d = _open(client, m)
    disputes.start_mediation(_staff(), d.uuid)
    settings_staff = _staff()
    from apps.finance import refunds

    def boom(*a, **k):
        raise RuntimeError("provider down")

    monkeypatch.setattr(refunds, "_return_money", boom)
    from django.conf import settings

    monkeypatch.setattr(settings, "DISPUTE_CHECKER_MIN_AMOUNT", "1000")
    with pytest.raises(RuntimeError):
        disputes.propose_decision(settings_staff, d.uuid, "50", "split")
    d.refresh_from_db()
    assert d.status == "mediation"
    assert not DisputeDecision.objects.filter(dispute=d).exists()
    assert Milestone.objects.get(pk=m.pk).state == "disputed"
    assert bal("escrow") == Decimal("100.00")


def test_deadline_engine_moves_to_mediation_and_reminds_once():
    client, _, _, m = _setup()
    d = _open(client, m)
    Dispute.objects.filter(pk=d.pk).update(stage_due_at=timezone.now() + timedelta(hours=20))
    assert disputes.run_deadlines()["reminders"] == 1
    assert disputes.run_deadlines()["reminders"] == 0  # same reminder not sent twice
    d.refresh_from_db()
    assert sorted(d.reminders_sent) == ["negotiation:1d", "negotiation:3d"]
    Dispute.objects.filter(pk=d.pk).update(stage_due_at=timezone.now() - timedelta(minutes=1))
    assert disputes.run_deadlines()["moved_to_mediation"] == 1
    d.refresh_from_db()
    assert d.status == "mediation" and d.stage_due_at > timezone.now()


def test_trust_engines_are_registered():
    from apps.engine import registry

    for name in ("reviews.reveal", "trust.evaluate_levels", "disputes.run_deadlines", "fraud.scan"):
        assert registry.get(name).queue in registry.QUEUES


# ── 8. Dispute Desk (staff API) ─────────────────────────────────────────────────────
def test_desk_sorts_by_deadline_with_sla_and_detail(django_assert_max_num_queries):
    staff = _staff()
    made = []
    for hours in (100, 5, -2):
        client, _, _, m = _setup()
        d = _open(client, m)
        Dispute.objects.filter(pk=d.pk).update(stage_due_at=timezone.now() + timedelta(hours=hours))
        made.append(d)
    c = _stepped(staff)
    with django_assert_max_num_queries(12):
        rows = c.get(API + "staff/disputes").json()["data"]["results"]
    states = [r["sla"]["state"] for r in rows]
    assert states == ["overdue", "due_soon", "on_track"]
    detail = c.get(API + f"staff/disputes/{made[0].uuid}").json()["data"]
    assert "evidence_items" in detail and "decisions" in detail
    assert auth(UserFactory()).get(API + "staff/disputes").status_code == 403


def test_ai_summary_is_deterministic_and_neutral():
    client, provider_user, _, m = _setup()
    d = _open(client, m)
    r = _stepped(_staff()).post(
        API + "staff/ai/dispute-summary", {"disputeId": str(d.uuid)}, format="json"
    )
    assert r.status_code == 200
    body = r.json()["data"]
    assert body["baseline"]["client_position"]["claims"] == ["Not what we agreed."]
    assert "recommend" not in str(body).lower()


# ── 9. fraud ─────────────────────────────────────────────────────────────────────────
def test_shared_device_rule_scores_and_holds_payouts():
    users = [UserFactory() for _ in range(3)]
    for u in users:
        LoginEvent.objects.create(user=u, result="success", device="Pixel 7", ip="10.0.0.5")
    FraudSignal.objects.create(
        subject_type="user", subject_id=str(users[0].uuid), signal="chargeback",
        weight=40, dedupe_key="test-cb",
    )  # fmt: skip
    out = fraud.run_scan()
    assert out["signals_created"] >= 3
    assert fraud.run_scan()["signals_created"] == 0  # dedupe: no copies
    p = RiskProfile.objects.get(user=users[0])
    assert p.score == 65 and p.band == "hold" and p.payout_hold
    assert payouts_allowed(users[0]) is False
    assert payouts_allowed(users[1]) is True  # 25: below the review band
    assert RiskProfile.objects.get(user=users[1]).band == "low"


def test_staff_clear_hold_and_dismiss_need_reason_and_step_up():
    u = UserFactory()
    FraudSignal.objects.create(
        subject_type="user", subject_id=str(u.uuid), signal="chargeback", weight=60, dedupe_key="x1"
    )
    fraud.run_scan()
    assert payouts_allowed(u) is False
    staff = _staff()
    plain = APIClient()
    plain.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(staff).access_token}")
    url = API + f"staff/fraud/users/{u.uuid}/clear-hold"
    assert plain.post(url, {"reason": "Checked"}, format="json").status_code == 403
    assert _stepped(staff).post(url, {}, format="json").status_code == 400
    assert (
        _stepped(staff)
        .post(url, {"reason": "Bank confirmed the account."}, format="json")
        .status_code
        == 200
    )
    assert payouts_allowed(u) is True
    fraud.run_scan()  # no new signal: the hold stays cleared
    assert payouts_allowed(u) is True


def test_restriction_needs_a_confirmed_signal_and_a_person():
    u = UserFactory()
    sig = FraudSignal.objects.create(
        subject_type="user",
        subject_id=str(u.uuid),
        signal="review_ring",
        weight=25,
        dedupe_key="r1",
    )
    staff = _staff()
    c = _stepped(staff)
    assert (
        c.post(
            API + f"staff/fraud/signals/{sig.uuid}/restrict", {"reason": "x"}, format="json"
        ).status_code
        == 409
    )
    assert (
        c.post(
            API + f"staff/fraud/signals/{sig.uuid}/review",
            {"decision": "confirm", "reason": "Ring of 3 accounts"},
            format="json",
        ).status_code
        == 200
    )
    u.refresh_from_db()
    assert u.is_active  # confirming does not restrict
    assert (
        c.post(
            API + f"staff/fraud/signals/{sig.uuid}/restrict",
            {"reason": "Confirmed ring"},
            format="json",
        ).status_code
        == 200
    )
    u.refresh_from_db()
    assert not u.is_active and u.status == "suspended"


def test_fraud_queue_is_staff_only_and_lists_open_signals():
    u = UserFactory()
    FraudSignal.objects.create(
        subject_type="user", subject_id=str(u.uuid), signal="chargeback", weight=40, dedupe_key="q1"
    )
    FraudSignal.objects.create(
        subject_type="user", subject_id=str(u.uuid), signal="contact_masked", weight=0
    )
    c = _stepped(_staff())
    rows = c.get(API + "staff/fraud/signals?status=open").json()["data"]["results"]
    assert [r["signal"] for r in rows] == ["chargeback"]  # raw masking events are inputs only
    assert auth(u).get(API + "staff/fraud/signals").status_code == 403


def test_review_ring_and_masked_contact_rules():
    from apps.talent.models import Provider
    from apps.trust.models import Review

    people = [UserFactory() for _ in range(4)]
    provs = [
        Provider.objects.create(
            owner_user=p, provider_type="freelancer", slug=f"r{i}", name=f"R{i}"
        )
        for i, p in enumerate(people)
    ]
    for a in range(4):
        for b in range(4):
            if a != b:
                Review.objects.create(author=people[a], provider=provs[b], rating=5)
    for _ in range(3):
        FraudSignal.objects.create(
            subject_type="user", subject_id=str(people[0].uuid), signal="contact_masked"
        )
    fraud.run_scan()
    rules = set(
        FraudSignal.objects.filter(subject_id=str(people[0].uuid), weight__gt=0).values_list(
            "signal", flat=True
        )
    )
    assert {"review_ring", "masked_contact_attempts"} <= rules


def test_eligible_milestones_are_the_callers_funded_ones():
    client, provider_user, _, m = _setup()
    rows = auth(client).get(API + "trust/disputes/eligible").json()["data"]["results"]
    assert [r["id"] for r in rows] == [str(m.uuid)]
    assert auth(UserFactory()).get(API + "trust/disputes/eligible").json()["data"]["results"] == []
    _open(client, m)
    assert auth(provider_user).get(API + "trust/disputes/eligible").json()["data"]["results"] == []


def test_summary_uses_workflow_evidence_with_sides():
    from apps.ai.dalel.dispute import DISPUTE, payload_from_dispute

    client, provider_user, _, m = _setup()
    d = _open(client, m)
    disputes.add_evidence(client, d.uuid, text="The logo was missing.")
    disputes.add_evidence(provider_user, d.uuid, text="Logo sent on day 3.")
    payload = payload_from_dispute(Dispute.objects.get(pk=d.pk))
    assert {e["side"] for e in payload["evidence"]} == {"client", "provider"}
    base = DISPUTE.baseline(payload, None)
    assert base["client_position"]["supported"] == ["Not what we agreed."]
    assert len(base["timeline"]) == 2


def test_trust_profile_hides_score_below_minimum_and_lists_badges():
    provider_user, provider = make_provider(slug="tp")
    data = auth(provider_user).get(API + "platform/trust").json()["data"]
    assert data["dss"]["visible"] is False and data["score"] == 0
    assert data["badges"] == []
