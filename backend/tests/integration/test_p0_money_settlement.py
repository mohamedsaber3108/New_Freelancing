"""Ledger uniqueness, single settlement path, webhook store and amount checks."""

import importlib
from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.finance import commerce, ledger
from apps.finance.models import (
    LedgerEntry,
    LedgerTransaction,
    OrderStatus,
    PaymentIntent,
    PaymentStatus,
    PaymentWebhookEvent,
    ReconciliationMismatch,
)
from tests.factories import UserFactory
from tests.integration.test_fund_hardening import _auth, _fund, _order

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


# ── Task 3: ledger uniqueness ────────────────────────────────────────────────
def _accounts():
    a = ledger.get_account("escrow", "asset")
    b = ledger.get_account("client_funds", "liability", user=UserFactory())
    return a, b


def test_post_same_kind_and_reference_twice_returns_one_transaction():
    a, b = _accounts()
    entries = [(a, Decimal("10.00"), Decimal("0")), (b, Decimal("0"), Decimal("10.00"))]
    t1 = ledger.post("REF-1", entries, kind="release")
    t2 = ledger.post("REF-1", entries, kind="release")
    assert t1.pk == t2.pk
    assert LedgerTransaction.objects.filter(reference="REF-1").count() == 1
    assert LedgerEntry.objects.filter(transaction=t1).count() == 2


def test_post_same_reference_with_different_entries_is_rejected():
    a, b = _accounts()
    ledger.post(
        "REF-2", [(a, Decimal("10"), Decimal("0")), (b, Decimal("0"), Decimal("10"))], kind="x"
    )
    with pytest.raises(ledger.LedgerConflict):
        ledger.post(
            "REF-2", [(a, Decimal("11"), Decimal("0")), (b, Decimal("0"), Decimal("11"))], kind="x"
        )


def test_same_reference_in_a_different_kind_is_allowed():
    a, b = _accounts()
    entries = [(a, Decimal("1"), Decimal("0")), (b, Decimal("0"), Decimal("1"))]
    ledger.post("REF-3", entries, kind="escrow")
    ledger.post("REF-3", entries, kind="release")
    assert LedgerTransaction.objects.filter(reference="REF-3").count() == 2


def test_database_refuses_a_duplicate_kind_and_reference():
    LedgerTransaction.objects.create(kind="k", reference="R")
    with pytest.raises(IntegrityError), transaction.atomic():
        LedgerTransaction.objects.create(kind="k", reference="R")


@pytest.mark.django_db(transaction=True)
def test_duplicate_rows_are_recorded_as_mismatches_by_the_data_migration():
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    executor = MigrationExecutor(connection)
    executor.migrate([("finance", "0004_payoutdestination_payoutdestinationchange")])
    old = (
        MigrationExecutor(connection)
        .loader.project_state([("finance", "0004_payoutdestination_payoutdestinationchange")])
        .apps
    )
    Txn = old.get_model("finance", "LedgerTransaction")
    Txn.objects.create(kind="release", reference="DUP")
    Txn.objects.create(kind="release", reference="DUP")
    Txn.objects.create(kind="release", reference="OK")
    try:
        MigrationExecutor(connection).migrate(
            [("finance", "0005_record_duplicate_ledger_references")]
        )
        rows = ReconciliationMismatch.objects.all()
        assert rows.count() == 1
        assert rows[0].mismatch_type == "duplicate_internal" and rows[0].payment_reference == "DUP"
        assert Txn.objects.count() == 3  # nothing deleted
    finally:
        Txn.objects.filter(reference="DUP").delete()
        ReconciliationMismatch.objects.all().delete()
        MigrationExecutor(connection).migrate(
            MigrationExecutor(connection).loader.graph.leaf_nodes()
        )


# ── Task 5: settle_intent and funding ────────────────────────────────────────
def _intent(order, status=PaymentStatus.PROCESSING, ref="PAY-X1", gateway_ref="pi_x1"):
    return PaymentIntent.objects.create(
        order=order,
        user=order.user,
        reference=ref,
        gateway="stripe",
        gateway_ref=gateway_ref,
        amount=order.total,
        currency=order.currency,
        status=status,
    )


def test_processing_intent_keeps_order_pending_and_second_fund_is_idempotent(monkeypatch):
    user = UserFactory()
    order = _order(user)

    class _Async:
        name = "async"

        def charge(self, intent):
            intent.gateway_ref = "pi_async"
            intent.save(update_fields=["gateway_ref", "updated_at"])
            return intent  # stays PROCESSING

    monkeypatch.setattr("apps.finance.gateways.get_gateway", lambda name=None: _Async())
    first = _fund(_auth(user), order.uuid)
    second = _fund(_auth(user), order.uuid)
    assert first.status_code == 200 and second.status_code == 200
    assert first.json()["data"]["status"] == "processing"
    order.refresh_from_db()
    assert order.status == OrderStatus.PENDING
    assert PaymentIntent.objects.filter(order=order).count() == 1
    assert not LedgerTransaction.objects.filter(kind="escrow").exists()


def test_failed_payment_leaves_order_pending_and_can_be_retried(monkeypatch):
    user = UserFactory()
    order = _order(user)
    monkeypatch.setattr(
        "apps.finance.commerce._ref", lambda p: ("fail:" if p == "PAY" else "") + p + "-1"
    )
    resp = _fund(_auth(user), order.uuid)
    assert resp.status_code == 402
    order.refresh_from_db()
    assert order.status == OrderStatus.PENDING
    assert PaymentIntent.objects.get(order=order).status == PaymentStatus.FAILED
    assert not LedgerTransaction.objects.exists()


def test_mock_flow_funds_once_and_posts_one_escrow():
    user = UserFactory()
    order = _order(user)
    resp = _fund(_auth(user), order.uuid)
    assert resp.status_code == 200 and resp.json()["data"]["status"] == "funded"
    order.refresh_from_db()
    assert order.status == OrderStatus.FUNDED
    assert LedgerTransaction.objects.filter(kind="escrow").count() == 1


def test_settle_intent_twice_is_a_no_op():
    user = UserFactory()
    order = _order(user)
    intent = _intent(order)
    commerce.settle_intent(intent, PaymentStatus.SUCCEEDED)
    commerce.settle_intent(intent, PaymentStatus.SUCCEEDED)
    assert LedgerTransaction.objects.filter(kind="escrow").count() == 1
    assert order.invoices.count() == 1 if hasattr(order, "invoices") else True


@pytest.mark.parametrize("bad", [PaymentStatus.FAILED, PaymentStatus.REFUNDED])
def test_failed_or_refunded_intent_never_becomes_succeeded(bad):
    order = _order(UserFactory())
    intent = _intent(order, status=bad)
    out = commerce.settle_intent(intent, PaymentStatus.SUCCEEDED)
    assert out.status == bad
    order.refresh_from_db()
    assert order.status == OrderStatus.PENDING


def test_failure_never_overwrites_a_success():
    order = _order(UserFactory())
    intent = _intent(order)
    commerce.settle_intent(intent, PaymentStatus.SUCCEEDED)
    out = commerce.settle_intent(intent, PaymentStatus.FAILED)
    assert out.status == PaymentStatus.SUCCEEDED


def test_database_allows_one_open_intent_per_order():
    order = _order(UserFactory())
    _intent(order)
    with pytest.raises(IntegrityError), transaction.atomic():
        _intent(order, ref="PAY-X2", gateway_ref="pi_x2")


# ── Task 6: webhooks ─────────────────────────────────────────────────────────
def _event(evt_id, ref, amount=100000, currency="usd", etype="payment_intent.succeeded"):
    return {
        "id": evt_id,
        "type": etype,
        "data": {"object": {"id": ref, "amount": amount, "currency": currency}},
    }


def _post(event):
    # The event is applied by the `payment.process_event` engine, queued on commit.
    with TestCase.captureOnCommitCallbacks(execute=True):
        return APIClient().post("/api/v1/webhooks/stripe", event, format="json")


@override_settings(STRIPE_WEBHOOK_ALLOW_UNSIGNED=True)
def test_webhook_success_settles_once_and_a_replay_is_ignored():
    order = _order(UserFactory())
    _intent(order)
    assert _post(_event("evt_1", "pi_x1")).status_code == 200
    replay = _post(_event("evt_1", "pi_x1"))
    assert replay.status_code == 200 and replay.json()["data"]["duplicate"] is True
    order.refresh_from_db()
    assert order.status == OrderStatus.FUNDED
    assert PaymentWebhookEvent.objects.filter(provider="stripe", event_id="evt_1").count() == 1
    assert LedgerTransaction.objects.filter(kind="escrow").count() == 1


@override_settings(STRIPE_WEBHOOK_ALLOW_UNSIGNED=True)
@pytest.mark.parametrize("amount,currency", [(99999, "usd"), (100000, "eur"), (None, "usd")])
def test_webhook_amount_or_currency_mismatch_needs_review(amount, currency):
    order = _order(UserFactory())
    intent = _intent(order)
    assert _post(_event("evt_2", "pi_x1", amount=amount, currency=currency)).status_code == 200
    intent.refresh_from_db()
    order.refresh_from_db()
    assert intent.status == PaymentStatus.NEEDS_REVIEW
    assert order.status == OrderStatus.PENDING
    assert ReconciliationMismatch.objects.filter(payment_reference=intent.reference).count() == 1
    assert not LedgerTransaction.objects.exists()


@override_settings(STRIPE_WEBHOOK_ALLOW_UNSIGNED=True)
@pytest.mark.parametrize("bad", [PaymentStatus.FAILED, PaymentStatus.REFUNDED])
def test_webhook_cannot_move_failed_or_refunded_to_succeeded(bad):
    order = _order(UserFactory())
    intent = _intent(order, status=bad)
    assert _post(_event("evt_3", "pi_x1")).status_code == 200
    intent.refresh_from_db()
    assert intent.status == bad
    order.refresh_from_db()
    assert order.status == OrderStatus.PENDING


def test_webhook_without_secret_stores_nothing():
    resp = _post(_event("evt_4", "pi_x1"))
    assert resp.status_code == 503
    assert not PaymentWebhookEvent.objects.exists()


@override_settings(STRIPE_WEBHOOK_SECRET="whsec_x")
def test_webhook_with_bad_signature_is_400_and_stores_nothing():
    resp = APIClient().post(
        "/api/v1/webhooks/stripe",
        _event("evt_5", "pi_x1"),
        format="json",
        HTTP_STRIPE_SIGNATURE="t=1,v1=bad",
    )
    assert resp.status_code == 400
    assert not PaymentWebhookEvent.objects.exists()


# ── Task 6.1: production settings guard ──────────────────────────────────────
def _load_production(monkeypatch, **env):
    import sys
    import types

    # The sentry SDK is a production-only dependency; a stub is enough to import the settings.
    monkeypatch.setitem(sys.modules, "sentry_sdk", types.SimpleNamespace(init=lambda **k: None))
    for k, v in {
        "SECRET_KEY": "x" * 50,
        "MFA_ENCRYPTION_KEY": "k",
        "PAYMENT_GATEWAY": "mock",
        "STRIPE_WEBHOOK_SECRET": "",
        **env,
    }.items():
        monkeypatch.setenv(k, v)
    # Re-read base too: it holds the env-driven values the production module checks.
    monkeypatch.delitem(sys.modules, "config.settings.base", raising=False)
    monkeypatch.delitem(sys.modules, "config.settings.production", raising=False)
    try:
        return importlib.import_module("config.settings.production")
    finally:
        sys.modules.pop("config.settings.production", None)


def test_production_refuses_real_gateway_without_webhook_secret(monkeypatch):
    with pytest.raises(RuntimeError, match="STRIPE_WEBHOOK_SECRET"):
        _load_production(monkeypatch, PAYMENT_GATEWAY="stripe")


def test_production_refuses_unsigned_webhooks(monkeypatch):
    with pytest.raises(RuntimeError, match="UNSIGNED"):
        _load_production(monkeypatch, STRIPE_WEBHOOK_ALLOW_UNSIGNED="true")


def test_production_starts_with_mock_gateway_and_no_secret(monkeypatch):
    assert _load_production(monkeypatch).PAYMENT_GATEWAY == "mock"
