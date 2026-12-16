"""M5 integration: quote -> contract -> checkout -> fund flow + finance overview/rows/earnings."""

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tests.factories import UserFactory

pytestmark = pytest.mark.integration


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def test_quote_endpoint(db):
    api = APIClient()
    resp = api.post(
        "/api/v1/engagement/quote",
        {
            "base": 2000,
            "currency": "USD",
            "teamSize": 2,
            "weeks": 6,
            "rush": True,
            "taxable": False,
            "addons": [{"id": "a", "label": "QA", "detail": "", "amount": 400}],
        },
        format="json",
    )
    assert resp.status_code == 200
    q = resp.json()["data"]
    assert q["total"] > q["subtotal"]  # fee added
    assert q["teamSize"] == 2 and q["weeks"] == 6


def test_full_commerce_flow(db):
    """quote -> contract -> checkout -> fund produces a funded project + invoice."""
    user = UserFactory(role="individual_client")
    api = _auth(user)

    quote = api.post(
        "/api/v1/engagement/quote", {"base": 5000, "currency": "USD", "weeks": 8}, format="json"
    ).json()["data"]

    blueprint = {
        "scope": ["Build feature"],
        "deliverables": ["Release"],
        "milestones": [
            {"name": "Phase 1", "weeks": 4, "payoutPct": 50, "acceptance": "Accepted"},
            {"name": "Phase 2", "weeks": 4, "payoutPct": 50, "acceptance": "Accepted"},
        ],
    }
    contract = api.post(
        "/api/v1/engagement/contract",
        {"quote": quote, "providerName": "Ada Dev", "engagement": "Build", "blueprint": blueprint},
        format="json",
    ).json()["data"]
    assert contract["reference"].startswith("CTR-")
    assert len(contract["milestones"]) == 2
    assert round(sum(m["amount"] for m in contract["milestones"]), 2) == round(quote["total"], 2)

    checkout = api.post(
        "/api/v1/engagement/checkout", {"contract": contract, "quote": quote}, format="json"
    ).json()["data"]
    assert checkout["total"] == quote["total"]
    assert len(checkout["fundingMethods"]) >= 1

    funding = api.post(
        "/api/v1/engagement/fund",
        {
            "checkoutId": checkout["id"],
            "method": "card",
            "providerName": "Ada Dev",
            "engagement": "Build",
            "amount": quote["total"],
            "currency": "USD",
        },
        format="json",
    ).json()["data"]
    assert funding["projectId"].startswith("PRJ-")
    assert funding["fundedAmount"] == quote["total"]

    # Order is funded, escrow posted, invoice created.
    from apps.finance.models import Order

    order = Order.objects.get(uuid=checkout["id"])
    assert order.status == "funded"
    assert order.invoices.count() == 1

    from apps.finance import ledger

    assert ledger.account_balance("escrow") > 0


def test_finance_overview_requires_auth(db):
    api = APIClient()
    assert api.get("/api/v1/platform/finance").status_code == 401


def test_finance_overview_shape(db):
    user = UserFactory()
    resp = _auth(user).get("/api/v1/platform/finance")
    assert resp.status_code == 200
    data = resp.json()["data"]
    for key in (
        "balance",
        "pending",
        "paid",
        "fees",
        "credits",
        "nextPayout",
        "currency",
        "breakdown",
    ):
        assert key in data
    # Amounts now come from the ledger in the base currency (EGP), so no "$" is added.
    assert data["currency"] == "EGP" and data["balance"] == "0"


def test_finance_rows_kinds(db):
    user = UserFactory()
    api = _auth(user)
    for kind in ("invoices", "payments", "payouts", "refunds", "credits", "history"):
        resp = api.get(f"/api/v1/platform/{kind}")
        assert resp.status_code == 200
        assert "results" in resp.json()["data"]


def test_freelancer_earnings_and_pricing(db):
    user = UserFactory(role="freelancer")
    api = _auth(user)
    earnings = api.get("/api/v1/freelancer/earnings")
    assert earnings.status_code == 200
    assert "totals" in earnings.json()["data"]

    pricing = api.post(
        "/api/v1/freelancer/pricing",
        {"base": 90, "complexity": 1.3, "urgency": 1.4, "demand": 1.8},
        format="json",
    )
    assert pricing.status_code == 200
    assert pricing.json()["data"]["recommended"] > 0


def test_earnings_never_lists_other_users_payouts(db):
    """Regression: GET /freelancer/earnings used to return the first 12 payouts of everyone."""
    from apps.finance.models import Payout

    Payout.objects.create(provider_name="Someone Else", reference="PO-X", amount=999)
    user = UserFactory(role="freelancer")
    data = _auth(user).get("/api/v1/freelancer/earnings").json()["data"]
    assert data["payouts"] == []
