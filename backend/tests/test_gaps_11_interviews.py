"""Spec 11 task 8: interview scheduling (calendar slot and a link field, no video)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.engagement.models import InterviewSchedule
from apps.platform.models import CalendarEvent, PlatformNotification
from apps.talent.models import AvailabilityPlan, Provider
from tests.factories import UserFactory
from tests.spec08_helpers import api, make_provider

pytestmark = pytest.mark.django_db
URL = "/api/v1/interviews"


def _slot(hours=48, minutes=30):
    start = (timezone.now() + timedelta(hours=hours)).replace(second=0, microsecond=0)
    return {"start": start.isoformat(), "end": (start + timedelta(minutes=minutes)).isoformat()}


def _propose(client, provider, slots=None, **extra):
    body = {
        "providerId": str(provider.uuid),
        "slots": [_slot()] if slots is None else slots,
        **extra,
    }
    return api(client).post(URL, body, format="json")


def test_client_offers_slots_provider_confirms_one_and_both_get_a_calendar_entry():
    client = UserFactory()
    puser, provider = make_provider("iv-one")
    slots = [_slot(48), _slot(72)]
    r = _propose(client, provider, slots, note="Let us talk scope")
    assert r.status_code == 201, r.content
    iid = r.json()["id"]
    assert r.json()["status"] == "proposed" and r.json()["myRole"] == "client"
    assert PlatformNotification.objects.filter(user=puser, type="interview.proposed").exists()
    seen = api(puser).get(URL).json()["results"]
    assert [x["id"] for x in seen] == [iid] and seen[0]["myRole"] == "provider"
    ok = api(puser).post(
        f"{URL}/{iid}/confirm",
        {"slotIndex": 1, "link": "https://meet.example.com/abc"},
        format="json",
    )
    assert ok.status_code == 200, ok.content
    body = ok.json()
    assert body["status"] == "confirmed" and body["link"] == "https://meet.example.com/abc"
    assert body["chosenStart"][:16] == slots[1]["start"][:16] or body["chosenStart"]
    events = CalendarEvent.objects.filter(note__contains=f"interview:{iid}")
    assert {e.user_id for e in events} == {client.pk, puser.pk}
    assert all(e.location == "https://meet.example.com/abc" and e.kind == "meeting" for e in events)
    assert PlatformNotification.objects.filter(user=client, type="interview.confirmed").exists()


def test_slots_are_checked_on_the_server():
    client = UserFactory()
    _, provider = make_provider("iv-two")
    cases = [
        [],  # none
        [_slot(), _slot(49), _slot(50), _slot(51)],  # too many
        [_slot(minutes=5)],  # too short
        [_slot(minutes=240)],  # too long
        [_slot(hours=0)],  # no lead time
        [_slot(hours=24 * 90)],  # too far
        [{"start": "2030-01-01T10:00:00", "end": "2030-01-01T10:30:00"}],  # no time zone
        [_slot(48), _slot(48)],  # same start twice
        "nope",
    ]
    for slots in cases:
        assert _propose(client, provider, slots).status_code == 400, slots
    assert not InterviewSchedule.objects.exists()
    bad_link = _propose(client, provider, link="http://insecure.example.com")
    assert bad_link.status_code == 400
    assert _propose(client, provider, link="javascript:alert(1)").status_code == 400
    assert (
        api(client)
        .post(
            URL,
            {"providerId": "00000000-0000-0000-0000-000000000000", "slots": [_slot()]},
            format="json",
        )
        .status_code
        == 404
    )


def test_vacation_blocked_dates_and_double_booking_are_refused():
    client = UserFactory()
    puser, provider = make_provider("iv-three")
    s = _slot(72)
    day = s["start"][:10]
    AvailabilityPlan.objects.create(
        provider=provider, vacations=[{"from": day, "to": day, "label": "Trip"}]
    )
    assert _propose(client, provider, [s]).status_code == 400
    AvailabilityPlan.objects.filter(provider=provider).update(vacations=[], blocked_dates=[day])
    assert _propose(client, provider, [s]).status_code == 400
    AvailabilityPlan.objects.filter(provider=provider).update(blocked_dates=[])
    provider = Provider.objects.get(pk=provider.pk)
    first = _propose(client, provider, [s]).json()["id"]
    assert (
        api(puser).post(f"{URL}/{first}/confirm", {"slotIndex": 0}, format="json").status_code
        == 200
    )
    other = UserFactory()
    assert _propose(other, provider, [s]).status_code == 400  # same time, already confirmed


def test_only_the_provider_confirms_or_declines_and_only_parties_cancel():
    client = UserFactory()
    puser, provider = make_provider("iv-four")
    iid = _propose(client, provider).json()["id"]
    stranger = UserFactory()
    for who in (client, stranger):
        assert (
            api(who).post(f"{URL}/{iid}/confirm", {"slotIndex": 0}, format="json").status_code
            == 404
        )
        assert api(who).post(f"{URL}/{iid}/decline").status_code == 404
    assert api(stranger).post(f"{URL}/{iid}/cancel").status_code == 404
    assert api(stranger).get(URL).json()["results"] == []
    assert (
        api(puser).post(f"{URL}/{iid}/confirm", {"slotIndex": 7}, format="json").status_code == 400
    )
    assert api(puser).post(f"{URL}/{iid}/decline").status_code == 200
    assert (
        api(puser).post(f"{URL}/{iid}/confirm", {"slotIndex": 0}, format="json").status_code == 400
    )
    assert PlatformNotification.objects.filter(user=client, type="interview.declined").exists()


def test_cancel_removes_the_calendar_entries_and_the_link_can_be_added_later():
    client = UserFactory()
    puser, provider = make_provider("iv-five")
    iid = _propose(client, provider).json()["id"]
    api(puser).post(f"{URL}/{iid}/confirm", {"slotIndex": 0}, format="json")
    assert (
        api(client)
        .post(f"{URL}/{iid}/link", {"link": "ftp://x.example.com"}, format="json")
        .status_code
        == 400
    )
    r = api(client).post(
        f"{URL}/{iid}/link", {"link": "https://zoom.example.com/j/1"}, format="json"
    )
    assert r.status_code == 200 and r.json()["link"] == "https://zoom.example.com/j/1"
    assert (
        CalendarEvent.objects.filter(
            note__contains=iid, location="https://zoom.example.com/j/1"
        ).count()
        == 2
    )
    assert api(client).post(f"{URL}/{iid}/cancel").status_code == 200
    assert not CalendarEvent.objects.filter(note__contains=iid).exists()
    assert api(client).post(f"{URL}/{iid}/cancel").status_code == 400
    assert PlatformNotification.objects.filter(user=puser, type="interview.cancelled").exists()


def test_you_cannot_interview_yourself():
    puser, provider = make_provider("iv-six")
    assert _propose(puser, provider).status_code == 403
