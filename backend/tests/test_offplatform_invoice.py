"""Spec 10 task 9: a freelancer invoices a client who is not on the platform, paid by link."""

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.finance import ledger
from apps.finance.models import Invoice, PaymentLink
from tests.factories import UserFactory
from tests.payments_helpers import auth, make_provider
from tests.pdf_text import extract_text

pytestmark = pytest.mark.django_db
URL = "/api/v1/freelancer/invoices"
BODY = {
    "clientName": "Layla Hassan",
    "clientEmail": "layla@example.com",
    "title": "Brand identity",
    "description": "Logo and guide",
    "amount": "1500.00",
    "dueDate": "2027-02-01",
}


def _make(owner, **over):
    return auth(owner).post(URL, {**BODY, **over}, format="json")


def test_creates_an_invoice_and_a_payment_link_for_the_same_amount():
    owner, _ = make_provider()
    r = _make(owner)
    assert r.status_code == 201, r.content
    data = r.json()["data"]
    inv = Invoice.objects.get(uuid=data["invoice"]["id"])
    link = PaymentLink.objects.get(token=data["link"]["token"])
    assert inv.payment_link == link and link.owner == owner
    assert inv.amount == link.amount == Decimal("1500.00")
    assert inv.kind == "payment_link" and inv.status == "sent" and inv.recipient_user == owner
    assert "Layla Hassan" in inv.client and "layla@example.com" in inv.client
    assert str(inv.due_at) == "2027-02-01"
    assert inv.number.startswith("FL") and inv.number.endswith("-000001")


def test_numbers_run_per_freelancer_without_gaps():
    a, _ = make_provider("a1")
    b, _ = make_provider("b1")
    assert _make(a).json()["data"]["invoice"]["number"].endswith("-000001")
    assert _make(a).json()["data"]["invoice"]["number"].endswith("-000002")
    assert _make(b).json()["data"]["invoice"]["number"].endswith("-000001")


def test_the_invoice_shows_in_the_freelancers_list_and_nobody_elses():
    owner, _ = make_provider()
    _make(owner)
    rows = auth(owner).get(URL).json()["data"]["results"]
    assert [r["client"] for r in rows] == ["Layla Hassan <layla@example.com>"]
    assert auth(UserFactory()).get(URL).json()["data"]["results"] == []


def test_the_client_pays_the_link_and_the_invoice_becomes_paid():
    owner, _ = make_provider()
    data = _make(owner).json()["data"]
    token = data["link"]["token"]
    pay = APIClient().post(f"/api/v1/finance/payment-links/{token}/pay", {}, format="json")
    assert pay.status_code == 200, pay.content
    assert Invoice.objects.get(uuid=data["invoice"]["id"]).status == "paid"
    assert ledger.account_balance("provider_earnings", user=owner) == Decimal("1500.00")


def test_pdf_of_the_invoice_has_the_client_and_amount_as_text():
    owner, _ = make_provider()
    inv = _make(owner).json()["data"]["invoice"]
    r = auth(owner).get(f"/api/v1/finance/invoices/{inv['id']}/pdf?lang=en")
    assert r.status_code == 200
    text = "\n".join(extract_text(r.content))
    assert "Layla Hassan" in text and "Service: 1500.00" in text
    assert auth(UserFactory()).get(f"/api/v1/finance/invoices/{inv['id']}/pdf").status_code == 404


@pytest.mark.parametrize(
    "over,field",
    [
        ({"clientName": " "}, "clientName"),
        ({"amount": "0"}, "amount"),
        ({"amount": "abc"}, "amount"),
        ({"title": ""}, "title"),
        ({"dueDate": "soon"}, "dueDate"),
    ],
)
def test_bad_input_is_refused_and_nothing_is_made(over, field):
    owner, _ = make_provider()
    r = _make(owner, **over)
    assert r.status_code == 400
    assert Invoice.objects.count() == 0 and PaymentLink.objects.count() == 0


def test_login_is_required():
    assert APIClient().post(URL, BODY, format="json").status_code in (401, 403)
