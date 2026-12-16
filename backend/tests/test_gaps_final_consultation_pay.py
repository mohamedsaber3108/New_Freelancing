"""Spec 11 task 5: a consultation booking is paid upfront through settle_intent, the ledger and
the mock gateway, so it can be confirmed and completed."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.buying import services
from apps.buying.models import BookingStatus, ConsultationSlot
from apps.finance.models import LedgerEntry, PaymentIntent
from apps.marketplace.models import ConsultationType, Expert
from tests.factories import UserFactory
from tests.spec08_helpers import api, make_provider

pytestmark = pytest.mark.django_db
API = "/api/v1"


def _booking(metering="per_slot"):
    puser, provider = make_provider("exp-pay")
    expert = Expert.objects.create(provider=provider, slug="exp-pay", name="Dr Pay")
    ctype = ConsultationType.objects.create(
        expert=expert,
        label="Diagnosis",
        duration_minutes=45,
        price_amount=Decimal("300"),
        currency="EGP",
    )
    start = timezone.now() + timedelta(days=2)
    slot = ConsultationSlot.objects.create(
        expert=expert, start=start, end=start + timedelta(hours=1)
    )
    client = UserFactory()
    return client, puser, services.book(client, slot.uuid, ctype.uuid, metering, {})


def test_paying_confirms_the_booking_posts_the_ledger_and_allows_completion():
    client, expert_user, b = _booking("per_minute")
    assert b.status == BookingStatus.PENDING_PAYMENT
    # an unpaid booking cannot be completed
    done = api(expert_user).post(
        f"{API}/consultations/{b.reference}/complete", {"actualMinutes": 30}, format="json"
    )
    assert done.status_code == 400
    r = api(client).post(f"{API}/consultations/{b.reference}/pay", {}, format="json")
    assert r.status_code == 200, r.content
    assert r.json()["payment"]["status"] == "succeeded"
    b.refresh_from_db()
    assert b.status == BookingStatus.CONFIRMED
    intent = PaymentIntent.objects.get(consultation_ref=b.reference)
    assert intent.amount == Decimal("300.00") and intent.currency == "EGP"
    entries = LedgerEntry.objects.filter(transaction__reference=intent.reference)
    assert sum(e.debit for e in entries) == sum(e.credit for e in entries) == Decimal("300.00")
    ok = api(expert_user).post(
        f"{API}/consultations/{b.reference}/complete", {"actualMinutes": 30}, format="json"
    )
    assert ok.status_code == 200, ok.content


def test_paying_twice_makes_one_intent_and_one_ledger_posting():
    client, _, b = _booking()
    for _ in range(2):
        assert api(client).post(f"{API}/consultations/{b.reference}/pay", {}).status_code == 200
    assert PaymentIntent.objects.filter(consultation_ref=b.reference).count() == 1
    assert LedgerEntry.objects.filter(transaction__kind="consultation_payment").count() == 2


def test_only_the_client_can_pay_and_the_body_cannot_set_the_amount():
    client, expert_user, b = _booking()
    assert api(expert_user).post(f"{API}/consultations/{b.reference}/pay", {}).status_code == 404
    assert api(UserFactory()).post(f"{API}/consultations/{b.reference}/pay", {}).status_code == 404
    api(client).post(f"{API}/consultations/{b.reference}/pay", {"amount": "1"}, format="json")
    assert PaymentIntent.objects.get(consultation_ref=b.reference).amount == Decimal("300.00")


def test_a_failed_payment_leaves_the_booking_waiting(monkeypatch):
    from apps.finance import commerce

    client, _, b = _booking()
    monkeypatch.setattr(commerce, "_ref", lambda prefix: "fail:" + prefix)
    r = api(client).post(f"{API}/consultations/{b.reference}/pay", {}, format="json")
    assert r.status_code == 200 and r.json()["payment"]["status"] == "failed"
    b.refresh_from_db()
    assert b.status == BookingStatus.PENDING_PAYMENT
    assert not LedgerEntry.objects.filter(transaction__kind="consultation_payment").exists()


def test_a_payment_that_does_not_match_the_booking_is_flagged_not_applied():
    from apps.finance import commerce
    from apps.finance.models import PaymentStatus

    client, _, b = _booking()
    intent = PaymentIntent.objects.create(
        user=client,
        reference="PAY-X",
        amount=Decimal("1.00"),
        currency="EGP",
        status=PaymentStatus.PROCESSING,
        consultation_ref=b.reference,
    )
    from django.db import transaction

    with transaction.atomic():
        commerce.settle_intent(intent, PaymentStatus.SUCCEEDED)
    intent.refresh_from_db()
    b.refresh_from_db()
    assert intent.status == PaymentStatus.NEEDS_REVIEW
    assert b.status == BookingStatus.PENDING_PAYMENT
