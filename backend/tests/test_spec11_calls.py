"""Spec 11 task 5 (per-minute billing from the measured call) and task 8 (interview call room)."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.buying import services
from apps.buying.models import ConsultationBooking, ConsultationSlot
from apps.engagement.models import InterviewSchedule
from apps.marketplace.models import ConsultationType, Expert
from apps.realtime import calls
from apps.realtime.models import CallRoom
from apps.talent.models import Provider
from tests.factories import UserFactory
from tests.payments_helpers import auth
from tests.spec08_helpers import api, make_provider

pytestmark = pytest.mark.django_db
API = "/api/v1"


@pytest.fixture
def lk(settings):
    settings.CALLS_ENABLED = True
    settings.LIVEKIT_URL = "wss://lk.test"
    settings.LIVEKIT_API_URL = "https://lk.test"
    settings.LIVEKIT_API_KEY = "APIkey"
    settings.LIVEKIT_API_SECRET = "s" * 40


@pytest.fixture
def booked():
    prov = Provider.objects.create(
        owner_user=UserFactory(), provider_type="freelancer", slug="ex-c", name="Ex"
    )
    ex = Expert.objects.create(provider=prov, slug="ex-c", name="Dr Ex")
    ctype = ConsultationType.objects.create(
        expert=ex, label="Diagnosis", duration_minutes=60, price_amount=Decimal("120.00")
    )
    start = timezone.now() + timedelta(days=1)
    slot = ConsultationSlot.objects.create(expert=ex, start=start, end=start + timedelta(hours=1))
    client = UserFactory()
    r = auth(client).post(
        f"{API}/consultations/bookings",
        {"slotId": str(slot.uuid), "consultationTypeId": str(ctype.uuid), "metering": "per_minute"},
        format="json",
    )
    ref = r.json()["data"]["reference"]
    services.confirm_paid(ConsultationBooking.objects.get(reference=ref).pk)
    return client, ex.provider.owner_user, ref


def _complete(provider_user, ref, **body):
    return auth(provider_user).post(
        f"{API}/consultations/{ref}/complete", {"notes": [], **body}, format="json"
    )


def _held_call(client, ref, minutes, end=True):
    room = (
        auth(client)
        .post(f"{API}/calls/rooms", {"consultationRef": ref}, format="json")
        .json()["data"]
    )
    CallRoom.objects.filter(uuid=room["id"]).update(
        started_at=timezone.now() - timedelta(minutes=minutes, seconds=10)
    )
    if end:
        calls.end_room(CallRoom.objects.get(uuid=room["id"]))
    return room["id"]


# ── task 5 ──────────────────────────────────────────────────────────────────────
def test_the_measured_call_sets_the_minutes_and_typed_minutes_are_ignored(lk, booked):
    client, expert_user, ref = booked
    _held_call(client, ref, 24)  # 24 min 10 s rounds up to 25
    r = _complete(expert_user, ref, actualMinutes=60)  # the expert types a full hour
    assert r.status_code == 200, r.content
    b = ConsultationBooking.objects.get(reference=ref)
    assert b.actual_minutes == 25 and b.minutes_source == "call"
    assert b.billed_amount == Decimal("50.00") and b.refund_amount == Decimal("70.00")
    assert r.json()["data"]["minutesSource"] == "call"


def test_a_call_still_open_is_ended_by_finishing_the_booking(lk, booked):
    client, expert_user, ref = booked
    room_id = _held_call(client, ref, 9, end=False)
    assert _complete(expert_user, ref).status_code == 200
    assert CallRoom.objects.get(uuid=room_id).status == "ended"
    assert ConsultationBooking.objects.get(reference=ref).actual_minutes == 10


def test_typed_minutes_are_the_fallback_when_no_call_ran(booked):
    _, expert_user, ref = booked
    r = _complete(expert_user, ref, actualMinutes=30)
    assert r.status_code == 200
    b = ConsultationBooking.objects.get(reference=ref)
    assert b.actual_minutes == 30 and b.minutes_source == "typed"
    assert b.billed_amount == Decimal("60.00")


def test_no_call_and_no_typed_minutes_is_refused(booked):
    _, expert_user, ref = booked
    r = _complete(expert_user, ref)
    assert r.status_code == 400
    assert ConsultationBooking.objects.get(reference=ref).status == "confirmed"


def test_a_room_that_nobody_joined_falls_back_to_typed_minutes(lk, booked):
    client, expert_user, ref = booked
    auth(client).post(f"{API}/calls/rooms", {"consultationRef": ref}, format="json")
    assert _complete(expert_user, ref, actualMinutes=20).status_code == 200
    assert ConsultationBooking.objects.get(reference=ref).minutes_source == "typed"


def test_only_the_two_parties_of_a_paid_booking_can_open_its_room(lk, booked):
    client, expert_user, ref = booked
    url = f"{API}/calls/rooms"
    assert auth(UserFactory()).post(url, {"consultationRef": ref}, format="json").status_code == 404
    first = auth(client).post(url, {"consultationRef": ref}, format="json").json()["data"]["id"]
    assert (
        auth(expert_user).post(url, {"consultationRef": ref}, format="json").json()["data"]["id"]
        == first
    )
    token = auth(expert_user).post(f"{API}/calls/rooms/{first}/token")
    assert token.status_code == 200
    assert auth(UserFactory()).post(f"{API}/calls/rooms/{first}/token").status_code == 404


# ── task 8 ──────────────────────────────────────────────────────────────────────
def _confirmed_interview(link=""):
    client = UserFactory()
    puser, provider = make_provider("iv-call")
    start = (timezone.now() + timedelta(hours=48)).replace(second=0, microsecond=0)
    slot = {"start": start.isoformat(), "end": (start + timedelta(minutes=30)).isoformat()}
    r = api(client).post(
        f"{API}/interviews", {"providerId": str(provider.uuid), "slots": [slot]}, format="json"
    )
    assert r.status_code == 201, r.content
    iid = r.json()["id"]
    body = {"slotIndex": 0, **({"link": link} if link else {})}
    ok = api(puser).post(f"{API}/interviews/{iid}/confirm", body, format="json")
    assert ok.status_code == 200, ok.content
    return client, puser, iid, ok.json()


def test_confirming_with_calls_on_creates_a_room_both_people_can_join(lk):
    client, puser, iid, body = _confirmed_interview()
    room = CallRoom.objects.get(interview__uuid=iid)
    assert body["callRoomId"] == str(room.uuid) and room.status == "open"
    for user in (client, puser):
        t = api(user).post(f"{API}/calls/rooms/{room.uuid}/token")
        assert t.status_code == 200 and (t.json().get("data") or t.json())["token"]
    assert api(UserFactory()).post(f"{API}/calls/rooms/{room.uuid}/token").status_code == 404
    seen = api(client).get(f"{API}/interviews").json()["results"][0]
    assert seen["callRoomId"] == str(room.uuid)


def test_confirming_with_calls_off_makes_no_room_and_keeps_the_link(settings):
    settings.CALLS_ENABLED = False
    _, _, iid, body = _confirmed_interview(link="https://meet.example.com/abc")
    assert body["callRoomId"] is None and body["link"] == "https://meet.example.com/abc"
    assert CallRoom.objects.count() == 0
    assert InterviewSchedule.objects.get(uuid=iid).status == "confirmed"


def test_an_unconfirmed_interview_has_no_room(lk):
    client = UserFactory()
    _, provider = make_provider("iv-call2")
    start = (timezone.now() + timedelta(hours=48)).replace(second=0, microsecond=0)
    slot = {"start": start.isoformat(), "end": (start + timedelta(minutes=30)).isoformat()}
    iid = (
        api(client)
        .post(
            f"{API}/interviews", {"providerId": str(provider.uuid), "slots": [slot]}, format="json"
        )
        .json()["id"]
    )
    r = api(client).post(f"{API}/calls/rooms", {"interviewId": iid}, format="json")
    assert r.status_code == 404
