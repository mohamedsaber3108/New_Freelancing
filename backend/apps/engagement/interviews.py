"""
Interview scheduling (Spec 11 task 8, Req 3.2). A time slot, a calendar entry for both people,
and a place to meet. With calls switched on (CALLS_ENABLED, spec 07) confirming an interview opens
a call room through the spec 07 room endpoint's service, and both people join it with the normal
room token. With calls off, the link field (any https address) is the only meeting place.

Flow: the client proposes 1 to 3 slots -> the provider confirms one (or declines) -> both get a
calendar entry -> either side may cancel. Slots must be in the future, 15 to 120 minutes long, and
not inside the provider's vacation, blocked dates, or an interview they already confirmed.
Times are stored in UTC and the calendar entries say so.

shortcut: availability here means the provider's vacations, blocked dates and confirmed
interviews. It does not read the weekly hours table, which counts work hours, not call times.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from datetime import timezone as dt_timezone
from urllib.parse import urlparse

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.core import audit

from .access import notify_both
from .models import InterviewSchedule, InterviewStatus

MAX_SLOTS = 3
MIN_MINUTES, MAX_MINUTES = 15, 120
MAX_DAYS_AHEAD = 60
MIN_LEAD = timedelta(hours=1)


def clean_link(raw) -> str:
    link = str(raw or "").strip()
    if not link:
        return ""
    p = urlparse(link)
    if p.scheme != "https" or not p.netloc or len(link) > 300 or any(c.isspace() for c in link):
        raise ValidationError(
            {"link": "Use a full https address, for example https://meet.example.com/abc."}
        )
    return link


def _parse(raw, field) -> datetime:
    try:
        d = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValidationError({field: "Send a date and time with its time zone."}) from None
    if d.tzinfo is None:
        raise ValidationError({field: "Send a date and time with its time zone."})
    return d.astimezone(dt_timezone.utc)


def _blocked_day(provider, day: date) -> bool:
    plan = getattr(provider, "availability_plan", None)
    if plan is None:
        return False
    if day.isoformat() in {str(x)[:10] for x in (plan.blocked_dates or [])}:
        return True
    for v in plan.vacations or []:
        try:
            if date.fromisoformat(str(v["from"])) <= day <= date.fromisoformat(str(v["to"])):
                return True
        except (KeyError, ValueError, TypeError):
            continue
    return False


def _overlaps(provider, start, end, exclude_pk=None) -> bool:
    qs = InterviewSchedule.objects.filter(
        provider=provider, status=InterviewStatus.CONFIRMED,
        chosen_start__lt=end, chosen_end__gt=start,
    )  # fmt: skip
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    return qs.exists()


def _check_slot(provider, start, end, exclude_pk=None) -> None:
    now = timezone.now()
    minutes = (end - start).total_seconds() / 60
    if not MIN_MINUTES <= minutes <= MAX_MINUTES:
        raise ValidationError({"slots": f"Each slot lasts {MIN_MINUTES} to {MAX_MINUTES} minutes."})
    if start < now + MIN_LEAD or start > now + timedelta(days=MAX_DAYS_AHEAD):
        raise ValidationError({"slots": f"Pick a time from 1 hour to {MAX_DAYS_AHEAD} days ahead."})
    if provider.availability == "unavailable" or _blocked_day(provider, start.date()):
        raise ValidationError({"slots": "The provider is not available on that day."})
    if _overlaps(provider, start, end, exclude_pk):
        raise ValidationError({"slots": "The provider already has an interview at that time."})


def _view(i: InterviewSchedule, user) -> dict:
    mine = "client" if i.client_id == user.pk else "provider"
    return {
        "id": str(i.uuid),
        "status": i.status,
        "myRole": mine,
        "providerId": str(i.provider.uuid),
        "providerName": i.provider.name,
        "clientName": i.client.get_full_name() or i.client.email,
        "slots": i.slots,
        "chosenStart": i.chosen_start.isoformat() if i.chosen_start else None,
        "chosenEnd": i.chosen_end.isoformat() if i.chosen_end else None,
        "link": i.meeting_link,
        "callRoomId": _room_id(i),
        "note": i.note,
        "createdAt": i.created_at.isoformat(),
    }


def _room_id(i: InterviewSchedule) -> str | None:
    # In Python so the prefetch in mine() is used instead of one query per interview.
    room = max(i.call_rooms.all(), key=lambda r: r.created_at, default=None)
    return str(room.uuid) if room else None


def _open_call_room(i: InterviewSchedule, user) -> None:
    """Calls on: make the interview's room now, so both people find it when the time comes."""
    from django.conf import settings

    if not settings.CALLS_ENABLED:
        return
    from apps.realtime import calls

    calls.open_room(user, interview_id=str(i.uuid))


def mine(user) -> list[dict]:
    from django.db.models import Q

    rows = (
        InterviewSchedule.objects.filter(Q(client=user) | Q(provider__owner_user=user))
        .select_related("provider", "client")
        .prefetch_related("call_rooms")
        .order_by("-created_at")[:50]
    )
    return [_view(i, user) for i in rows]


def _get(user, uuid, *, as_role: str | None = None) -> InterviewSchedule:
    i = (
        InterviewSchedule.objects.select_for_update(of=("self",))
        .select_related("provider", "client", "provider__owner_user")
        .filter(uuid=uuid)
        .first()
    )
    if i is None:
        raise NotFound("Interview not found.")
    is_client = i.client_id == user.pk
    is_provider = i.provider.owner_user_id == user.pk
    if (
        not (is_client or is_provider)
        or (as_role == "client" and not is_client)
        or (as_role == "provider" and not is_provider)
    ):
        raise NotFound("Interview not found.")
    return i


@transaction.atomic
def propose(client, provider_uuid, slots, link="", note="") -> dict:
    from apps.talent.models import Provider

    provider = (
        Provider.objects.select_related("owner_user", "availability_plan")
        .filter(uuid=provider_uuid, is_active=True)
        .first()
    )
    if provider is None or provider.owner_user_id is None:
        raise NotFound("Provider not found.")
    if provider.owner_user_id == client.pk:
        raise PermissionDenied("You cannot interview yourself.")
    if not isinstance(slots, list) or not 1 <= len(slots) <= MAX_SLOTS:
        raise ValidationError({"slots": f"Offer 1 to {MAX_SLOTS} time slots."})
    clean = []
    for n, s in enumerate(slots):
        if not isinstance(s, dict):
            raise ValidationError({"slots": "Each slot needs a start and an end."})
        start, end = _parse(s.get("start"), "slots"), _parse(s.get("end"), "slots")
        _check_slot(provider, start, end)
        clean.append({"start": start.isoformat(), "end": end.isoformat()})
    if len({c["start"] for c in clean}) != len(clean):
        raise ValidationError({"slots": "Each slot needs a different start."})
    i = InterviewSchedule.objects.create(
        client=client, provider=provider, slots=clean, meeting_link=clean_link(link),
        note=str(note or "").strip()[:500],
    )  # fmt: skip
    notify_both(
        provider.owner_user, "interview.proposed", i.uuid,
        ("Interview request", "A client offered interview times. Pick one."),
        ("طلب مقابلة", "اقترح عميل مواعيد للمقابلة. اختر واحدًا."),
    )  # fmt: skip
    audit.record(
        "interview.proposed", resource_type="interview", resource_id=str(i.uuid), actor=client
    )
    return _view(i, client)


def _calendar(i: InterviewSchedule) -> None:
    from apps.platform.models import CalendarEvent

    title = f"Interview: {i.provider.name}"
    for user in (i.client, i.provider.owner_user):
        CalendarEvent.objects.create(
            user=user, title=title, kind="meeting", date=i.chosen_start.date(),
            start=i.chosen_start.strftime("%H:%M"), end=i.chosen_end.strftime("%H:%M"),
            location=i.meeting_link, note=f"Time is UTC. interview:{i.uuid}",
        )  # fmt: skip


def _drop_calendar(i: InterviewSchedule) -> None:
    from apps.platform.models import CalendarEvent

    CalendarEvent.objects.filter(note__contains=f"interview:{i.uuid}").delete()


@transaction.atomic
def confirm(user, uuid, slot_index, link="") -> dict:
    i = _get(user, uuid, as_role="provider")
    if i.status != InterviewStatus.PROPOSED:
        raise ValidationError({"detail": "This interview is no longer waiting for an answer."})
    try:
        slot = i.slots[int(slot_index)]
    except (TypeError, ValueError, IndexError):
        raise ValidationError({"slotIndex": "Pick one of the offered slots."}) from None
    start, end = _parse(slot["start"], "slots"), _parse(slot["end"], "slots")
    _check_slot(i.provider, start, end, exclude_pk=i.pk)
    i.chosen_start, i.chosen_end, i.status = start, end, InterviewStatus.CONFIRMED
    if link:
        i.meeting_link = clean_link(link)
    i.save()
    _calendar(i)
    _open_call_room(i, user)
    notify_both(
        i.client, "interview.confirmed", i.uuid,
        ("Interview confirmed", f"{i.provider.name} accepted a time."),
        ("تم تأكيد المقابلة", f"قبل {i.provider.name} موعدًا."),
    )  # fmt: skip
    audit.record(
        "interview.confirmed", resource_type="interview", resource_id=str(i.uuid), actor=user
    )
    return _view(i, user)


@transaction.atomic
def decline(user, uuid) -> dict:
    i = _get(user, uuid, as_role="provider")
    if i.status != InterviewStatus.PROPOSED:
        raise ValidationError({"detail": "This interview is no longer waiting for an answer."})
    i.status = InterviewStatus.DECLINED
    i.save(update_fields=["status", "updated_at"])
    notify_both(
        i.client, "interview.declined", i.uuid,
        ("Interview declined", f"{i.provider.name} cannot make those times."),
        ("تم رفض المقابلة", f"لا يستطيع {i.provider.name} الحضور في هذه المواعيد."),
    )  # fmt: skip
    return _view(i, user)


@transaction.atomic
def cancel(user, uuid) -> dict:
    i = _get(user, uuid)
    if i.status not in (InterviewStatus.PROPOSED, InterviewStatus.CONFIRMED):
        raise ValidationError({"detail": "This interview is already closed."})
    i.status = InterviewStatus.CANCELLED
    i.save(update_fields=["status", "updated_at"])
    _drop_calendar(i)
    from apps.realtime import calls

    for room in i.call_rooms.filter(status="open"):
        calls.end_room(room, by=user)
    other = i.provider.owner_user if i.client_id == user.pk else i.client
    notify_both(
        other, "interview.cancelled", i.uuid,
        ("Interview cancelled", "The other person cancelled the interview."),
        ("أُلغيت المقابلة", "ألغى الطرف الآخر المقابلة."),
    )  # fmt: skip
    return _view(i, user)


@transaction.atomic
def set_link(user, uuid, link) -> dict:
    i = _get(user, uuid)
    if i.status not in (InterviewStatus.PROPOSED, InterviewStatus.CONFIRMED):
        raise ValidationError({"detail": "This interview is closed."})
    i.meeting_link = clean_link(link)
    i.save(update_fields=["meeting_link", "updated_at"])
    if i.status == InterviewStatus.CONFIRMED:
        from apps.platform.models import CalendarEvent

        CalendarEvent.objects.filter(note__contains=f"interview:{i.uuid}").update(
            location=i.meeting_link
        )
    return _view(i, user)
