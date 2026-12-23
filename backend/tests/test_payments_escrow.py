"""Spec 06: ledger rules, release split, auto-release, warranty, refunds, FSM."""

from __future__ import annotations

import random
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from django_fsm import TransitionNotAllowed

from apps.engagement import milestones as ms_service
from apps.engagement.models import Dispute, Milestone
from apps.finance import escrow, ledger, refunds
from apps.finance.models import (
    FeeSchedule,
    LedgerEntry,
    LedgerImmutable,
    LedgerTransaction,
    Order,
    PaymentIntent,
)
from apps.trust import engines
from apps.trust.models import Acceptance
from tests.factories import UserFactory
from tests.payments_helpers import auth, make_project, make_provider

pytestmark = pytest.mark.django_db


def bal(code, user=None):
    return ledger.account_balance(code, user=user)


# ── Ledger ───────────────────────────────────────────────────────────────────
def test_ledger_rows_cannot_be_changed_or_deleted():
    client = UserFactory()
    txn = ledger.fund_escrow("L-1", payer_user=client, amount=Decimal("10.00"))
    entry = txn.entries.first()
    entry.debit = Decimal("99")
    with pytest.raises(LedgerImmutable):
        entry.save()
    with pytest.raises(LedgerImmutable):
        entry.delete()
    with pytest.raises(LedgerImmutable):
        LedgerEntry.objects.all().update(debit=0)
    with pytest.raises(LedgerImmutable):
        LedgerTransaction.objects.all().delete()


def test_release_postings_always_balance_and_never_go_negative():
    """Random amounts and fee shares: debits equal credits, and no liability goes below zero."""
    rng = random.Random(7)
    for i in range(25):
        client = UserFactory()
        provider_user, provider = make_provider(slug=f"p{i}")
        gross = Decimal(rng.randint(100, 90000)) / 100
        fee = (gross * Decimal(rng.randint(0, 20)) / 100).quantize(Decimal("0.01"))
        warranty = (gross * Decimal(rng.randint(0, 10)) / 100).quantize(Decimal("0.01"))
        ledger.fund_escrow(f"F-{i}", payer_user=client, amount=gross)
        txn = ledger.post_release(
            f"R-{i}",
            client_user=client,
            provider_user=provider_user,
            gross=gross,
            fee=fee,
            warranty=warranty,
            enforce=True,
        )
        debit = sum(e.debit for e in txn.entries.all())
        credit = sum(e.credit for e in txn.entries.all())
        assert debit == credit == gross
        assert bal("client_funds", client) == Decimal("0.00")


def test_refund_cannot_exceed_held_funds():
    client = UserFactory()
    ledger.fund_escrow("F-x", payer_user=client, amount=Decimal("50.00"))
    with pytest.raises(ledger.InsufficientFunds):
        ledger.post_refund("R-x", client_user=client, amount=Decimal("60.00"))


# ── Fee split on release ─────────────────────────────────────────────────────
def test_release_splits_fee_and_the_last_milestone_takes_the_rounding():
    client = UserFactory()
    provider_user, provider = make_provider()
    project, ms = make_project(client, provider, ("100.00", "100.00", "100.00"), fee="10.00")
    for m in ms:
        engines.accept_milestone(m, user=client)
    total_fee = sum(Milestone.objects.get(pk=m.pk).platform_fee for m in ms)
    assert total_fee == Decimal("10.00")  # exactly the order fee, no 0.01 drift
    assert bal("platform_revenue") == Decimal("10.00")
    assert bal("provider_earnings", provider_user) == Decimal("300.00")
    assert bal("client_funds", client) == Decimal("0.00")
    project.order.refresh_from_db()
    assert project.order.status == "released"


def test_release_without_an_order_charges_no_fee():
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), order=False)
    engines.accept_milestone(ms[0], user=client)
    assert bal("provider_earnings", provider_user) == Decimal("100.00")
    assert bal("platform_revenue") == Decimal("0.00")


def test_fee_invoice_is_issued_once_and_numbers_have_no_gaps():
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00", "100.00"), fee="20.00")
    for m in ms:
        engines.accept_milestone(m, user=client)
    engines.accept_milestone(ms[0], user=client)  # second accept changes nothing
    from apps.finance.models import Invoice

    rows = list(Invoice.objects.filter(kind="platform_fee").order_by("sequence"))
    assert [r.sequence for r in rows] == [1, 2]
    assert rows[0].number.endswith("000001")
    assert rows[0].recipient_user == client


# ── Warranty ─────────────────────────────────────────────────────────────────
def test_warranty_hold_and_release():
    FeeSchedule.objects.create(name="w", warranty_percent=Decimal("10.00"), warranty_days=14)
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    engines.accept_milestone(ms[0], user=client)
    assert bal("warranty_hold", provider_user) == Decimal("10.00")
    assert bal("provider_earnings", provider_user) == Decimal("90.00")
    assert escrow.release_due_warranties() == {"released": 0}  # window still open
    Milestone.objects.filter(pk=ms[0].pk).update(warranty_until=timezone.now() - timedelta(days=1))
    assert escrow.release_due_warranties() == {"released": 1}
    assert escrow.release_due_warranties() == {"released": 0}  # once only
    assert bal("provider_earnings", provider_user) == Decimal("100.00")
    assert bal("warranty_hold", provider_user) == Decimal("0.00")


def test_client_can_release_warranty_early():
    FeeSchedule.objects.create(name="w", warranty_percent=Decimal("10.00"))
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    engines.accept_milestone(ms[0], user=client)
    r = auth(client).post(
        "/api/v1/finance/milestones/release-warranty",
        {"milestoneId": str(ms[0].uuid)},
        format="json",
    )
    assert r.status_code == 200 and r.json()["data"]["released"] is True
    stranger = auth(UserFactory()).post(
        "/api/v1/finance/milestones/release-warranty",
        {"milestoneId": str(ms[0].uuid)},
        format="json",
    )
    assert stranger.status_code == 404


# ── Submit, reminders, auto-release ──────────────────────────────────────────
def _submitted(amounts=("100.00",), fee="0.00"):
    client = UserFactory()
    provider_user, provider = make_provider()
    project, ms = make_project(client, provider, amounts, fee=fee)
    sub = ms_service.submit_milestone(ms[0], provider_user)
    return client, provider_user, project, sub


def test_submit_starts_the_timer_with_the_configured_days():
    FeeSchedule.objects.create(name="d", auto_release_days=5)
    client, _, _, ms = _submitted()
    assert ms.state == "submitted"
    delta = ms.auto_release_at - ms.submitted_at
    assert delta == timedelta(days=5)


def test_nothing_is_released_before_the_timer_ends():
    client, provider_user, _, ms = _submitted()
    assert escrow.auto_release_scan()["released"] == 0
    assert bal("provider_earnings", provider_user) == Decimal("0.00")


def test_auto_release_accepts_for_the_client_once_through_the_normal_path():
    client, provider_user, project, ms = _submitted(fee="10.00")
    Milestone.objects.filter(pk=ms.pk).update(auto_release_at=timezone.now() - timedelta(minutes=1))
    assert escrow.auto_release_scan()["released"] == 1
    assert escrow.auto_release_scan()["released"] == 0  # a second run pays nothing more
    acc = Acceptance.objects.get(milestone=ms)
    assert acc.decided_by_system is True and acc.decided_by is None and acc.note == "auto_release"
    assert LedgerTransaction.objects.filter(kind="release").count() == 1
    assert bal("provider_earnings", provider_user) == Decimal("100.00")
    assert bal("platform_revenue") == Decimal("10.00")
    assert Milestone.objects.get(pk=ms.pk).state == "released"


def test_client_accept_and_auto_release_race_pays_once():
    client, provider_user, _, ms = _submitted()
    Milestone.objects.filter(pk=ms.pk).update(auto_release_at=timezone.now() - timedelta(minutes=1))
    engines.accept_milestone(ms, user=client)
    assert escrow.auto_release_scan()["released"] == 0
    assert LedgerTransaction.objects.filter(kind="release").count() == 1


def test_open_dispute_stops_auto_release():
    client, _, project, ms = _submitted()
    Dispute.objects.create(project=project, opened_by=client, reason="x")
    Milestone.objects.filter(pk=ms.pk).update(auto_release_at=timezone.now() - timedelta(minutes=1))
    assert escrow.auto_release_scan()["released"] == 0
    assert LedgerTransaction.objects.filter(kind="release").count() == 0


def test_asking_for_changes_stops_the_timer():
    client, provider_user, _, ms = _submitted()
    r = auth(client).post(
        "/api/v1/finance/milestones/request-changes", {"milestoneId": str(ms.uuid)}, format="json"
    )
    assert r.status_code == 200
    ms.refresh_from_db()
    assert ms.auto_release_at is None and ms.state == "revision_requested"
    # Submitting again restarts it.
    again = ms_service.submit_milestone(ms, provider_user)
    assert again.auto_release_at is not None


def test_reminders_go_out_once_per_offset():
    client, _, _, ms = _submitted()
    now = timezone.now()
    Milestone.objects.filter(pk=ms.pk).update(auto_release_at=now + timedelta(days=2, hours=23))
    assert escrow.auto_release_scan(now)["reminders"] == 1  # T-3
    assert escrow.auto_release_scan(now)["reminders"] == 0
    Milestone.objects.filter(pk=ms.pk).update(auto_release_at=now + timedelta(hours=20))
    assert escrow.auto_release_scan(now)["reminders"] == 1  # T-1
    from apps.core.models import OutboxEvent

    sent = OutboxEvent.objects.filter(event_type="milestone.auto_release_reminder")
    assert sorted(e.payload["days_left"] for e in sent) == [1, 3]


def test_only_the_provider_submits_and_only_a_visible_milestone():
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider)
    body = {"milestoneId": str(ms[0].uuid)}
    assert (
        auth(client).post("/api/v1/finance/milestones/submit", body, format="json").status_code
        == 403
    )
    assert (
        auth(UserFactory())
        .post("/api/v1/finance/milestones/submit", body, format="json")
        .status_code
        == 404
    )
    assert (
        auth(provider_user)
        .post("/api/v1/finance/milestones/submit", body, format="json")
        .status_code
        == 200
    )


# ── Refunds ──────────────────────────────────────────────────────────────────
def test_cancel_before_start_refunds_in_full():
    client = UserFactory()
    _, provider = make_provider()
    project, ms = make_project(client, provider, ("100.00",), fee="0.00")
    r = auth(client).post(
        "/api/v1/finance/milestones/cancel", {"milestoneId": str(ms[0].uuid)}, format="json"
    )
    assert r.status_code == 200
    m = Milestone.objects.get(pk=ms[0].pk)
    assert m.state == "refunded" and m.payment == "refunded"
    assert bal("client_funds", client) == Decimal("0.00")
    assert bal("escrow") == Decimal("0.00")
    # A refunded milestone can never be accepted.
    with pytest.raises(Exception):
        engines.accept_milestone(m, user=client)
    assert LedgerTransaction.objects.filter(kind="release").count() == 0


def test_cancel_is_refused_once_work_started_or_for_the_provider():
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider)
    with pytest.raises(refunds.RefundRefused):
        refunds.cancel_before_start(ms[0], provider_user)
    ms_service.submit_milestone(ms[0], provider_user)
    with pytest.raises(refunds.RefundRefused):
        refunds.cancel_before_start(ms[0], client)


def test_mutual_partial_refund_needs_both_sides():
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    agreement = refunds.propose_partial_refund(ms[0], client, Decimal("30.00"))
    assert bal("client_funds", client) == Decimal("100.00")  # nothing moved yet
    with pytest.raises(refunds.RefundRefused):
        refunds.agree_partial_refund(agreement, client)  # the proposer cannot agree twice
    refunds.agree_partial_refund(agreement, provider_user)
    agreement.refresh_from_db()
    assert agreement.executed_at is not None
    assert bal("escrow") == Decimal("70.00")
    assert bal("provider_earnings", provider_user) == Decimal("70.00")
    assert Milestone.objects.get(pk=ms[0].pk).state == "split"
    again = refunds.agree_partial_refund(agreement, provider_user)  # runs once
    assert again.executed_at is not None
    assert bal("provider_earnings", provider_user) == Decimal("70.00")


def test_partial_refund_amount_is_bounded():
    client = UserFactory()
    _, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    for bad in ("0", "-5", "100.00", "250"):
        with pytest.raises(refunds.RefundRefused):
            refunds.propose_partial_refund(ms[0], client, Decimal(bad))


@pytest.mark.parametrize(
    "refund,provider_gets,client_back",
    [("100.00", "0.00", "100.00"), ("40.00", "60.00", "40.00"), ("0", "100.00", "0.00")],
)
def test_dispute_decision_refunds_splits_or_releases(refund, provider_gets, client_back):
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    m = Milestone.objects.get(pk=ms[0].pk)
    m.dispute()
    m.save()
    refunds.apply_dispute_decision(m, Decimal(refund))
    assert bal("provider_earnings", provider_user) == Decimal(provider_gets)
    assert bal("escrow") == Decimal("100.00") - Decimal(client_back)
    assert bal("client_funds", client) == Decimal("0.00")


def test_dispute_decision_needs_a_disputed_milestone():
    client = UserFactory()
    _, provider = make_provider()
    _, ms = make_project(client, provider)
    with pytest.raises(refunds.RefundRefused):
        refunds.apply_dispute_decision(ms[0], Decimal("10"))


# ── State machines ───────────────────────────────────────────────────────────
def test_order_and_intent_state_machines():
    order = Order.objects.create(provider_name="p", engagement="e", total=Decimal("10"))
    with pytest.raises(AttributeError):
        order.status = "funded"  # protected field: only transitions change it
    with pytest.raises(TransitionNotAllowed):
        order.release()  # not funded yet
    order.fund()
    order.release()
    assert order.status == "released"
    intent = PaymentIntent.objects.create(amount=Decimal("10"), status="processing")
    intent.succeed()
    with pytest.raises(TransitionNotAllowed):
        intent.fail()  # a success is never undone
    intent.refund()
    assert intent.status == "refunded"


def test_transitions_write_audit_and_outbox_rows():
    from apps.core.models import AuditLog, OutboxEvent

    order = Order.objects.create(provider_name="p", engagement="e", total=Decimal("10"))
    order.fund()
    assert OutboxEvent.objects.filter(
        event_type="order.fund", aggregate_id=str(order.uuid)
    ).exists()
    assert AuditLog.objects.filter(action="order.fund").exists()
