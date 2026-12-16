"""Spec 06: Paymob adapter, callback handling, funding, polling, reconciliation.

Every Paymob HTTP call is faked. The fixtures follow the payload shapes in Paymob's public
integration guide (see apps/finance/paymob.py). Nothing here reaches the network.
"""

from __future__ import annotations

import hashlib
import hmac as hmaclib
import json
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.utils import timezone

from apps.finance import ledger, paymob, polling, reconciliation
from apps.finance.gateways import get_gateway
from apps.finance.models import Order, PaymentIntent, PaymentWebhookEvent, ReconciliationMismatch
from tests.factories import UserFactory
from tests.payments_helpers import auth, make_project, make_provider

pytestmark = pytest.mark.django_db

SECRET = "hmac_test_secret"
HOOK = "/api/v1/finance/webhooks/paymob"


@pytest.fixture(autouse=True)
def paymob_settings(settings):
    settings.PAYMENT_GATEWAY = "paymob"
    settings.PAYMOB_SECRET_KEY = "sk_test_fake"
    settings.PAYMOB_PUBLIC_KEY = "pk_test_fake"
    settings.PAYMOB_HMAC_SECRET = SECRET
    settings.PAYMOB_API_KEY = "api_test_fake"
    settings.PAYMOB_INTEGRATION_IDS = "card:9001,wallet:9002"
    cache.clear()


class FakeHttp:
    """Stands in for httpx.request. Routes by method and path."""

    def __init__(self):
        self.calls = []
        self.routes = {}

    def on(self, method, path, body=None, status=200):
        self.routes[(method, path)] = (status, body if body is not None else {})

    def __call__(self, method, url, **kwargs):
        path = url.split("accept.paymob.com", 1)[1]
        self.calls.append({"method": method, "path": path, **kwargs})
        status, body = self.routes.get((method, path), (404, {}))

        class Resp:
            status_code = status

            def json(self_inner):
                return body

        return Resp()


@pytest.fixture
def http(monkeypatch):
    fake = FakeHttp()
    monkeypatch.setattr(paymob.httpx, "request", fake)
    return fake


def txn(intent, *, cents=None, success=True, pending=False, **over):
    """A transaction object shaped like Paymob's callback."""
    obj = {
        "amount_cents": cents if cents is not None else int(intent.amount * 100),
        "created_at": "2026-12-15T10:00:00.000000",
        "currency": intent.currency,
        "error_occured": False,
        "has_parent_transaction": False,
        "id": 123456,
        "integration_id": 9001,
        "is_3d_secure": True,
        "is_auth": False,
        "is_capture": False,
        "is_refunded": False,
        "is_standalone_payment": True,
        "is_voided": False,
        "order": {"id": 7777, "merchant_order_id": str(intent.uuid)},
        "owner": 55,
        "pending": pending,
        "source_data": {"pan": "2346", "sub_type": "MasterCard", "type": "card"},
        "success": success,
    }
    obj.update(over)
    return obj


def sign(obj, secret=SECRET):
    """Independent of the module under test: the field list is written out here."""

    def t(v):
        return str(v).lower() if isinstance(v, bool) else str(v)

    parts = [
        obj["amount_cents"], obj["created_at"], obj["currency"], obj["error_occured"],
        obj["has_parent_transaction"], obj["id"], obj["integration_id"], obj["is_3d_secure"],
        obj["is_auth"], obj["is_capture"], obj["is_refunded"], obj["is_standalone_payment"],
        obj["is_voided"], obj["order"]["id"], obj["owner"], obj["pending"],
        obj["source_data"]["pan"], obj["source_data"]["sub_type"], obj["source_data"]["type"],
        obj["success"],
    ]  # fmt: skip
    return hmaclib.new(
        secret.encode(), "".join(t(p) for p in parts).encode(), hashlib.sha512
    ).hexdigest()


def post_hook(client, obj, signature=None):
    return client.post(
        f"{HOOK}?hmac={signature if signature is not None else sign(obj)}",
        data=json.dumps({"type": "TRANSACTION", "obj": obj}),
        content_type="application/json",
    )


def pending_order(client, total="110.00", mode="full"):
    return Order.objects.create(
        user=client,
        provider_name="Ada Dev",
        engagement="Build",
        currency="EGP",
        subtotal=Decimal("100.00"),
        platform_fee=Decimal("10.00"),
        total=Decimal(total),
        milestones=[{"name": "M0", "amount": "110.00", "due": "2027-01-01"}],
        funding_mode=mode,
    )


def start_checkout(client, order, http, phone="+201000000000"):
    http.on("POST", "/v1/intention/", {"id": "int_1", "client_secret": "cs_1"})
    return auth(client).post(
        "/api/v1/engagement/fund",
        {"checkoutId": str(order.uuid), "method": "card", "phone": phone},
        format="json",
    )


# ── HMAC ─────────────────────────────────────────────────────────────────────
def test_hmac_matches_a_hand_built_string():
    obj = {
        "amount_cents": 10000, "created_at": "2026-01-01T10:00:00.000000", "currency": "EGP",
        "error_occured": False, "has_parent_transaction": False, "id": 123456,
        "integration_id": 9001, "is_3d_secure": True, "is_auth": False, "is_capture": False,
        "is_refunded": False, "is_standalone_payment": True, "is_voided": False,
        "order": {"id": 7777}, "owner": 55, "pending": False,
        "source_data": {"pan": "2346", "sub_type": "MasterCard", "type": "card"}, "success": True,
    }  # fmt: skip
    literal = (
        "10000"
        "2026-01-01T10:00:00.000000"
        "EGP"
        "false"
        "false"
        "123456"
        "9001"
        "true"
        "false"
        "false"
        "false"
        "true"
        "false"
        "7777"
        "55"
        "false"
        "2346"
        "MasterCard"
        "card"
        "true"
    )
    assert paymob.hmac_string(obj) == literal
    expected = hmaclib.new(b"k", literal.encode(), hashlib.sha512).hexdigest()
    assert paymob.compute_hmac(obj, "k") == expected
    assert paymob.verify_hmac(obj, expected, "k")
    assert paymob.verify_hmac(obj, expected.upper(), "k")


def test_hmac_rejects_tampering_wrong_secret_and_empty_values():
    obj = txn(PaymentIntent(amount=Decimal("1"), currency="EGP"))
    good = sign(obj)
    assert paymob.verify_hmac(obj, good, SECRET)
    assert not paymob.verify_hmac({**obj, "amount_cents": 1}, good, SECRET)
    assert not paymob.verify_hmac(obj, good, "other")
    assert not paymob.verify_hmac(obj, "", SECRET)
    assert not paymob.verify_hmac(obj, good, "")
    assert not paymob.verify_hmac("not a dict", good, SECRET)


# ── Adapter ──────────────────────────────────────────────────────────────────
def test_intention_request_shape_and_secrets_stay_in_the_header(http):
    client = UserFactory(email="c@usam.test")
    order = pending_order(client)
    r = start_checkout(client, order, http)
    assert r.status_code == 200
    call = http.calls[0]
    assert call["path"] == "/v1/intention/"
    assert call["headers"] == {"Authorization": "Token sk_test_fake"}
    body = call["json"]
    intent = PaymentIntent.objects.get(order=order)
    assert body["amount"] == 11000 and body["currency"] == "EGP"
    assert body["payment_methods"] == [9001]
    assert body["special_reference"] == str(intent.uuid)
    assert "sk_test_fake" not in json.dumps(body)
    data = r.json()["data"]
    assert data["status"] == "processing"
    assert data["checkout"]["clientSecret"] == "cs_1"
    assert data["checkout"]["url"].startswith("https://accept.paymob.com/unifiedcheckout/?")
    assert "pk_test_fake" in data["checkout"]["url"] and "sk_test" not in json.dumps(data)
    intent.refresh_from_db()
    assert intent.status == "processing" and intent.gateway == "paymob"


def test_a_provider_never_marks_an_order_paid_by_itself(http):
    client = UserFactory()
    order = pending_order(client)
    start_checkout(client, order, http)
    order.refresh_from_db()
    assert order.status == "pending"
    assert ledger.account_balance("escrow") == Decimal("0.00")


def test_client_cannot_choose_the_amount(http):
    client = UserFactory()
    order = pending_order(client)
    http.on("POST", "/v1/intention/", {"id": "i", "client_secret": "c"})
    auth(client).post(
        "/api/v1/engagement/fund",
        {"checkoutId": str(order.uuid), "amount": 1, "currency": "USD", "phone": "+201000000000"},
        format="json",
    )
    assert http.calls[0]["json"]["amount"] == 11000


def test_missing_phone_is_a_clear_422_and_nothing_is_sent(http):
    client = UserFactory()
    order = pending_order(client)
    r = start_checkout(client, order, http, phone="")
    assert r.status_code == 422 and r.json()["code"] == "BILLING_PHONE_REQUIRED"
    assert http.calls == []


def test_missing_keys_and_provider_errors_charge_nothing(http, settings):
    client = UserFactory()
    order = pending_order(client)
    http.on("POST", "/v1/intention/", {}, status=500)
    r = auth(client).post(
        "/api/v1/engagement/fund",
        {"checkoutId": str(order.uuid), "phone": "+201000000000"},
        format="json",
    )
    assert r.status_code == 503
    assert not PaymentIntent.objects.filter(order=order).exists()  # rolled back, nothing open
    settings.PAYMOB_SECRET_KEY = ""
    r = auth(client).post(
        "/api/v1/engagement/fund",
        {"checkoutId": str(order.uuid), "phone": "+201000000000"},
        format="json",
    )
    assert r.status_code == 503


def test_refund_void_and_inquire_calls(http):
    intent = PaymentIntent.objects.create(
        amount=Decimal("110.00"), currency="EGP", status="succeeded", gateway="paymob",
        provider_data={"transaction_id": 123456},
    )  # fmt: skip
    gw = get_gateway("paymob")
    http.on("POST", "/api/acceptance/void_refund/refund", {"id": 1})
    http.on("POST", "/api/acceptance/void_refund/void", {"id": 2})
    http.on("POST", "/api/auth/tokens", {"token": "tok"})
    http.on("GET", "/api/acceptance/transactions/123456", {"success": True})
    gw.refund(intent, Decimal("25.50"))
    gw.void(intent)
    assert gw.inquire(intent) == {"success": True}
    by_path = {c["path"]: c for c in http.calls}
    assert by_path["/api/acceptance/void_refund/refund"]["json"] == {
        "transaction_id": 123456,
        "amount_cents": 2550,
    }
    assert by_path["/api/acceptance/void_refund/void"]["json"] == {"transaction_id": 123456}
    assert by_path["/api/auth/tokens"]["json"] == {"api_key": "api_test_fake"}
    assert by_path["/api/acceptance/transactions/123456"]["params"] == {"token": "tok"}


def test_refund_without_a_transaction_id_fails_loudly(http):
    intent = PaymentIntent.objects.create(amount=Decimal("5"), status="succeeded", gateway="paymob")
    with pytest.raises(paymob.PaymobError):
        get_gateway("paymob").refund(intent, Decimal("5"))
    assert http.calls == []


def test_circuit_opens_after_repeated_failures(http):
    intent = PaymentIntent.objects.create(
        amount=Decimal("5"),
        status="succeeded",
        gateway="paymob",
        provider_data={"transaction_id": 1},
    )
    http.on("POST", "/api/acceptance/void_refund/void", {}, status=500)
    gw = get_gateway("paymob")
    for _ in range(5):
        with pytest.raises(paymob.PaymobError):
            gw.void(intent)
    calls_before = len(http.calls)
    with pytest.raises(Exception) as exc:
        gw.void(intent)
    assert "circuit open" in str(exc.value) and len(http.calls) == calls_before


def test_default_gateway_is_still_mock(settings):
    settings.PAYMENT_GATEWAY = "mock"
    assert get_gateway().name == "mock"


# ── Callback ─────────────────────────────────────────────────────────────────
def _open_intent(client, http, order=None):
    order = order or pending_order(client)
    start_checkout(client, order, http)
    return order, PaymentIntent.objects.get(order=order)


def test_good_callback_funds_the_order_once(client, http, django_capture_on_commit_callbacks):
    buyer = UserFactory()
    order, intent = _open_intent(buyer, http)
    obj = txn(intent)
    with django_capture_on_commit_callbacks(execute=True):
        r = post_hook(client, obj)
    assert r.status_code == 200 and r.json()["data"]["duplicate"] is False
    order.refresh_from_db()
    intent.refresh_from_db()
    assert order.status == "funded" and intent.status == "succeeded"
    assert intent.provider_data["transaction_id"] == 123456
    assert ledger.account_balance("escrow") == Decimal("110.00")
    assert ledger.account_balance("client_funds", user=buyer) == Decimal("110.00")
    # Paymob retries: same callback again moves nothing.
    with django_capture_on_commit_callbacks(execute=True):
        again = post_hook(client, obj)
    assert again.json()["data"]["duplicate"] is True
    assert ledger.account_balance("escrow") == Decimal("110.00")
    assert PaymentWebhookEvent.objects.filter(provider="paymob").count() == 1


def test_bad_signature_is_refused_and_nothing_is_stored(client, http):
    _, intent = _open_intent(UserFactory(), http)
    obj = txn(intent)
    assert post_hook(client, obj, signature="deadbeef").status_code == 401
    assert post_hook(client, obj, signature="").status_code == 401
    assert post_hook(client, {**obj, "amount_cents": 1}, signature=sign(obj)).status_code == 401
    assert PaymentWebhookEvent.objects.count() == 0


def test_no_hmac_secret_means_no_callbacks_are_trusted(client, http, settings):
    _, intent = _open_intent(UserFactory(), http)
    settings.PAYMOB_HMAC_SECRET = ""
    assert post_hook(client, txn(intent), signature="x").status_code == 503


def test_wrong_amount_or_currency_parks_for_review(
    client, http, django_capture_on_commit_callbacks
):
    order, intent = _open_intent(UserFactory(), http)
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, txn(intent, cents=100))
    intent.refresh_from_db()
    order.refresh_from_db()
    assert intent.status == "needs_review" and order.status == "pending"
    assert ledger.account_balance("escrow") == Decimal("0.00")
    assert ReconciliationMismatch.objects.filter(payment_reference=intent.reference).exists()


def test_failed_callback_fails_the_intent_and_a_later_success_does_not_revive_it(
    client, http, django_capture_on_commit_callbacks
):
    order, intent = _open_intent(UserFactory(), http)
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, txn(intent, success=False))
    intent.refresh_from_db()
    assert intent.status == "failed"
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, txn(intent, id=999))  # a different, "successful" transaction
    order.refresh_from_db()
    assert order.status == "pending" and ledger.account_balance("escrow") == Decimal("0.00")


def test_pending_callback_changes_nothing(client, http, django_capture_on_commit_callbacks):
    order, intent = _open_intent(UserFactory(), http)
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, txn(intent, success=False, pending=True))
    intent.refresh_from_db()
    assert intent.status == "processing"


def test_provider_side_refund_or_void_callback_goes_to_a_human(
    client, http, django_capture_on_commit_callbacks
):
    order, intent = _open_intent(UserFactory(), http)
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, txn(intent))
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, txn(intent, is_refunded=True))
    intent.refresh_from_db()
    assert intent.status == "needs_review"
    assert ledger.account_balance("escrow") == Decimal("110.00")  # the ledger was not touched


def test_callback_for_an_unknown_reference_is_stored_and_ignored(
    client, django_capture_on_commit_callbacks
):
    ghost = PaymentIntent(amount=Decimal("1"), currency="EGP")
    obj = txn(ghost, order={"id": 1, "merchant_order_id": "not-a-uuid"})
    with django_capture_on_commit_callbacks(execute=True):
        assert post_hook(client, obj).status_code == 200
    assert PaymentWebhookEvent.objects.get().processed is True


# ── Poller ───────────────────────────────────────────────────────────────────
def _age(intent, minutes=20):
    PaymentIntent.objects.filter(pk=intent.pk).update(
        updated_at=timezone.now() - timedelta(minutes=minutes)
    )


def test_poller_settles_a_stuck_intent_from_the_inquiry(http):
    buyer = UserFactory()
    order, intent = _open_intent(buyer, http)
    PaymentIntent.objects.filter(pk=intent.pk).update(provider_data={"transaction_id": 123456})
    _age(intent)
    http.on("POST", "/api/auth/tokens", {"token": "t"})
    http.on("GET", "/api/acceptance/transactions/123456", txn(intent))
    assert polling.poll_stuck_intents()["settled"] == 1
    order.refresh_from_db()
    assert order.status == "funded"
    assert polling.poll_stuck_intents()["settled"] == 0


def test_poller_leaves_a_fresh_intent_alone(http):
    _, intent = _open_intent(UserFactory(), http)
    PaymentIntent.objects.filter(pk=intent.pk).update(provider_data={"transaction_id": 1})
    before = len(http.calls)
    polling.poll_stuck_intents()
    assert len(http.calls) == before


def test_intent_without_a_transaction_id_is_flagged_once_never_failed(http):
    _, intent = _open_intent(UserFactory(), http)
    _age(intent)
    assert polling.poll_stuck_intents()["flagged"] == 1
    assert polling.poll_stuck_intents()["flagged"] == 0
    intent.refresh_from_db()
    assert intent.status == "processing"


def test_poller_survives_a_provider_error(http):
    _, intent = _open_intent(UserFactory(), http)
    PaymentIntent.objects.filter(pk=intent.pk).update(provider_data={"transaction_id": 1})
    _age(intent)
    http.on("POST", "/api/auth/tokens", {}, status=500)
    assert polling.poll_stuck_intents()["errors"] == 1


# ── Reconciliation ───────────────────────────────────────────────────────────
def _paid_milestone_intent(http, provider, client, amount="100.00"):
    _, ms = make_project(client, provider, (amount,), fee="0.00")
    intent = PaymentIntent.objects.create(
        amount=Decimal(amount), currency="EGP", status="succeeded", gateway="paymob",
        reference="PAY-REC", milestone_uuid=ms[0].uuid, provider_data={"transaction_id": 5},
    )  # fmt: skip
    return ms[0], intent


def test_reconciliation_flags_a_provider_amount_mismatch_and_blocks_that_payout(http):
    client = UserFactory()
    provider_user, provider = make_provider()
    ms, intent = _paid_milestone_intent(http, provider, client)
    http.on("POST", "/api/auth/tokens", {"token": "t"})
    http.on("GET", "/api/acceptance/transactions/5", txn(intent, cents=9000, id=5))
    run = reconciliation.reconcile_paymob()
    kinds = set(ReconciliationMismatch.objects.values_list("mismatch_type", flat=True))
    assert "amount_mismatch" in kinds and run.mismatches_found >= 1
    assert provider_user.id in reconciliation.blocked_provider_ids()
    assert reconciliation.payouts_blocked(provider_user)
    assert not reconciliation.payouts_blocked(client)


def test_reconciliation_flags_a_payment_with_no_ledger_posting(http):
    client = UserFactory()
    _, provider = make_provider()
    ms, intent = _paid_milestone_intent(http, provider, client)
    http.on("POST", "/api/auth/tokens", {"token": "t"})
    http.on("GET", "/api/acceptance/transactions/5", txn(intent, id=5))
    reconciliation.reconcile_paymob()
    assert ReconciliationMismatch.objects.filter(mismatch_type="missing_internal").exists()


def test_clean_reconciliation_blocks_nobody(http):
    client = UserFactory()
    provider_user, provider = make_provider()
    ms, intent = _paid_milestone_intent(http, provider, client)
    ledger.fund_escrow(intent.reference, payer_user=client, amount=intent.amount)
    http.on("POST", "/api/auth/tokens", {"token": "t"})
    http.on("GET", "/api/acceptance/transactions/5", txn(intent, id=5))
    run = reconciliation.reconcile_paymob()
    assert run.mismatches_found == 0
    assert reconciliation.blocked_provider_ids() == set()


def test_reconciliation_does_not_repeat_an_open_mismatch(http):
    client = UserFactory()
    _, provider = make_provider()
    ms, intent = _paid_milestone_intent(http, provider, client)
    http.on("POST", "/api/auth/tokens", {"token": "t"})
    http.on("GET", "/api/acceptance/transactions/5", txn(intent, id=5))
    reconciliation.reconcile_paymob()
    n = ReconciliationMismatch.objects.count()
    reconciliation.reconcile_paymob()
    assert ReconciliationMismatch.objects.count() == n


# ── Status endpoint ──────────────────────────────────────────────────────────
def test_status_endpoint_is_owner_only(http):
    buyer = UserFactory()
    _, intent = _open_intent(buyer, http)
    url = f"/api/v1/finance/payment-intents/{intent.uuid}"
    assert auth(buyer).get(url).json()["data"]["status"] == "processing"
    assert auth(UserFactory()).get(url).status_code == 404
