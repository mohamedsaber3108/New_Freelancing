"""Spec 06 tasks 2 and 3: MPGS (Mastercard Gateway, Bank of Alexandria) adapter, confirm endpoint,
notification webhook, stuck-intent poller.

Every MPGS HTTP call is faked. The JSON fixtures follow the shapes in the Mastercard Gateway REST
API documentation (version 100); nothing here reaches the network and no real credential appears.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from django.conf import settings as django_settings
from django.core.cache import cache
from django.utils import timezone

from apps.finance import ledger, mpgs, polling, webhooks
from apps.finance.gateways import configured_provider, get_gateway
from apps.finance.models import (
    Invoice,
    Order,
    PaymentIntent,
    PaymentProviderConfig,
    PaymentWebhookEvent,
    ReconciliationMismatch,
)
from tests.factories import UserFactory
from tests.payments_helpers import auth, make_project, make_provider

pytestmark = pytest.mark.django_db

SECRET = "notify_test_secret"
HOOK = "/api/v1/finance/webhooks/mpgs"
HOST = "test-gateway.example.invalid"
BASE = f"https://{HOST}/api/rest/version/100/merchant/TESTMERCH"


@pytest.fixture(autouse=True)
def mpgs_settings(settings):
    settings.PAYMENT_GATEWAY = "mpgs"
    settings.MPGS_MERCHANT_ID = "TESTMERCH"
    settings.MPGS_API_PASSWORD = "pw_test_fake"
    settings.MPGS_NOTIFICATION_SECRET = SECRET
    settings.MPGS_GATEWAY_HOST = HOST
    settings.MPGS_API_VERSION = "100"
    settings.MPGS_INTERACTION_OPERATION = "PURCHASE"
    settings.PAYMENT_RETURN_URL = "https://app.test/checkout/return"
    settings.PAYMENT_NOTIFICATION_URL = ""
    cache.clear()


class FakeHttp:
    """Stands in for httpx.request. Routes by method and path under the merchant base URL."""

    def __init__(self):
        self.calls = []
        self.routes = {}

    def on(self, method, path, body=None, status=200):
        self.routes[(method, path)] = (status, body if body is not None else {})

    def __call__(self, method, url, **kwargs):
        assert url.startswith(BASE), url
        path = url[len(BASE) :]
        self.calls.append({"method": method, "path": path, **kwargs})
        status, body = self.routes.get((method, path), (404, {}))

        class Resp:
            status_code = status

            def json(self_inner):
                return body

        return Resp()

    def paths(self):
        return [(c["method"], c["path"]) for c in self.calls]


@pytest.fixture
def http(monkeypatch):
    fake = FakeHttp()
    monkeypatch.setattr(mpgs.httpx, "request", fake)
    return fake


# ── Recorded-shape fixtures ──────────────────────────────────────────────────
SESSION_OK = {
    "merchant": "TESTMERCH",
    "result": "SUCCESS",
    "session": {"id": "SESSION0001", "updateStatus": "SUCCESS", "version": "abc123"},
    "successIndicator": "ind_ok_1",
}


def order_json(intent, *, result="SUCCESS", status="CAPTURED", captured=None, **over):
    body = {
        "amount": float(intent.amount),
        "currency": intent.currency,
        "id": str(intent.uuid),
        "result": result,
        "status": status,
        "totalAuthorizedAmount": float(intent.amount) if status == "CAPTURED" else 0,
        "totalCapturedAmount": (
            float(captured)
            if captured is not None
            else (float(intent.amount) if status == "CAPTURED" else 0)
        ),
        "totalRefundedAmount": 0,
        "transaction": [
            {
                "result": result,
                "transaction": {"id": "1", "type": "PAYMENT", "amount": float(intent.amount)},
            }
        ],
    }
    body.update(over)
    return body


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


def start_checkout(client, order, http):
    http.on("POST", "/session", SESSION_OK)
    return auth(client).post(
        "/api/v1/engagement/fund", {"checkoutId": str(order.uuid), "method": "card"}, format="json"
    )


def open_intent(client, http, order=None):
    order = order or pending_order(client)
    start_checkout(client, order, http)
    return order, PaymentIntent.objects.get(order=order)


def confirm(client, intent, indicator="ind_ok_1"):
    return auth(client).post(
        f"/api/v1/finance/intents/{intent.uuid}/confirm",
        {"resultIndicator": indicator},
        format="json",
    )


def post_hook(client, body, *, secret=SECRET, notification_id="n-1"):
    headers = {}
    if secret is not None:
        headers["HTTP_X_NOTIFICATION_SECRET"] = secret
    if notification_id is not None:
        headers["HTTP_X_NOTIFICATION_ID"] = notification_id
    return client.post(HOOK, data=json.dumps(body), content_type="application/json", **headers)


def hook_body(intent, result="SUCCESS"):
    return {"order": {"id": str(intent.uuid), "status": "CAPTURED"}, "result": result}


def escrow():
    return ledger.account_balance("escrow")


def age(intent, minutes):
    PaymentIntent.objects.filter(pk=intent.pk).update(
        updated_at=timezone.now() - timedelta(minutes=minutes),
        created_at=timezone.now() - timedelta(minutes=minutes),
    )


# ── Adapter ──────────────────────────────────────────────────────────────────
def test_gateway_is_selectable_and_mock_stays_the_default(settings):
    assert get_gateway("mpgs").name == "mpgs"
    settings.PAYMENT_GATEWAY = "mock"
    assert get_gateway().name == "mock"
    settings.PAYMENT_GATEWAY = "mpgs"
    assert get_gateway().name == "mpgs"


def test_a_provider_config_row_can_turn_mpgs_on_for_egp_only(settings):
    settings.PAYMENT_GATEWAY = "mock"
    assert configured_provider("EGP") is None
    PaymentProviderConfig.objects.create(
        provider="mpgs",
        is_active=True,
        status="configured",
        credentials_present=True,
        supported_currencies=["EGP"],
    )
    assert configured_provider("EGP") == "mpgs"
    assert configured_provider("USD") is None


def test_session_request_shape_and_credentials_only_in_basic_auth(http):
    client = UserFactory()
    order = pending_order(client)
    r = start_checkout(client, order, http)
    assert r.status_code == 200
    call = http.calls[0]
    assert (call["method"], call["path"]) == ("POST", "/session")
    assert call["auth"] == ("merchant.TESTMERCH", "pw_test_fake")
    assert call["timeout"] == 10
    intent = PaymentIntent.objects.get(order=order)
    body = call["json"]
    assert body["apiOperation"] == "INITIATE_CHECKOUT"
    assert body["interaction"]["operation"] == "PURCHASE"
    assert body["interaction"]["merchant"]["name"] == "USAM"
    assert (
        body["interaction"]["returnUrl"] == f"https://app.test/checkout/return?intent={intent.uuid}"
    )
    assert body["order"]["id"] == str(intent.uuid)
    assert body["order"]["amount"] == "110.00" and body["order"]["currency"] == "EGP"
    assert body["order"]["description"]
    assert "pw_test_fake" not in json.dumps(body)


def test_checkout_info_gives_the_session_never_the_indicator_or_a_secret(http):
    client = UserFactory()
    order = pending_order(client)
    data = start_checkout(client, order, http).json()["data"]
    assert data["status"] == "processing"
    assert data["checkout"]["provider"] == "mpgs"
    assert data["checkout"]["sessionId"] == "SESSION0001"
    assert data["checkout"]["scriptUrl"] == f"https://{HOST}/static/checkout/checkout.min.js"
    blob = json.dumps(data)
    assert "ind_ok_1" not in blob and "pw_test_fake" not in blob
    intent = PaymentIntent.objects.get(order=order)
    assert intent.status == "processing" and intent.gateway == "mpgs"
    assert intent.gateway_ref == str(intent.uuid)
    status = auth(client).get(f"/api/v1/finance/payment-intents/{intent.uuid}")
    assert "ind_ok_1" not in json.dumps(status.json())


def test_opening_checkout_funds_nothing(http):
    client = UserFactory()
    order, intent = open_intent(client, http)
    order.refresh_from_db()
    assert order.status == "pending" and escrow() == Decimal("0.00")


def test_a_repeated_fund_call_reuses_the_open_session(http):
    client = UserFactory()
    order, _ = open_intent(client, http)
    again = start_checkout(client, order, http).json()["data"]
    assert again["checkout"]["sessionId"] == "SESSION0001"
    assert http.paths().count(("POST", "/session")) == 1
    assert PaymentIntent.objects.filter(order=order).count() == 1


def test_client_cannot_choose_the_amount(http):
    client = UserFactory()
    order = pending_order(client)
    http.on("POST", "/session", SESSION_OK)
    auth(client).post(
        "/api/v1/engagement/fund",
        {"checkoutId": str(order.uuid), "amount": 1, "currency": "USD"},
        format="json",
    )
    assert http.calls[0]["json"]["order"]["amount"] == "110.00"
    assert http.calls[0]["json"]["order"]["currency"] == "EGP"


def test_provider_errors_and_missing_settings_charge_nothing(http, settings):
    client = UserFactory()
    order = pending_order(client)
    http.on("POST", "/session", {"error": {"cause": "INVALID_REQUEST"}}, status=400)
    body = {"checkoutId": str(order.uuid)}
    assert auth(client).post("/api/v1/engagement/fund", body, format="json").status_code == 503
    assert not PaymentIntent.objects.filter(order=order).exists()  # rolled back, nothing open
    http.on("POST", "/session", {"result": "SUCCESS", "session": {"id": "S"}})  # no indicator
    assert auth(client).post("/api/v1/engagement/fund", body, format="json").status_code == 503
    http.on("POST", "/session", SESSION_OK)
    settings.MPGS_API_PASSWORD = ""
    assert auth(client).post("/api/v1/engagement/fund", body, format="json").status_code == 503
    settings.MPGS_API_PASSWORD = "pw_test_fake"
    settings.PAYMENT_RETURN_URL = ""
    assert auth(client).post("/api/v1/engagement/fund", body, format="json").status_code == 503


def test_a_currency_the_merchant_does_not_take_is_refused_before_any_call(http):
    client = UserFactory()
    order = pending_order(client)
    Order.objects.filter(pk=order.pk).update(currency="USD")
    r = auth(client).post("/api/v1/engagement/fund", {"checkoutId": str(order.uuid)}, format="json")
    assert r.status_code == 422 and r.json()["code"] == "PAYMENT_CURRENCY_NOT_SUPPORTED"
    assert http.calls == []


def test_refund_void_and_capture_calls(http):
    intent = PaymentIntent.objects.create(
        amount=Decimal("110.00"), currency="EGP", status="succeeded", gateway="mpgs"
    )
    gw = get_gateway("mpgs")
    base = f"/order/{intent.uuid}/transaction"
    ok = {"result": "SUCCESS"}
    http.on("PUT", f"{base}/refund-1", ok)
    http.on("PUT", f"{base}/cap-1", ok)
    http.on("PUT", f"{base}/void-1", ok)
    http.on(
        "GET",
        f"/order/{intent.uuid}",
        {
            "transaction": [
                {"result": "SUCCESS", "transaction": {"id": "7", "type": "AUTHORIZATION"}},
            ]
        },
    )
    gw.refund(intent, Decimal("25.50"), attempt_id="refund-1")
    gw.capture(intent, attempt_id="cap-1")
    gw.void(intent, attempt_id="void-1")
    by_path = {c["path"]: c for c in http.calls if c["method"] == "PUT"}
    assert by_path[f"{base}/refund-1"]["json"] == {
        "apiOperation": "REFUND",
        "transaction": {"amount": "25.50", "currency": "EGP"},
    }
    assert by_path[f"{base}/cap-1"]["json"] == {
        "apiOperation": "CAPTURE",
        "transaction": {"amount": "110.00", "currency": "EGP"},
    }
    assert by_path[f"{base}/void-1"]["json"] == {
        "apiOperation": "VOID",
        "transaction": {"targetTransactionId": "7"},
    }


def test_a_refund_the_gateway_does_not_accept_is_an_error(http):
    intent = PaymentIntent.objects.create(
        amount=Decimal("10"), currency="EGP", status="succeeded", gateway="mpgs"
    )
    http.on("PUT", f"/order/{intent.uuid}/transaction/r1", {"result": "FAILURE"})
    with pytest.raises(mpgs.MpgsError):
        get_gateway("mpgs").refund(intent, Decimal("10"), attempt_id="r1")


def test_circuit_opens_after_repeated_gateway_failures(http):
    intent = PaymentIntent.objects.create(
        amount=Decimal("5"), currency="EGP", status="processing", gateway="mpgs"
    )
    http.on("GET", f"/order/{intent.uuid}", {}, status=500)
    gw = get_gateway("mpgs")
    for _ in range(5):
        with pytest.raises(mpgs.MpgsError):
            gw.retrieve_order(intent)
    before = len(http.calls)
    with pytest.raises(Exception) as exc:
        gw.retrieve_order(intent)
    assert "circuit open" in str(exc.value) and len(http.calls) == before


def test_verify_webhook_is_constant_time_and_never_passes_empty():
    gw = get_gateway("mpgs")
    assert gw.verify_webhook({"X-Notification-Secret": SECRET})
    assert gw.verify_webhook({"x-notification-secret": SECRET})
    assert not gw.verify_webhook({"X-Notification-Secret": "nope"})
    assert not gw.verify_webhook({})
    assert not gw.verify_webhook({"X-Notification-Secret": ""})


def test_verify_webhook_with_no_secret_configured_refuses_everything(settings):
    settings.MPGS_NOTIFICATION_SECRET = ""
    assert not get_gateway("mpgs").verify_webhook({"X-Notification-Secret": ""})


# ── Confirm endpoint ─────────────────────────────────────────────────────────
def test_confirm_funds_the_order_once(http):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    http.on("GET", f"/order/{intent.uuid}", order_json(intent))
    r = confirm(buyer, intent)
    assert r.status_code == 200
    assert r.json()["data"] == {
        "intentId": str(intent.uuid),
        "status": "succeeded",
        "outcome": "succeeded",
    }
    order.refresh_from_db()
    assert order.status == "funded"
    assert escrow() == Decimal("110.00")
    assert ledger.account_balance("client_funds", user=buyer) == Decimal("110.00")
    again = confirm(buyer, intent)
    assert again.json()["data"]["outcome"] == "already_settled"
    assert escrow() == Decimal("110.00") and Invoice.objects.filter(order=order).count() == 1


def test_confirm_with_a_wrong_indicator_is_refused_without_asking_the_gateway(http):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    calls = len(http.calls)
    for bad in ("forged", "", None, 5):
        assert confirm(buyer, intent, bad).status_code == 400
    assert len(http.calls) == calls
    order.refresh_from_db()
    assert order.status == "pending" and escrow() == Decimal("0.00")


def test_only_the_owner_can_confirm(http):
    buyer = UserFactory()
    _, intent = open_intent(buyer, http)
    assert confirm(UserFactory(), intent).status_code == 404
    anon = confirm_anonymous(intent)
    assert anon in (401, 403)


def confirm_anonymous(intent):
    from rest_framework.test import APIClient

    return (
        APIClient()
        .post(
            f"/api/v1/finance/intents/{intent.uuid}/confirm",
            {"resultIndicator": "ind_ok_1"},
            format="json",
        )
        .status_code
    )


def test_confirm_for_an_intent_of_another_gateway_is_404():
    buyer = UserFactory()
    intent = PaymentIntent.objects.create(
        user=buyer, amount=Decimal("1"), currency="EGP", status="processing", gateway="mock"
    )
    assert confirm(buyer, intent).status_code == 404


def test_a_right_indicator_alone_never_funds_when_the_gateway_shows_no_capture(http):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    for body in (
        order_json(intent, result="PENDING", status="INITIATED"),
        order_json(intent, result="SUCCESS", status="AUTHORIZED"),  # authorised, not captured
        order_json(intent, result="FAILURE", status="FAILED"),
        {},
    ):
        http.on("GET", f"/order/{intent.uuid}", body)
        r = confirm(buyer, intent)
        assert r.status_code == 200 and r.json()["data"]["status"] == "processing"
    order.refresh_from_db()
    assert order.status == "pending" and escrow() == Decimal("0.00")
    assert not Invoice.objects.filter(order=order).exists()


def test_confirm_with_no_order_at_the_gateway_is_still_processing(http):
    buyer = UserFactory()
    _, intent = open_intent(buyer, http)  # GET /order/.. is a 404 in the fake
    r = confirm(buyer, intent)
    assert r.status_code == 200 and r.json()["data"]["outcome"] == "pending"


def test_a_gateway_error_on_confirm_is_a_503_and_changes_nothing(http):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    http.on("GET", f"/order/{intent.uuid}", {}, status=500)
    assert confirm(buyer, intent).status_code == 503
    order.refresh_from_db()
    assert order.status == "pending" and escrow() == Decimal("0.00")


def test_wrong_amount_or_currency_parks_for_review_and_funds_nothing(http):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    http.on("GET", f"/order/{intent.uuid}", order_json(intent, amount=1.0, totalCapturedAmount=1.0))
    assert confirm(buyer, intent).json()["data"]["outcome"] == "needs_review"
    intent.refresh_from_db()
    order.refresh_from_db()
    assert intent.status == "needs_review" and order.status == "pending"
    assert escrow() == Decimal("0.00")
    assert ReconciliationMismatch.objects.filter(payment_reference=intent.reference).exists()


def test_a_part_capture_is_not_a_payment(http):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    http.on("GET", f"/order/{intent.uuid}", order_json(intent, captured=Decimal("50.00")))
    assert confirm(buyer, intent).json()["data"]["outcome"] == "needs_review"
    assert escrow() == Decimal("0.00")


def test_authorize_mode_settles_on_the_authorised_amount(http, settings):
    settings.MPGS_INTERACTION_OPERATION = "AUTHORIZE"
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    assert http.calls[0]["json"]["interaction"]["operation"] == "AUTHORIZE"
    http.on(
        "GET",
        f"/order/{intent.uuid}",
        order_json(intent, status="AUTHORIZED", totalAuthorizedAmount=110.0, totalCapturedAmount=0),
    )
    assert confirm(buyer, intent).json()["data"]["status"] == "succeeded"


def test_milestone_funding_settles_through_confirm(http):
    client = UserFactory()
    _, provider = make_provider()
    _, ms = make_project(client, provider, ("50.00",), funded=False, order=False)
    http.on("POST", "/session", SESSION_OK)
    r = auth(client).post(
        "/api/v1/finance/milestones/fund", {"milestoneId": str(ms[0].uuid)}, format="json"
    )
    assert r.status_code == 200 and r.json()["data"]["status"] == "processing"
    intent = PaymentIntent.objects.get(milestone_uuid=ms[0].uuid)
    ms[0].refresh_from_db()
    assert ms[0].payment == "unfunded" and escrow() == Decimal("0.00")
    http.on("GET", f"/order/{intent.uuid}", order_json(intent))
    assert confirm(client, intent).json()["data"]["status"] == "succeeded"
    ms[0].refresh_from_db()
    assert ms[0].payment == "funded" and escrow() == Decimal("50.00")
    confirm(client, intent)
    assert escrow() == Decimal("50.00")


# ── Notification webhook ─────────────────────────────────────────────────────
def test_good_notification_runs_retrieve_order_and_funds_once(
    client, http, django_capture_on_commit_callbacks
):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    http.on("GET", f"/order/{intent.uuid}", order_json(intent))
    with django_capture_on_commit_callbacks(execute=True):
        r = post_hook(client, hook_body(intent))
    assert r.status_code == 200 and r.json()["data"]["duplicate"] is False
    order.refresh_from_db()
    assert order.status == "funded" and escrow() == Decimal("110.00")
    assert ("GET", f"/order/{intent.uuid}") in http.paths()
    # The gateway sends it again with the same id: nothing moves, nothing is looked up.
    looked_up = http.paths().count(("GET", f"/order/{intent.uuid}"))
    with django_capture_on_commit_callbacks(execute=True):
        again = post_hook(client, hook_body(intent))
    assert again.json()["data"]["duplicate"] is True
    assert escrow() == Decimal("110.00")
    assert http.paths().count(("GET", f"/order/{intent.uuid}")) == looked_up
    assert PaymentWebhookEvent.objects.filter(provider="mpgs").count() == 1


def test_a_second_notification_id_for_the_same_order_settles_nothing_more(
    client, http, django_capture_on_commit_callbacks
):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    http.on("GET", f"/order/{intent.uuid}", order_json(intent))
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, hook_body(intent), notification_id="a")
        post_hook(client, hook_body(intent), notification_id="b")
    assert PaymentWebhookEvent.objects.filter(provider="mpgs").count() == 2
    assert escrow() == Decimal("110.00") and Invoice.objects.filter(order=order).count() == 1


@pytest.mark.parametrize("secret", ["wrong", "", None])
def test_bad_or_missing_secret_is_refused_and_nothing_is_stored(client, http, secret):
    _, intent = open_intent(UserFactory(), http)
    r = post_hook(client, hook_body(intent), secret=secret)
    assert r.status_code == 401
    assert PaymentWebhookEvent.objects.count() == 0


def test_no_configured_secret_means_no_notification_is_trusted(client, http, settings):
    _, intent = open_intent(UserFactory(), http)
    settings.MPGS_NOTIFICATION_SECRET = ""
    assert post_hook(client, hook_body(intent), secret="").status_code == 503


def test_notification_without_an_id_or_with_a_bad_body_is_a_400(client, http):
    _, intent = open_intent(UserFactory(), http)
    assert post_hook(client, hook_body(intent), notification_id=None).status_code == 400
    r = client.post(
        HOOK,
        data="not json",
        content_type="application/json",
        HTTP_X_NOTIFICATION_SECRET=SECRET,
        HTTP_X_NOTIFICATION_ID="x",
    )
    assert r.status_code == 400
    assert PaymentWebhookEvent.objects.count() == 0


def test_a_notification_alone_never_settles_without_a_capture(
    client, http, django_capture_on_commit_callbacks
):
    order, intent = open_intent(UserFactory(), http)
    # The body claims success; the gateway's own answer says nothing was captured.
    http.on(
        "GET", f"/order/{intent.uuid}", order_json(intent, result="PENDING", status="INITIATED")
    )
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, hook_body(intent))
    intent.refresh_from_db()
    order.refresh_from_db()
    assert intent.status == "processing" and order.status == "pending"
    assert escrow() == Decimal("0.00")


def test_a_failure_notification_does_not_fail_the_intent_the_buyer_may_retry(
    client, http, django_capture_on_commit_callbacks
):
    order, intent = open_intent(UserFactory(), http)
    http.on("GET", f"/order/{intent.uuid}", order_json(intent, result="FAILURE", status="FAILED"))
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, hook_body(intent, "FAILURE"), notification_id="f1")
    intent.refresh_from_db()
    assert intent.status == "processing"
    # The buyer then pays with another card on the same order.
    http.on("GET", f"/order/{intent.uuid}", order_json(intent))
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, hook_body(intent), notification_id="f2")
    order.refresh_from_db()
    assert order.status == "funded" and escrow() == Decimal("110.00")


def test_notification_for_an_unknown_order_is_stored_and_ignored(
    client, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        r = post_hook(client, {"order": {"id": "not-a-uuid"}, "result": "SUCCESS"})
    assert r.status_code == 200
    assert PaymentWebhookEvent.objects.get().processed is True
    assert escrow() == Decimal("0.00")


def test_a_gateway_error_leaves_the_notification_unprocessed_for_a_retry(http):
    _, intent = open_intent(UserFactory(), http)
    row, _ = webhooks.store_mpgs_notification("e1", hook_body(intent))
    http.on("GET", f"/order/{intent.uuid}", {}, status=500)
    with pytest.raises(mpgs.MpgsError):
        webhooks.process_mpgs_event(row.uuid)
    row.refresh_from_db()
    assert row.processed is False
    http.on("GET", f"/order/{intent.uuid}", order_json(intent))
    assert webhooks.process_mpgs_event(row.uuid) == "succeeded"


# ── Poller ───────────────────────────────────────────────────────────────────
def test_poller_settles_a_stuck_intent_from_retrieve_order(http):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    age(intent, 11)
    http.on("GET", f"/order/{intent.uuid}", order_json(intent))
    assert polling.poll_stuck_intents()["settled"] == 1
    order.refresh_from_db()
    assert order.status == "funded" and escrow() == Decimal("110.00")
    assert polling.poll_stuck_intents()["settled"] == 0


def test_poller_leaves_a_fresh_intent_alone(http):
    _, intent = open_intent(UserFactory(), http)
    age(intent, 9)
    before = len(http.calls)
    polling.poll_stuck_intents()
    assert len(http.calls) == before


def test_poller_does_not_fail_a_decline_or_a_missing_order_early(http):
    _, intent = open_intent(UserFactory(), http)
    age(intent, 20)
    http.on("GET", f"/order/{intent.uuid}", order_json(intent, result="FAILURE", status="FAILED"))
    polling.poll_stuck_intents()
    intent.refresh_from_db()
    assert intent.status == "processing"
    http.routes.pop(("GET", f"/order/{intent.uuid}"))  # now a 404: no payment was tried
    polling.poll_stuck_intents()
    intent.refresh_from_db()
    assert intent.status == "processing"


def test_poller_fails_a_declined_and_an_abandoned_intent_after_the_window(http):
    declined_order, declined = open_intent(UserFactory(), http)
    abandoned_order, abandoned = open_intent(UserFactory(), http)
    age(declined, 61)
    age(abandoned, 61)
    http.on(
        "GET", f"/order/{declined.uuid}", order_json(declined, result="FAILURE", status="FAILED")
    )  # the abandoned one has no order: 404
    assert polling.poll_stuck_intents()["settled"] == 2
    for intent, order in ((declined, declined_order), (abandoned, abandoned_order)):
        intent.refresh_from_db()
        order.refresh_from_db()
        assert intent.status == "failed" and order.status == "pending"
    assert escrow() == Decimal("0.00")


def test_a_payment_that_arrives_after_the_intent_failed_goes_to_a_human(http):
    order, intent = open_intent(UserFactory(), http)
    age(intent, 61)
    polling.poll_stuck_intents()  # 404: abandoned, failed
    intent.refresh_from_db()
    assert intent.status == "failed"
    http.on("GET", f"/order/{intent.uuid}", order_json(intent))
    assert mpgs.apply_order(intent, order_json(intent)) == "needs_review"
    assert mpgs.apply_order(intent, order_json(intent)) == "needs_review"
    order.refresh_from_db()
    assert order.status == "pending" and escrow() == Decimal("0.00")
    assert ReconciliationMismatch.objects.filter(payment_reference=intent.reference).count() == 1


def test_poller_survives_a_gateway_error_and_applies_a_lost_notification(http):
    _, stuck = open_intent(UserFactory(), http)
    age(stuck, 20)
    http.on("GET", f"/order/{stuck.uuid}", {}, status=500)
    assert polling.poll_stuck_intents()["errors"] == 1
    # a stored notification nobody applied
    _, lost = open_intent(UserFactory(), http)
    row, _ = webhooks.store_mpgs_notification("lost-1", hook_body(lost))
    PaymentWebhookEvent.objects.filter(pk=row.pk).update(
        created_at=timezone.now() - timedelta(minutes=6)
    )
    http.on("GET", f"/order/{lost.uuid}", order_json(lost))
    assert polling.poll_stuck_intents()["events_retried"] == 1
    lost.refresh_from_db()
    assert lost.status == "succeeded"


# ── One settlement, however many paths report it ─────────────────────────────
def test_return_page_webhook_and_poller_settle_exactly_once(
    client, http, django_capture_on_commit_callbacks
):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    http.on("GET", f"/order/{intent.uuid}", order_json(intent))
    age(intent, 15)
    confirm(buyer, intent)
    with django_capture_on_commit_callbacks(execute=True):
        post_hook(client, hook_body(intent))
    polling.poll_stuck_intents()
    confirm(buyer, intent)
    assert escrow() == Decimal("110.00")
    assert ledger.account_balance("client_funds", user=buyer) == Decimal("110.00")
    assert Invoice.objects.filter(order=order).count() == 1
    assert order.projects.count() == 1


def test_a_failed_or_pending_payment_never_funds_or_posts_to_escrow(
    client, http, django_capture_on_commit_callbacks
):
    buyer = UserFactory()
    order, intent = open_intent(buyer, http)
    age(intent, 90)
    for body in (
        order_json(intent, result="FAILURE", status="FAILED"),
        order_json(intent, result="PENDING", status="INITIATED"),
        order_json(intent, result="UNKNOWN", status="INITIATED"),
    ):
        http.on("GET", f"/order/{intent.uuid}", body)
        confirm(buyer, intent)
        with django_capture_on_commit_callbacks(execute=True):
            post_hook(client, hook_body(intent), notification_id=str(body["result"]))
        polling.poll_stuck_intents()
        order.refresh_from_db()
        assert order.status != "funded"
        assert escrow() == Decimal("0.00")
        assert not Invoice.objects.filter(order=order).exists()


# ── Production guard ─────────────────────────────────────────────────────────
def _boot_production(**env):
    base = {
        "PATH": "/usr/bin:/bin",
        "SECRET_KEY": "x" * 40,
        "DATABASE_URL": "sqlite:///:memory:",
        "REDIS_URL": "redis://localhost:6379/0",
        "ALLOWED_HOSTS": "example.test",
        "PAYMENT_GATEWAY": "mpgs",
        "DJANGO_SETTINGS_MODULE": "config.settings.production",
    }
    base.update(env)
    code = "import django.conf as c; c.settings.PAYMENT_GATEWAY"
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(django_settings.BASE_DIR),
        env=base,
        capture_output=True,
        text=True,
        timeout=60,
    )


FULL = {
    "MPGS_MERCHANT_ID": "TESTMERCH",
    "MPGS_API_PASSWORD": "pw_test_fake",
    "MPGS_NOTIFICATION_SECRET": "s",
    "MPGS_GATEWAY_HOST": HOST,
}


def test_production_refuses_to_boot_with_mpgs_and_a_missing_value():
    pytest.importorskip("sentry_sdk")
    ok = _boot_production(**FULL)
    assert ok.returncode == 0, ok.stderr[-800:]
    for name in FULL:
        env = {k: v for k, v in FULL.items() if k != name}
        r = _boot_production(**env)
        assert r.returncode != 0 and name in r.stderr, (name, r.stderr[-400:])
    blank = _boot_production(**FULL, MPGS_API_VERSION="")
    assert blank.returncode != 0 and "MPGS_API_VERSION" in blank.stderr
    bad = _boot_production(**FULL, MPGS_INTERACTION_OPERATION="SALE")
    assert bad.returncode != 0 and "MPGS_INTERACTION_OPERATION" in bad.stderr


def test_production_with_the_default_gateway_does_not_need_mpgs_values():
    pytest.importorskip("sentry_sdk")
    r = _boot_production(PAYMENT_GATEWAY="mock")
    assert r.returncode == 0, r.stderr[-800:]
