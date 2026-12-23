"""
Video calls through LiveKit (Spec 07 task 11). Server side only.

What is here: rooms for a conversation or a project, join tokens for members, a consent record,
recording through LiveKit Egress when every member agreed, a signed webhook, duration metering,
and the recap hook. All of it is off unless CALLS_ENABLED is set, and tokens need the LiveKit
keys from the environment.

What was not checked: nothing here has run against a LiveKit server. The token claims, the
webhook signature (a JWT signed with the API secret that carries a `sha256` claim of the body)
and the Egress call (`POST /twirp/livekit.Egress/StartRoomCompositeEgress` with a server token
that has `roomRecord`) follow LiveKit's public documentation. The tests use a fake HTTP call.
Confirm each one against a LiveKit Cloud project before enabling (docs/calls.md).

Tokens are JWTs signed with PyJWT, which is already installed. No LiveKit SDK is needed.
"""

from __future__ import annotations

import base64
import hashlib
import logging
import math
import secrets
import time

import httpx
import jwt
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core import audit
from apps.core.events import emit

from .models import CallConsent, CallRoom

logger = logging.getLogger(__name__)


class CallError(Exception):
    """A user-safe reason and an HTTP status."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


# ── switches ────────────────────────────────────────────────────────────────────
def require_enabled() -> None:
    if not settings.CALLS_ENABLED:
        raise CallError("Calls are not available.", 404)


def _keys() -> tuple[str, str]:
    key, secret = settings.LIVEKIT_API_KEY, settings.LIVEKIT_API_SECRET
    if not key or not secret:
        raise CallError("Calls are not configured on this server.", 503)
    return key, secret


# ── membership ──────────────────────────────────────────────────────────────────
def members_of(room: CallRoom) -> list:
    """Everyone who may join: the conversation members, or the project's client and provider."""
    if room.conversation_id:
        return list(room.conversation.members.all())
    if room.consultation_id:
        b = room.consultation
        return [b.client, b.expert.provider.owner_user]
    if room.interview_id:
        i = room.interview
        return [i.client, i.provider.owner_user]
    project = room.project
    people = [project.client_user]
    if project.provider_id and project.provider.owner_user_id:
        people.append(project.provider.owner_user)
    return [p for p in people if p is not None]


def is_member(user, room: CallRoom) -> bool:
    return any(m.pk == user.pk for m in members_of(room))


def get_room_for(user, room_uuid) -> CallRoom:
    """A room the user belongs to. Anyone else gets the same 404 as for a missing room."""
    require_enabled()
    room = (
        CallRoom.objects.select_related("conversation", "project__provider__owner_user")
        .filter(uuid=room_uuid)
        .first()
    )
    if room is None or not is_member(user, room):
        raise CallError("Call not found.", 404)
    return room


# ── rooms ───────────────────────────────────────────────────────────────────────
@transaction.atomic
def open_room(
    user,
    *,
    conversation_id: str = "",
    project_id: str = "",
    consultation_ref: str = "",
    interview_id: str = "",
) -> CallRoom:
    """Start a call for a conversation, a project, a paid consultation or a confirmed interview
    the user belongs to. One open room per context: asking again returns the room that is open."""
    require_enabled()
    if sum(bool(x) for x in (conversation_id, project_id, consultation_ref, interview_id)) != 1:
        raise CallError("Send one of conversationId, projectId, consultationRef or interviewId.")
    if consultation_ref:
        from django.db.models import Q

        from apps.buying.models import BookingStatus, ConsultationBooking

        ctx = ConsultationBooking.objects.filter(
            Q(client=user) | Q(expert__provider__owner_user=user),
            reference=consultation_ref,
            status=BookingStatus.CONFIRMED,
        ).first()
        lookup = {"consultation": ctx}
    elif interview_id:
        from django.core.exceptions import ValidationError as DjangoValidationError
        from django.db.models import Q

        from apps.engagement.models import InterviewSchedule, InterviewStatus

        try:
            ctx = InterviewSchedule.objects.filter(
                Q(client=user) | Q(provider__owner_user=user),
                uuid=interview_id,
                status=InterviewStatus.CONFIRMED,
            ).first()
        except (ValueError, DjangoValidationError):
            ctx = None
        lookup = {"interview": ctx}
    elif conversation_id:
        from apps.platform.models import Conversation

        ctx = Conversation.objects.filter(uuid=conversation_id, members=user).first()
        lookup = {"conversation": ctx}
    else:
        from apps.engagement.models import Project
        from apps.files.services import models_q_party

        ctx = Project.objects.filter(uuid=project_id).filter(models_q_party(user)).first()
        lookup = {"project": ctx}
    if ctx is None:
        raise CallError("Not found.", 404)
    existing = CallRoom.objects.filter(status="open", **lookup).first()
    if existing is not None:
        return existing
    room = CallRoom.objects.create(
        created_by=user, livekit_room=f"usam-{secrets.token_hex(12)}", **lookup
    )
    audit.record(
        "call.room_opened", resource_type="call_room", resource_id=str(room.uuid), actor=user
    )
    return room


# ── tokens ──────────────────────────────────────────────────────────────────────
def join_token(user, room: CallRoom) -> dict:
    """A short-lived LiveKit access token for one member of an open room."""
    key, secret = _keys()
    if room.status != "open":
        raise CallError("This call has ended.", 409)
    now = int(time.time())
    ttl = settings.CALL_TOKEN_TTL_SECONDS
    claims = {
        "iss": key,
        "sub": str(user.uuid),
        "name": (user.get_full_name() or user.email or "")[:80],
        "nbf": now,
        "exp": now + ttl,
        "video": {
            "room": room.livekit_room,
            "roomJoin": True,
            "canPublish": True,
            "canSubscribe": True,
            "canPublishData": True,
        },
    }
    token = jwt.encode(claims, secret, algorithm="HS256")
    return {
        "token": token,
        "url": settings.LIVEKIT_URL,
        "room": room.livekit_room,
        "expiresIn": ttl,
    }


def _server_token(grant: dict) -> str:
    key, secret = _keys()
    now = int(time.time())
    claims = {"iss": key, "nbf": now, "exp": now + 60, "video": grant}
    return jwt.encode(claims, secret, algorithm="HS256")


# ── consent and recording ───────────────────────────────────────────────────────
def everyone_agreed(room: CallRoom) -> bool:
    members = members_of(room)
    yes = set(room.consents.filter(recording=True).values_list("user_id", flat=True))
    return bool(members) and all(m.pk in yes for m in members)


@transaction.atomic
def set_consent(user, room: CallRoom, recording: bool) -> dict:
    CallConsent.objects.update_or_create(room=room, user=user, defaults={"recording": recording})
    audit.record(
        "call.recording_consent",
        resource_type="call_room",
        resource_id=str(room.uuid),
        actor=user,
        after={"recording": recording},
    )
    if not recording and room.recording_state == "recording":
        _stop_egress(room)  # one "no" ends the recording at once
    return state(room)


def _egress(method: str, body: dict) -> dict:
    base = settings.LIVEKIT_API_URL.rstrip("/")
    if not base:
        raise CallError("Calls are not configured on this server.", 503)
    try:
        resp = httpx.post(
            f"{base}/twirp/livekit.Egress/{method}",
            json=body,
            headers={"Authorization": f"Bearer {_server_token({'roomRecord': True})}"},
            timeout=10,
        )
    except httpx.HTTPError as exc:
        raise CallError("The call server did not answer.", 502) from exc
    if resp.status_code >= 400:
        raise CallError("The call server refused the request.", 502)
    return resp.json()


def start_recording(user, room: CallRoom) -> dict:
    """Start Egress. Only when every member has agreed, and only while the call is open."""
    if room.status != "open":
        raise CallError("This call has ended.", 409)
    if room.recording_state == "recording":
        return state(room)
    if not everyone_agreed(room):
        raise CallError("Recording needs every member to agree first.", 409)
    if not (settings.CALL_RECORDING_BUCKET and settings.CALL_RECORDING_ACCESS_KEY):
        raise CallError("Recording is not configured on this server.", 503)
    data = _egress(
        "StartRoomCompositeEgress",
        {
            "room_name": room.livekit_room,
            "layout": "speaker",
            "audio_only": True,  # a transcript needs the voice only; smaller and less intrusive
            "file_outputs": [
                {
                    "filepath": f"calls/{room.uuid}.ogg",
                    "s3": {
                        "access_key": settings.CALL_RECORDING_ACCESS_KEY,
                        "secret": settings.CALL_RECORDING_SECRET,
                        "region": settings.CALL_RECORDING_REGION,
                        "bucket": settings.CALL_RECORDING_BUCKET,
                    },
                }
            ],
        },
    )
    room.egress_id = str(data.get("egress_id") or data.get("egressId") or "")[:120]
    room.recording_state = "recording"
    room.save(update_fields=["egress_id", "recording_state", "updated_at"])
    audit.record(
        "call.recording_started", resource_type="call_room", resource_id=str(room.uuid), actor=user
    )
    return state(room)


def _stop_egress(room: CallRoom) -> None:
    if room.egress_id:
        try:
            _egress("StopEgress", {"egress_id": room.egress_id})
        except CallError:
            logger.warning("could not stop egress for room %s", room.pk)
    room.recording_state = "stopped"
    room.save(update_fields=["recording_state", "updated_at"])


# ── ending and metering ─────────────────────────────────────────────────────────
def billable_minutes(started, ended) -> int:
    """Whole minutes from the first join to the end, rounded up, capped. 0 if nobody joined."""
    if started is None or ended is None or ended <= started:
        return 0
    minutes = math.ceil((ended - started).total_seconds() / 60)
    return min(minutes, settings.CALL_MAX_MINUTES)


@transaction.atomic
def end_room(room: CallRoom, *, by=None, at=None) -> CallRoom:
    """Close a room once. The first end wins: a later webhook or click changes nothing."""
    room = CallRoom.objects.select_for_update().get(pk=room.pk)
    if room.status == "ended":
        return room
    room.ended_at = at or timezone.now()
    room.status = "ended"
    room.billable_minutes = billable_minutes(room.started_at, room.ended_at)
    if room.recording_state == "recording":
        _stop_egress(room)
    room.save(update_fields=["status", "ended_at", "billable_minutes", "updated_at"])
    emit(
        "call.ended",
        "call_room",
        str(room.uuid),
        {"room_id": str(room.uuid), "billable_minutes": room.billable_minutes},
    )
    audit.record(
        "call.ended",
        resource_type="call_room",
        resource_id=str(room.uuid),
        actor=by,
        after={"billable_minutes": room.billable_minutes},
    )
    return room


# ── webhook ─────────────────────────────────────────────────────────────────────
def verify_webhook(authorization: str, raw_body: bytes) -> bool:
    """The header is a JWT signed with our API secret. Its `sha256` claim is the base64 digest
    of the body, so a valid signature on the wrong body is refused."""
    key, secret = settings.LIVEKIT_API_KEY, settings.LIVEKIT_API_SECRET
    if not key or not secret or not authorization:
        return False
    try:
        claims = jwt.decode(
            authorization,
            secret,
            algorithms=["HS256"],
            issuer=key,
            options={"require": ["iss", "exp"], "verify_aud": False},
        )
    except jwt.PyJWTError:
        return False
    digest = base64.b64encode(hashlib.sha256(raw_body).digest()).decode()
    return secrets.compare_digest(str(claims.get("sha256", "")), digest)


@transaction.atomic
def handle_webhook(event: dict) -> str:
    """Apply one LiveKit event. Unknown rooms and events are ignored, never an error."""
    kind = event.get("event", "")
    name = (event.get("room") or {}).get("name", "")
    if kind == "egress_ended":
        name = (event.get("egressInfo") or {}).get("roomName", name)
    room = CallRoom.objects.select_for_update().filter(livekit_room=name).first()
    if room is None:
        return "ignored"
    if kind == "participant_joined" and room.started_at is None:
        room.started_at = timezone.now()
        room.save(update_fields=["started_at", "updated_at"])
        return "started"
    if kind == "room_finished":
        end_room(room)
        return "ended"
    if kind == "egress_ended":
        info = event.get("egressInfo") or {}
        files = info.get("fileResults") or info.get("file_results") or []
        status = str(info.get("status", ""))
        if status.endswith("COMPLETE") and files:
            room.recording_key = str(files[0].get("filename", ""))[:255]
            room.recording_state = "ready"
            room.save(update_fields=["recording_key", "recording_state", "updated_at"])
            emit("call.recording_ready", "call_room", str(room.uuid), {"room_id": str(room.uuid)})
            return "recording_ready"
        room.recording_state = "failed"
        room.save(update_fields=["recording_state", "updated_at"])
        return "recording_failed"
    return "ignored"


# ── recap ───────────────────────────────────────────────────────────────────────
def get_transcriber():
    """The configured transcription provider, or None. None is the default: this repo ships no
    provider, because choosing one (and its data processing terms) is the owner's decision."""
    return None


def run_recap(room: CallRoom) -> str:
    """After a recording is ready: transcribe, then build the recap. Without a provider the room
    waits with recap_status `needs_transcript`; `submit_transcript` completes it later."""
    transcribe = get_transcriber()
    if transcribe is None:
        room.recap_status = "needs_transcript"
        room.save(update_fields=["recap_status", "updated_at"])
        return room.recap_status
    return submit_transcript(room, transcribe(room))


def submit_transcript(room: CallRoom, text: str) -> str:
    """Build and store the recap, then tell the members. The transcript itself is not kept."""
    from . import recap as recap_mod

    room.recap = recap_mod.build(text)
    room.recap_status = "ready"
    room.save(update_fields=["recap", "recap_status", "updated_at"])
    _notify_recap(room)
    return room.recap_status


def _notify_recap(room: CallRoom) -> None:
    from apps.engagement.access import notify_both

    for member in members_of(room):
        notify_both(
            member,
            "call.recap_ready",
            room.uuid,
            ("Call recap is ready", "Decisions and action items from your call are ready to read."),
            ("ملخص المكالمة جاهز", "قرارات المكالمة والمهام المطلوبة جاهزة للقراءة."),
        )


# ── shape ───────────────────────────────────────────────────────────────────────
def state(room: CallRoom) -> dict:
    room.refresh_from_db()
    members = members_of(room)
    yes = set(room.consents.filter(recording=True).values_list("user_id", flat=True))
    return {
        "id": str(room.uuid),
        "status": room.status,
        "recording": room.recording_state,
        "consent": {"agreed": sum(1 for m in members if m.pk in yes), "of": len(members)},
        "billableMinutes": room.billable_minutes,
        "recapStatus": room.recap_status,
        "recap": room.recap if room.recap_status == "ready" else None,
    }


def project_calls(project, limit: int = 10) -> list[dict]:
    """What the project workspace shows: recent calls and their recaps."""
    return [
        {
            "id": str(r.uuid),
            "endedAt": r.ended_at.isoformat() if r.ended_at else None,
            "billableMinutes": r.billable_minutes,
            "recapStatus": r.recap_status,
            "recap": r.recap if r.recap_status == "ready" else None,
        }
        for r in project.call_rooms.order_by("-created_at")[:limit]
    ]
