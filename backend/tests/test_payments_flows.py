"""Spec 06: per-milestone funding, payment links, payout batches, invoices, destinations,
engine registration. The mock gateway is used (the default), so nothing leaves the process."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.utils import timezone
from django_celery_beat.models import PeriodicTask

from apps.accounts import step_up
from apps.billing import batches
from apps.billing.models import PayoutBatch
from apps.engine import registry
from apps.finance import invoices, ledger
from apps.finance.models import (
    FeeSchedule,
    Invoice,
    Order,
    PaymentIntent,
    PaymentLink,
    PayoutDestination,
    ReconciliationMismatch,
    ReconciliationRun,
)
from tests.factories import UserFactory
from tests.payments_helpers import auth, make_project, make_provider

pytestmark = pytest.mark.django_db


def bal(code, user=None):
    return ledger.account_balance(code, user=user)


# ── Per-milestone funding ────────────────────────────────────────────────────
def test_per_milestone_order_funds_the_first_milestone_then_the_rest():
    client = UserFactory()
    order = Order.objects.create(
        user=client, provider_name="Ada", engagement="Build", currency="EGP",
        subtotal=Decimal("200.00"), total=Decimal("200.00"), funding_mode="per_milestone",
        milestones=[
            {"name": "A", "amount": "120.00", "due": "2027-01-01"},
            {"name": "B", "amount": "80.00", "due": "2027-02-01"},
        ],
    )  # fmt: skip
    r = auth(client).post("/api/v1/engagement/fund", {"checkoutId": str(order.uuid)}, format="json")
    assert r.status_code == 200 and r.json()["data"]["status"] == "funded"
    order.refresh_from_db()
    assert order.status == "funded"
    a, b = order.projects.get().milestones.order_by("position")
    assert (a.payment, b.payment) == ("funded", "unfunded")
    assert a.state == "funded"
    assert bal("escrow") == Decimal("120.00")  # only the first milestone was charged

    r2 = auth(client).post(
        "/api/v1/finance/milestones/fund", {"milestoneId": str(b.uuid)}, format="json"
    )
    assert r2.status_code == 200
    b.refresh_from_db()
    assert b.payment == "funded" and bal("escrow") == Decimal("200.00")
    again = auth(client).post(
        "/api/v1/finance/milestones/fund", {"milestoneId": str(b.uuid)}, format="json"
    )
    assert again.status_code == 409  # funded once
    assert bal("escrow") == Decimal("200.00")


def test_milestone_funding_ignores_a_client_amount_and_is_client_only():
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider, ("50.00",), funded=False, order=False)
    body = {"milestoneId": str(ms[0].uuid), "amount": 1}
    assert (
        auth(provider_user).post("/api/v1/finance/milestones/fund", body, format="json").status_code
        == 403
    )
    assert (
        auth(UserFactory()).post("/api/v1/finance/milestones/fund", body, format="json").status_code
        == 404
    )
    assert (
        auth(client).post("/api/v1/finance/milestones/fund", body, format="json").status_code == 200
    )
    assert PaymentIntent.objects.get(milestone_uuid=ms[0].uuid).amount == Decimal("50.00")
    assert bal("escrow") == Decimal("50.00")


def test_a_full_order_still_funds_every_milestone_at_once():
    client = UserFactory()
    order = Order.objects.create(
        user=client, provider_name="Ada", engagement="Build", currency="EGP",
        total=Decimal("100.00"), milestones=[{"name": "A", "amount": "100.00", "due": "2027-01-01"}],
    )  # fmt: skip
    r = auth(client).post("/api/v1/engagement/fund", {"checkoutId": str(order.uuid)}, format="json")
    assert r.json()["data"]["status"] == "funded"
    assert order.projects.get().milestones.get().payment == "funded"


# ── Payment links ────────────────────────────────────────────────────────────
def _link(owner, amount="250.00"):
    r = auth(owner).post(
        "/api/v1/finance/payment-links",
        {"title": "Logo design", "amount": amount, "description": "Final files"},
        format="json",
    )
    assert r.status_code == 201
    return r.json()["data"]


def test_payment_link_is_paid_once_by_someone_without_an_account(api_client):
    provider_user, _ = make_provider()
    link = _link(provider_user)
    page = api_client.get(f"/api/v1/finance/payment-links/{link['token']}")
    assert page.status_code == 200 and page.json()["data"]["amount"] == "250.00"
    # The pay call takes no amount: whatever is sent is ignored.
    paid = api_client.post(
        f"/api/v1/finance/payment-links/{link['token']}/pay", {"amount": "1"}, format="json"
    )
    assert paid.status_code == 200 and paid.json()["data"]["status"] == "succeeded"
    assert PaymentIntent.objects.get().amount == Decimal("250.00")
    assert bal("provider_earnings", provider_user) == Decimal("250.00")  # default fee is 0%
    assert bal("platform_revenue") == Decimal("0.00")
    assert PaymentLink.objects.get().status == "paid"
    second = api_client.post(
        f"/api/v1/finance/payment-links/{link['token']}/pay", {}, format="json"
    )
    assert second.status_code == 409
    assert bal("provider_earnings", provider_user) == Decimal("250.00")


def test_payment_link_fee_comes_from_the_fee_schedule():
    FeeSchedule.objects.create(name="l", payment_link_fee_pct=Decimal("4.00"))
    provider_user, _ = make_provider()
    link = _link(provider_user, "100.00")
    from rest_framework.test import APIClient

    APIClient().post(f"/api/v1/finance/payment-links/{link['token']}/pay", {}, format="json")
    assert bal("platform_revenue") == Decimal("4.00")
    assert bal("provider_earnings", provider_user) == Decimal("96.00")


def test_payment_link_rules(api_client):
    provider_user, _ = make_provider()
    assert api_client.post(
        "/api/v1/finance/payment-links", {"title": "x", "amount": "5"}
    ).status_code in (401, 403)
    for bad in ("0", "-1", "abc", "99999999"):
        r = auth(provider_user).post(
            "/api/v1/finance/payment-links", {"title": "x", "amount": bad}, format="json"
        )
        assert r.status_code == 400
    assert (
        auth(provider_user)
        .post("/api/v1/finance/payment-links", {"title": " ", "amount": "5"}, format="json")
        .status_code
        == 400
    )
    assert api_client.get("/api/v1/finance/payment-links/nope").status_code == 404
    # Cancelled or expired links cannot be paid.
    link = _link(provider_user)
    PaymentLink.objects.update(status="cancelled")
    assert (
        api_client.post(
            f"/api/v1/finance/payment-links/{link['token']}/pay", {}, format="json"
        ).status_code
        == 409
    )


def test_my_links_are_private():
    a, _ = make_provider("a")
    b, _ = make_provider("b")
    _link(a)
    assert auth(b).get("/api/v1/finance/payment-links").json()["data"]["results"] == []
    assert len(auth(a).get("/api/v1/finance/payment-links").json()["data"]["results"]) == 1


# ── Payout batches ───────────────────────────────────────────────────────────
def _earner(slug, amount="1000.00", level="identity", destination=True, verified=True):
    user, provider = make_provider(slug, level)
    earnings = ledger.get_account("provider_earnings", "liability", user=user)
    clients = ledger.get_account("client_funds", "liability", user=None)
    ledger.post(
        f"EARN-{slug}",
        [(clients, Decimal(amount), Decimal("0")), (earnings, Decimal("0"), Decimal(amount))],
        kind="release",
    )
    if destination:
        PayoutDestination.objects.create(
            user=user, kind="bank", provider_token="ref", display_mask="•••• 1234",
            is_active=True, verified=verified,
        )  # fmt: skip
    return user


def test_batch_skips_people_who_are_not_eligible_and_says_why():
    ok = _earner("ok")
    _earner("small", amount="100.00")
    _earner("nodest", destination=False)
    _earner("unverified", destination=True, verified=False)
    _earner("kyc", level="email")
    batch, skipped = batches.build_batch()
    assert [i.provider_user for i in batch.items.all()] == [ok]
    assert skipped == {"below_minimum": 1, "no_destination": 2, "verification_level": 1}
    assert batch.status == "draft" and batch.total_amount == Decimal("1000.00")


def test_batch_skips_a_destination_in_cooldown_and_a_reconciliation_block():
    from apps.finance import payout_safety

    cool = _earner("cool")
    new = PayoutDestination.objects.create(
        user=cool, kind="bank", provider_token="r2", display_mask="9"
    )
    payout_safety.request_destination_change(cool, new)
    blocked = _earner("blocked")
    intent = PaymentIntent.objects.create(
        amount=Decimal("1"), reference="PAY-B", status="succeeded"
    )
    run = ReconciliationRun.objects.create(provider="paymob")
    ReconciliationMismatch.objects.create(
        run=run, mismatch_type="amount_mismatch", payment_reference="PAY-B"
    )
    # Tie the mismatch to `blocked` through a payment link they own.
    link = PaymentLink.objects.create(owner=blocked, token="t", title="x", amount=Decimal("1"))
    PaymentIntent.objects.filter(pk=intent.pk).update(payment_link=link)
    batch, skipped = batches.build_batch()
    assert batch.item_count == 0
    assert skipped == {"destination_cooldown": 1, "reconciliation_mismatch": 1}


def test_maker_checker_export_and_paid_flow():
    user = _earner("p1")
    maker = UserFactory(is_staff=True)
    checker = UserFactory(is_staff=True)
    batch, _ = batches.build_batch(maker=maker)
    with pytest.raises(batches.BatchError):
        batches.export_batch(batch)  # not approved yet
    with pytest.raises(batches.BatchError):
        batches.approve_batch(batch, maker)  # the maker cannot check their own batch
    with pytest.raises(batches.BatchError):
        batches.approve_batch(batch, UserFactory())  # not staff
    batches.approve_batch(batch, checker)
    assert bal("provider_earnings", user) == Decimal("1000.00")  # nothing moved yet
    csv_text = batches.export_batch(batch)
    assert "•••• 1234" in csv_text and "ref" not in csv_text.split("\n", 1)[1]
    assert bal("provider_earnings", user) == Decimal("0.00")
    assert bal("payouts_in_transit", user) == Decimal("1000.00")
    batches.export_batch(batch)  # exporting again re-downloads, posts nothing more
    assert bal("payouts_in_transit", user) == Decimal("1000.00")
    batches.mark_batch_paid(batch)
    assert bal("payouts_in_transit", user) == Decimal("0.00")
    with pytest.raises(batches.BatchError):
        batches.mark_batch_paid(batch)


def test_export_rechecks_blocks_made_after_drafting():
    from apps.finance import payout_safety

    user = _earner("late")
    batch, _ = batches.build_batch(maker=UserFactory(is_staff=True))
    batches.approve_batch(batch, UserFactory(is_staff=True))
    new = PayoutDestination.objects.create(
        user=user, kind="bank", provider_token="r3", display_mask="7"
    )
    payout_safety.request_destination_change(user, new)
    with pytest.raises(batches.BatchError):
        batches.export_batch(batch)
    assert bal("payouts_in_transit", user) == Decimal("0.00")


def test_weekly_job_pays_at_once_unless_approval_is_required(settings):
    from apps.billing import engine

    user = _earner("legacy", destination=False)
    batch = engine.process_all_payouts()
    assert batch.status == "processed" and bal("provider_earnings", user) == Decimal("0.00")
    settings.PAYOUT_REQUIRE_APPROVAL = True
    _earner("new")
    drafted = engine.process_all_payouts()
    assert drafted.status == "draft" and PayoutBatch.objects.filter(status="draft").count() == 1


# ── Payout destinations ──────────────────────────────────────────────────────
def test_adding_a_destination_needs_step_up_and_starts_in_cooldown():
    user, _ = make_provider()
    body = {"kind": "bank", "mask": "•••• 4321", "reference": "acct-ref-1", "label": "Main"}
    assert (
        auth(user).post("/api/v1/finance/payout-destinations", body, format="json").status_code
        == 403
    )
    c = auth(user)
    c.credentials(**{**c._credentials, step_up.HEADER: step_up.issue(user)})
    r = c.post("/api/v1/finance/payout-destinations", body, format="json")
    assert r.status_code == 201 and r.json()["data"]["active"] is False
    listed = auth(user).get("/api/v1/finance/payout-destinations").json()["data"]["results"]
    assert listed[0]["mask"] == "•••• 4321" and "reference" not in listed[0]
    assert "acct-ref-1" not in str(listed)
    # The list tells the screen when the hold ends, so it need not guess the number of hours.
    assert listed[0]["cooldownUntil"] and listed[0]["active"] is False
    # Another user sees none of it.
    assert (
        auth(UserFactory()).get("/api/v1/finance/payout-destinations").json()["data"]["results"]
        == []
    )
    assert PayoutDestination.objects.get().is_active is False  # cooling-off still applies


# ── Invoices, statements, tax hook ───────────────────────────────────────────
def _invoice(user, project="Build <b>", number=None):
    seq, num = invoices.next_number()
    return Invoice.objects.create(
        number=number or num, sequence=seq, kind="platform_fee", recipient_user=user,
        client=user.email, project=project, amount=Decimal("12.00"), currency="EGP",
        issued_at=timezone.now().date(), status="paid",
        lines=[{"key": "platform_fee", "amount": "10.00"}, {"key": "tax", "amount": "2.00"}],
    )  # fmt: skip


def test_invoice_numbers_are_sequential_per_entity_and_year():
    nums = [invoices.next_number()[0] for _ in range(3)]
    assert nums == [1, 2, 3]
    assert invoices.next_number("other")[0] == 1
    assert invoices.next_number(year=2020)[0] == 1


def test_invoice_html_is_escaped_bilingual_and_recipient_only():
    user = UserFactory()
    inv = _invoice(user)
    en = auth(user).get(f"/api/v1/finance/invoices/{inv.uuid}/html?lang=en")
    ar = auth(user).get(f"/api/v1/finance/invoices/{inv.uuid}/html?lang=ar")
    assert en.status_code == 200 and b"Tax invoice" in en.content and b"Build <b>" not in en.content
    assert b"&lt;b&gt;" in en.content
    assert "dir='rtl'" in ar.content.decode() and "فاتورة ضريبية" in ar.content.decode()
    assert auth(UserFactory()).get(f"/api/v1/finance/invoices/{inv.uuid}/html").status_code == 404


def test_statement_csv_lists_only_my_invoices_and_blocks_formulas():
    user = UserFactory()
    _invoice(user, project="=HYPERLINK(1)")
    _invoice(UserFactory())
    now = timezone.now()
    r = auth(user).get(f"/api/v1/finance/statements?year={now.year}&month={now.month}")
    text = r.content.decode()
    assert r.status_code == 200
    assert "'=HYPERLINK(1)" in text and text.count("USAM-") == 1
    assert auth(user).get("/api/v1/finance/statements?month=13").status_code == 400


def test_tax_provider_is_a_noop_that_says_so():
    result = invoices.get_tax_provider().submit(None)
    assert result["submitted"] is False


# ── Engines and schedules ────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "name",
    [
        "payment.process_webhook",
        "payment.process_mpgs_event",
        "payment.poll_stuck_intents",
        "escrow.auto_release_scan",
        "escrow.release_warranties",
        "finance.reconcile_daily",
    ],
)
def test_money_engines_are_registered_on_the_critical_queue(name):
    assert registry.get(name).queue == "critical"


def test_payment_schedules_are_seeded_in_the_database():
    tasks = set(PeriodicTask.objects.values_list("task", flat=True))
    assert {
        "usam.finance.poll_stuck_intents",
        "usam.finance.auto_release_scan",
        "usam.finance.release_warranties",
        "usam.finance.reconcile_daily",
    } <= tasks


def test_reconcile_engine_skips_when_paymob_is_not_selected():
    from apps.engine import runner

    run = runner.execute("finance.reconcile_daily", {"run_key": "t"})
    assert run.status == "succeeded"
    assert "skipped" in str(run.result)


def test_default_fee_schedule_row_has_the_old_code_values():
    fs = FeeSchedule.objects.get(name="default")
    assert (fs.platform_fee_pct, fs.payment_processing_pct, fs.rush_surcharge_pct) == (
        Decimal("10.00"),
        Decimal("2.90"),
        Decimal("15.00"),
    )


def test_finance_overview_reads_the_ledger():
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider, ("1000.00",), fee="0.00")
    seen = auth(client).get("/api/v1/platform/finance").json()["data"]
    assert seen["pending"] == "1,000" and seen["currency"] == "EGP"
    from apps.trust import engines

    engines.accept_milestone(ms[0], user=client)
    after = auth(provider_user).get("/api/v1/platform/finance").json()["data"]
    assert after["balance"] == "1,000"
    rows = {r["label"]: r["value"] for r in after["breakdown"]}
    assert rows["In escrow"] == "0" and rows["In transit"] == "0"
