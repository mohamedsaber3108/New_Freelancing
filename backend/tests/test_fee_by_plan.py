"""Spec 06 task 6: the platform fee follows the buyer's plan (Individual 5%, Business 3%)."""

from decimal import Decimal

import pytest

from apps.finance.models import FeeSchedule, Order
from tests.factories import UserFactory
from tests.payments_helpers import auth

pytestmark = pytest.mark.django_db

QUOTE = {
    "currency": "EGP",
    "subtotal": 1000,
    "platformFee": 100,
    "taxes": 0,
    "total": 1100,
}
CONTRACT = {
    "providerName": "Ada",
    "engagement": "Site",
    "milestones": [{"name": "All", "amount": 1000, "due": "2027-01-01"}],
}


def test_plan_rows_are_seeded_with_the_spec_values_and_marked():
    rows = {r.plan: r for r in FeeSchedule.objects.exclude(plan="")}
    assert rows["individual"].platform_fee_pct == Decimal("5.00")
    assert rows["business"].platform_fee_pct == Decimal("3.00")
    assert all("from spec, owner may change" in r.note for r in rows.values())
    assert FeeSchedule.active().plan == "" and FeeSchedule.active().platform_fee_pct == 10


@pytest.mark.parametrize(
    "role,fee",
    [("individual_client", "50.00"), ("business_owner", "30.00"), ("enterprise_admin", "30.00")],
)
def test_checkout_uses_the_buyers_plan_not_the_number_the_page_sent(role, fee):
    buyer = UserFactory(role=role)
    r = auth(buyer).post(
        "/api/v1/engagement/checkout", {"contract": CONTRACT, "quote": QUOTE}, format="json"
    )
    assert r.status_code == 200, r.content
    order = Order.objects.get(user=buyer)
    assert order.platform_fee == Decimal(fee)
    assert order.total == Decimal("1000.00") + Decimal(fee)


def test_quote_shows_the_buyers_plan_fee():
    biz = auth(UserFactory(role="business_owner")).post(
        "/api/v1/engagement/quote", {"base": 1000, "currency": "EGP"}, format="json"
    )
    ind = auth(UserFactory(role="individual_client")).post(
        "/api/v1/engagement/quote", {"base": 1000, "currency": "EGP"}, format="json"
    )
    assert biz.json()["data"]["platformFee"] == 30.0 and ind.json()["data"]["platformFee"] == 50.0


def test_a_quote_without_a_fee_stays_without_one():
    """The contract funding path sends platformFee 0 on purpose (the fee is not added twice)."""
    buyer = UserFactory(role="individual_client")
    quote = {**QUOTE, "platformFee": 0, "total": 1000}
    r = auth(buyer).post(
        "/api/v1/engagement/checkout", {"contract": CONTRACT, "quote": quote}, format="json"
    )
    assert r.status_code == 200
    order = Order.objects.get(user=buyer)
    assert order.platform_fee == 0 and order.total == Decimal("1000.00")


def test_a_missing_plan_row_falls_back_to_the_default_schedule():
    FeeSchedule.objects.exclude(plan="").delete()
    assert FeeSchedule.for_user(UserFactory(role="business_owner")).platform_fee_pct == 10
