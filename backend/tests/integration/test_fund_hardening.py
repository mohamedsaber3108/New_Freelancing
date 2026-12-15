"""Money endpoint hardening: funding needs a login, the server price wins, no double funding,
and the Stripe webhook refuses unsigned bodies unless a dev flag is on."""

from decimal import Decimal

import pytest
from django.test import override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.finance.models import Order, OrderStatus, PaymentIntent
from tests.factories import UserFactory

pytestmark = pytest.mark.integration


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _order(user, total="1000"):
    return Order.objects.create(
        user=user,
        provider_name="Ada Dev",
        engagement="Build",
        milestones=[{"name": "M1", "amount": float(total), "due": None}],
        currency="USD",
        subtotal=Decimal(total),
        total=Decimal(total),
        status=OrderStatus.PENDING,
    )


def _fund(client, order_id, amount=1):
    return client.post(
        "/api/v1/engagement/fund",
        {
            "checkoutId": str(order_id),
            "method": "card",
            "providerName": "Ada Dev",
            "engagement": "Build",
            "amount": amount,
            "currency": "EUR",
        },
        format="json",
    )


def test_fund_requires_login(db):
    order = _order(UserFactory())
    resp = _fund(APIClient(), order.uuid)
    assert resp.status_code in (401, 403)
    order.refresh_from_db()
    assert order.status == OrderStatus.PENDING


def test_fund_uses_server_price_not_client_amount(db):
    user = UserFactory()
    order = _order(user, "1000")
    resp = _fund(_auth(user), order.uuid, amount=1)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["fundedAmount"] == 1000.0
    assert data["currency"] == "USD"
    assert PaymentIntent.objects.get(order=order).amount == Decimal("1000")


def test_fund_anonymous_order_is_adopted_by_the_payer(db):
    user = UserFactory()
    order = _order(None)
    assert _fund(_auth(user), order.uuid).status_code == 200
    order.refresh_from_db()
    assert order.user_id == user.id


def test_fund_unknown_checkout_is_404_and_creates_nothing(db):
    user = UserFactory()
    resp = _fund(_auth(user), "00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404
    assert PaymentIntent.objects.count() == 0


def test_fund_bad_checkout_id_is_404(db):
    resp = _fund(_auth(UserFactory()), "not-a-uuid")
    assert resp.status_code == 404


def test_fund_other_users_order_is_404(db):
    owner, other = UserFactory(), UserFactory()
    order = _order(owner)
    resp = _fund(_auth(other), order.uuid)
    assert resp.status_code == 404
    order.refresh_from_db()
    assert order.status == OrderStatus.PENDING


def test_fund_twice_is_409_and_one_intent(db):
    user = UserFactory()
    order = _order(user)
    client = _auth(user)
    assert _fund(client, order.uuid).status_code == 200
    assert _fund(client, order.uuid).status_code == 409
    assert PaymentIntent.objects.filter(order=order).count() == 1


def test_webhook_without_secret_is_refused_by_default(db):
    resp = APIClient().post(
        "/api/v1/webhooks/stripe",
        {"type": "payment_intent.succeeded", "data": {"object": {"id": "pi_x"}}},
        format="json",
    )
    assert resp.status_code == 503


@override_settings(STRIPE_WEBHOOK_ALLOW_UNSIGNED=True)
def test_webhook_without_secret_works_only_with_dev_flag(db):
    resp = APIClient().post(
        "/api/v1/webhooks/stripe",
        {"type": "payment_intent.succeeded", "data": {"object": {"id": "pi_x"}}},
        format="json",
    )
    assert resp.status_code == 200
