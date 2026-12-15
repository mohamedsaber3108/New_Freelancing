"""Spec 07 gap closing: WhatsApp Cloud API send, Uppy-facing upload endpoints, calls (LiveKit
rooms, tokens, consent, recording, webhook, metering, recap)."""

from __future__ import annotations

import base64
import hashlib
import json
import time
import uuid
from datetime import timedelta

import jwt
import pytest
from django.utils import timezone

from apps.core.models import OutboxEvent
from apps.engine import runner
from apps.files import storage
from apps.files.models import StoredFile, UploadStatus
from apps.platform import whatsapp
from apps.platform.models import Conversation, NotificationPreference, PlatformNotification
from apps.realtime import calls, recap
from apps.realtime.models import CallRoom
from tests.factories import UserFactory
from tests.payments_helpers import auth, make_project, make_provider

pytestmark = pytest.mark.django_db

SECRET = "x" * 40


# ── WhatsApp (task 8) ───────────────────────────────────────────────────────
class FakePost:
    def __init__(self, status=200):
        self.status, self.calls = status, []

    def __call__(self, url, **kw):
        self.calls.append((url, kw))

        class R:
            status_code = self.status

        return R()


def _notification(user, type="payment.received"):
    return PlatformNotification.objects.create(
        user=user, type=type, entity="e1", category="payments", title="Payment received"
    )


@pytest.fixture
def wa_on(settings):
    settings.WHATSAPP_ENABLED = True
    settings.WHATSAPP_ACCESS_TOKEN = "tok_fake"
    settings.WHATSAPP_PHONE_NUMBER_ID = "1234"


def test_whatsapp_sends_the_approved_template_in_the_users_language(wa_on, monkeypatch):
    fake = FakePost()
    monkeypatch.setattr(whatsapp.httpx, "post", fake)
    user = UserFactory(locale="ar")
    NotificationPreference.objects.create(user=user, whatsapp_number="+201001234567")
    status, _ = whatsapp.send(user, _notification(user))
    url, kw = fake.calls[0]
    assert status == "sent" and url.endswith("/v21.0/1234/messages")
    assert kw["headers"]["Authorization"] == "Bearer tok_fake"
    body = kw["json"]
    assert body["to"] == "201001234567" and body["type"] == "template"
    assert body["template"]["name"] == "usam_payment_received"
    assert body["template"]["language"]["code"] == "ar"
    assert body["template"]["components"][0]["parameters"][0]["text"] == "Payment received"


@pytest.mark.parametrize("number", ["", "01001234567", "+0123", "+20 100 123"])
def test_whatsapp_skips_a_missing_or_invalid_number_without_a_call(wa_on, monkeypatch, number):
    fake = FakePost()
    monkeypatch.setattr(whatsapp.httpx, "post", fake)
    user = UserFactory()
    NotificationPreference.objects.create(user=user, whatsapp_number=number)
    status, detail = whatsapp.send(user, _notification(user))
    assert status == "skipped" and "number" in detail and not fake.calls


def test_whatsapp_without_keys_or_for_other_events_does_nothing(settings, monkeypatch):
    fake = FakePost()
    monkeypatch.setattr(whatsapp.httpx, "post", fake)
    user = UserFactory()
    NotificationPreference.objects.create(user=user, whatsapp_number="+201001234567")
    settings.WHATSAPP_ENABLED = True
    settings.WHATSAPP_ACCESS_TOKEN = ""
    assert whatsapp.send(user, _notification(user))[0] == "skipped"
    settings.WHATSAPP_ACCESS_TOKEN, settings.WHATSAPP_PHONE_NUMBER_ID = "t", "1"
    assert whatsapp.send(user, _notification(user, "message.new"))[0] == "skipped"
    assert not fake.calls


def test_whatsapp_refusal_is_failed_and_a_server_error_is_retried(wa_on, monkeypatch):
    user = UserFactory()
    NotificationPreference.objects.create(user=user, whatsapp_number="+201001234567")
    n = _notification(user)
    monkeypatch.setattr(whatsapp.httpx, "post", FakePost(400))
    assert whatsapp.send(user, n)[0] == "failed"
    monkeypatch.setattr(whatsapp.httpx, "post", FakePost(503))
    with pytest.raises(whatsapp.WhatsAppRetry):
        whatsapp.send(user, n)
    monkeypatch.setattr(whatsapp.httpx, "post", FakePost(429))
    with pytest.raises(whatsapp.WhatsAppRetry):
        whatsapp.send(user, n)


def test_whatsapp_number_is_saved_through_preferences_and_validated():
    user = UserFactory()
    c = auth(user)
    ok = c.post(
        "/api/v1/platform/notification-preferences",
        {"whatsappNumber": "+201001234567"},
        format="json",
    )
    assert ok.status_code == 200
    assert NotificationPreference.objects.get(user=user).whatsapp_number == "+201001234567"
    bad = c.post(
        "/api/v1/platform/notification-preferences", {"whatsappNumber": "0100"}, format="json"
    )
    assert bad.status_code == 400


# ── Uppy-facing upload endpoints (task 10) ──────────────────────────────────
class FakeS3:
    def __init__(self):
        self.calls = []

    def create_multipart_upload(self, **kw):
        return {"UploadId": "up-1"}

    def generate_presigned_url(self, op, Params, ExpiresIn):
        self.calls.append((op, Params))
        return f"https://s3.test/{Params['Key']}?n={Params.get('PartNumber', '')}"

    def list_parts(self, **kw):
        self.calls.append(("list", kw))
        if kw["PartNumberMarker"] == 0:
            return {
                "Parts": [{"PartNumber": 1, "ETag": '"a"', "Size": 5}],
                "IsTruncated": True,
                "NextPartNumberMarker": 1,
            }
        return {"Parts": [{"PartNumber": 2, "ETag": '"b"', "Size": 3}], "IsTruncated": False}

    def abort_multipart_upload(self, **kw):
        self.calls.append(("abort", kw))


@pytest.fixture
def s3(settings, monkeypatch):
    settings.FILES_BACKEND, settings.FILES_S3_BUCKET = "s3", "usam-test"
    fake = FakeS3()
    monkeypatch.setattr(storage, "_s3", lambda: fake)
    return fake


def _start(user, size=40 * 1024 * 1024):
    r = auth(user).post(
        "/api/v1/files/uploads",
        {"name": "big.pdf", "size": size, "mime": "application/pdf", "scope": "document"},
        format="json",
    )
    return r.json()["data"]["id"]


def test_uppy_can_sign_one_part_list_parts_and_abort(s3):
    user = UserFactory()
    fid = _start(user)
    signed = auth(user).post(
        f"/api/v1/files/uploads/{fid}/parts/sign", {"number": 3}, format="json"
    )
    assert signed.status_code == 200
    data = signed.json()["data"]
    assert data["number"] == 3 and data["url"].endswith("?n=3")
    listed = auth(user).get(f"/api/v1/files/uploads/{fid}/parts").json()["data"]["parts"]
    assert [p["number"] for p in listed] == [1, 2] and listed[0]["etag"] == '"a"'  # two pages
    gone = auth(user).post(f"/api/v1/files/uploads/{fid}/abort")
    assert gone.status_code == 204 and any(c[0] == "abort" for c in s3.calls)
    assert StoredFile.objects.get(uuid=fid).status == UploadStatus.ABORTED
    assert auth(user).post(f"/api/v1/files/uploads/{fid}/abort").status_code == 204  # twice is fine
    assert (
        auth(user).post(f"/api/v1/files/uploads/{fid}/parts/sign", {"number": 1}, format="json")
    ).status_code == 409


def test_part_endpoints_are_owner_only_and_validate_the_number(s3):
    user = UserFactory()
    fid = _start(user)
    stranger = auth(UserFactory())
    assert (
        stranger.post(
            f"/api/v1/files/uploads/{fid}/parts/sign", {"number": 1}, format="json"
        ).status_code
        == 404
    )
    assert stranger.get(f"/api/v1/files/uploads/{fid}/parts").status_code == 404
    assert stranger.post(f"/api/v1/files/uploads/{fid}/abort").status_code == 404
    for bad in (0, 10_001, "2", True, None):
        r = auth(user).post(
            f"/api/v1/files/uploads/{fid}/parts/sign", {"number": bad}, format="json"
        )
        assert r.status_code == 400, bad


def test_a_local_upload_has_no_parts_but_can_be_aborted(settings):
    settings.FILES_BACKEND = "local"
    user = UserFactory()
    fid = _start(user, size=1024)
    assert auth(user).get(f"/api/v1/files/uploads/{fid}/parts").status_code == 409
    assert auth(user).post(f"/api/v1/files/uploads/{fid}/abort").status_code == 204
    assert StoredFile.objects.get(uuid=fid).status == UploadStatus.ABORTED


# ── Calls (task 11) ─────────────────────────────────────────────────────────
@pytest.fixture
def lk(settings):
    settings.CALLS_ENABLED = True
    settings.LIVEKIT_URL = "wss://lk.test"
    settings.LIVEKIT_API_URL = "https://lk.test"
    settings.LIVEKIT_API_KEY = "APIkey"
    settings.LIVEKIT_API_SECRET = SECRET
    settings.CALL_RECORDING_BUCKET = "rec-bucket"
    settings.CALL_RECORDING_ACCESS_KEY = "ak"
    settings.CALL_RECORDING_SECRET = "sk"


def _conversation(*users):
    c = Conversation.objects.create(title="Chat")
    c.members.set(users)
    return c


def _open(user, conversation):
    r = auth(user).post(
        "/api/v1/calls/rooms", {"conversationId": str(conversation.uuid)}, format="json"
    )
    return r


def test_calls_are_off_by_default(settings):
    settings.CALLS_ENABLED = False
    a, b = UserFactory(), UserFactory()
    assert _open(a, _conversation(a, b)).status_code == 404


def test_only_members_open_a_room_and_a_second_ask_reuses_it(lk):
    a, b, outsider = UserFactory(), UserFactory(), UserFactory()
    conv = _conversation(a, b)
    assert _open(outsider, conv).status_code == 404
    first = _open(a, conv).json()["data"]["id"]
    assert _open(b, conv).json()["data"]["id"] == first
    assert CallRoom.objects.count() == 1
    assert auth(a).post("/api/v1/calls/rooms", {}, format="json").status_code == 400
    both = {"conversationId": str(conv.uuid), "projectId": "x"}
    assert auth(a).post("/api/v1/calls/rooms", both, format="json").status_code == 400


def test_token_is_a_signed_short_lived_livekit_grant_for_members_only(lk):
    a, b, outsider = UserFactory(), UserFactory(), UserFactory()
    room_id = _open(a, _conversation(a, b)).json()["data"]["id"]
    r = auth(b).post(f"/api/v1/calls/rooms/{room_id}/token")
    assert r.status_code == 200
    out = r.json()["data"]
    claims = jwt.decode(out["token"], SECRET, algorithms=["HS256"])
    room = CallRoom.objects.get(uuid=room_id)
    assert claims["iss"] == "APIkey" and claims["sub"] == str(b.uuid)
    assert claims["video"]["room"] == room.livekit_room and claims["video"]["roomJoin"] is True
    assert claims["exp"] - claims["nbf"] == 600 and out["url"] == "wss://lk.test"
    assert not claims["video"].get("roomRecord") and not claims["video"].get("roomAdmin")
    assert auth(outsider).post(f"/api/v1/calls/rooms/{room_id}/token").status_code == 404


def test_no_token_without_keys_or_after_the_call_ended(lk, settings):
    a, b = UserFactory(), UserFactory()
    room_id = _open(a, _conversation(a, b)).json()["data"]["id"]
    settings.LIVEKIT_API_SECRET = ""
    assert auth(a).post(f"/api/v1/calls/rooms/{room_id}/token").status_code == 503
    settings.LIVEKIT_API_SECRET = SECRET
    assert auth(a).post(f"/api/v1/calls/rooms/{room_id}/end").status_code == 200
    assert auth(a).post(f"/api/v1/calls/rooms/{room_id}/token").status_code == 409


def test_a_project_room_is_for_the_client_and_the_provider_only(lk):
    client = UserFactory()
    provider_user, provider = make_provider()
    project, _ = make_project(client, provider)
    body = {"projectId": str(project.uuid)}
    assert auth(client).post("/api/v1/calls/rooms", body, format="json").status_code == 201
    assert auth(provider_user).post("/api/v1/calls/rooms", body, format="json").status_code == 201
    assert auth(UserFactory()).post("/api/v1/calls/rooms", body, format="json").status_code == 404
    assert CallRoom.objects.count() == 1


class FakeEgress:
    def __init__(self):
        self.calls = []

    def __call__(self, url, **kw):
        self.calls.append((url, kw))

        class R:
            status_code = 200

            def json(self_inner):
                return {"egress_id": "EG_1"}

        return R()


def test_recording_needs_every_member_and_one_no_stops_it(lk, monkeypatch):
    fake = FakeEgress()
    monkeypatch.setattr(calls.httpx, "post", fake)
    a, b = UserFactory(), UserFactory()
    room_id = _open(a, _conversation(a, b)).json()["data"]["id"]
    start = f"/api/v1/calls/rooms/{room_id}/recording/start"
    assert (
        auth(a)
        .post(f"/api/v1/calls/rooms/{room_id}/consent", {"recording": "yes"}, format="json")
        .status_code
        == 400
    )
    s = auth(a).post(f"/api/v1/calls/rooms/{room_id}/consent", {"recording": True}, format="json")
    assert s.json()["data"]["consent"] == {"agreed": 1, "of": 2}
    assert auth(a).post(start).status_code == 409 and not fake.calls  # b has not agreed
    auth(b).post(f"/api/v1/calls/rooms/{room_id}/consent", {"recording": True}, format="json")
    ok = auth(a).post(start)
    assert ok.status_code == 200 and ok.json()["data"]["recording"] == "recording"
    url, kw = fake.calls[0]
    assert url.endswith("/twirp/livekit.Egress/StartRoomCompositeEgress")
    out = kw["json"]["file_outputs"][0]
    assert out["s3"]["bucket"] == "rec-bucket" and kw["json"]["audio_only"] is True
    grant = jwt.decode(kw["headers"]["Authorization"].split()[1], SECRET, algorithms=["HS256"])
    assert grant["video"] == {"roomRecord": True}
    out = auth(b).post(
        f"/api/v1/calls/rooms/{room_id}/consent", {"recording": False}, format="json"
    )
    assert out.json()["data"]["recording"] == "stopped"
    assert fake.calls[-1][0].endswith("/StopEgress")
    assert auth(a).post(start).status_code == 409  # b withdrew


def test_recording_is_refused_when_storage_is_not_configured(lk, settings):
    settings.CALL_RECORDING_BUCKET = ""
    a, b = UserFactory(), UserFactory()
    room_id = _open(a, _conversation(a, b)).json()["data"]["id"]
    for u in (a, b):
        auth(u).post(f"/api/v1/calls/rooms/{room_id}/consent", {"recording": True}, format="json")
    assert auth(a).post(f"/api/v1/calls/rooms/{room_id}/recording/start").status_code == 503


# ── webhook, metering, recap ────────────────────────────────────────────────
def _signed(body: dict, secret=SECRET, key="APIkey", digest=None):
    raw = json.dumps(body).encode()
    sha = digest or base64.b64encode(hashlib.sha256(raw).digest()).decode()
    token = jwt.encode(
        {"iss": key, "exp": int(time.time()) + 60, "sha256": sha}, secret, algorithm="HS256"
    )
    return raw, token


def _hook(client, body, **kw):
    raw, token = _signed(body, **kw)
    return client.generic(
        "POST", "/api/v1/calls/webhook", raw, content_type="application/webhook+json",
        HTTP_AUTHORIZATION=token,
    )  # fmt: skip


@pytest.fixture
def room(lk):
    a, b = UserFactory(), UserFactory()
    rid = _open(a, _conversation(a, b)).json()["data"]["id"]
    return CallRoom.objects.get(uuid=rid), a, b


def test_webhook_refuses_a_bad_signature_a_wrong_body_and_no_header(room):
    from rest_framework.test import APIClient

    r, _, _ = room
    body = {"event": "participant_joined", "room": {"name": r.livekit_room}}
    c = APIClient()
    assert _hook(c, body, secret="y" * 40).status_code == 401
    assert _hook(c, body, key="other").status_code == 401
    assert _hook(c, body, digest="AAAA").status_code == 401  # valid signature, other body
    assert (
        c.generic(
            "POST", "/api/v1/calls/webhook", b"{}", content_type="application/json"
        ).status_code
        == 401
    )
    r.refresh_from_db()
    assert r.started_at is None


def test_webhook_is_404_while_calls_are_off(room, settings):
    from rest_framework.test import APIClient

    r, _, _ = room
    settings.CALLS_ENABLED = False
    assert (
        _hook(APIClient(), {"event": "room_finished", "room": {"name": r.livekit_room}}).status_code
        == 404
    )


def test_metering_rounds_up_to_whole_minutes_caps_and_counts_once(room, settings):
    from rest_framework.test import APIClient

    r, a, _ = room
    c = APIClient()
    assert (
        _hook(c, {"event": "participant_joined", "room": {"name": r.livekit_room}}).json()["data"][
            "result"
        ]
        == "started"
    )
    r.refresh_from_db()
    first_join = r.started_at
    _hook(c, {"event": "participant_joined", "room": {"name": r.livekit_room}})  # a second person
    r.refresh_from_db()
    assert r.started_at == first_join  # the clock does not restart
    CallRoom.objects.filter(pk=r.pk).update(
        started_at=timezone.now() - timedelta(minutes=12, seconds=5)
    )
    assert (
        _hook(c, {"event": "room_finished", "room": {"name": r.livekit_room}}).json()["data"][
            "result"
        ]
        == "ended"
    )
    r.refresh_from_db()
    assert r.status == "ended" and r.billable_minutes == 13
    assert (
        OutboxEvent.objects.filter(event_type="call.ended", aggregate_id=str(r.uuid)).count() == 1
    )
    _hook(c, {"event": "room_finished", "room": {"name": r.livekit_room}})
    r.refresh_from_db()
    assert r.billable_minutes == 13
    assert OutboxEvent.objects.filter(event_type="call.ended").count() == 1


def test_billable_minutes_edges(settings):
    now = timezone.now()
    assert calls.billable_minutes(None, now) == 0
    assert calls.billable_minutes(now, now) == 0
    assert calls.billable_minutes(now, now + timedelta(seconds=1)) == 1
    assert calls.billable_minutes(now, now + timedelta(minutes=5)) == 5
    settings.CALL_MAX_MINUTES = 30
    assert calls.billable_minutes(now, now + timedelta(hours=5)) == 30


def test_a_finished_recording_raises_the_event_and_waits_for_a_transcript(room):
    from rest_framework.test import APIClient

    r, a, b = room
    ev = {
        "event": "egress_ended",
        "egressInfo": {
            "roomName": r.livekit_room,
            "status": "EGRESS_COMPLETE",
            "fileResults": [{"filename": f"calls/{r.uuid}.ogg"}],
        },
    }
    assert _hook(APIClient(), ev).json()["data"]["result"] == "recording_ready"
    r.refresh_from_db()
    assert r.recording_state == "ready" and r.recording_key.endswith(".ogg")
    assert OutboxEvent.objects.filter(event_type="call.recording_ready").exists()
    runner.execute(
        "calls.recap", {"event_id": str(uuid.uuid4()), "payload": {"room_id": str(r.uuid)}}
    )
    r.refresh_from_db()
    assert r.recap_status == "needs_transcript"  # no provider is configured by default
    failed = {
        "event": "egress_ended",
        "egressInfo": {"roomName": r.livekit_room, "status": "EGRESS_FAILED"},
    }
    _hook(APIClient(), failed)
    r.refresh_from_db()
    assert r.recording_state == "failed"


def test_submitting_a_transcript_stores_the_recap_notifies_both_and_shows_in_the_workspace(lk):
    client = UserFactory()
    provider_user, provider = make_provider()
    project, _ = make_project(client, provider)
    rid = (
        auth(client)
        .post("/api/v1/calls/rooms", {"projectId": str(project.uuid)}, format="json")
        .json()["data"]["id"]
    )
    r = CallRoom.objects.get(uuid=rid)
    text = (
        "Decision: ship the logo first\nAction: [provider] send drafts\nCan we move the deadline?"
    )
    calls.submit_transcript(r, text)
    state = auth(provider_user).get(f"/api/v1/calls/rooms/{rid}").json()["data"]
    assert state["recapStatus"] == "ready" and state["recap"]["decisions"] == [
        "ship the logo first"
    ]
    assert PlatformNotification.objects.filter(type="call.recap_ready").count() == 2
    assert auth(UserFactory()).get(f"/api/v1/calls/rooms/{rid}").status_code == 404
    shown = calls.project_calls(project)
    assert shown[0]["recap"]["open_questions"] == ["Can we move the deadline?"]


def test_the_transcript_is_not_kept(lk):
    a, b = UserFactory(), UserFactory()
    rid = _open(a, _conversation(a, b)).json()["data"]["id"]
    r = CallRoom.objects.get(uuid=rid)
    calls.submit_transcript(r, "Decision: secret plan alpha")
    r.refresh_from_db()
    assert "alpha" in json.dumps(r.recap)  # the decision is the recap
    assert not any(f.name == "transcript" for f in CallRoom._meta.get_fields())


def test_recap_reads_english_and_arabic_markers_and_invents_nothing():
    out = recap.build(
        "Hello there\nDecision: use the blue theme\n"
        "Action: [client] send the logo\nAction: write copy\n"
        "We need a price change for extra pages\nقررنا: نبدأ الأحد\nمهمة: إرسال الملفات\n"
        "هل نؤجل الموعد؟\n"
    )
    assert out["decisions"] == ["use the blue theme", ": نبدأ الأحد".lstrip(": ")]
    assert out["action_items"][0] == {"item": "send the logo", "owner": "client", "due": None}
    assert out["action_items"][1]["owner"] == "both"
    assert out["action_items"][2]["item"] == "إرسال الملفات"
    assert out["proposed_changes"] == [
        {"type": "price", "description": "We need a price change for extra pages"}
    ]
    assert out["open_questions"] == ["هل نؤجل الموعد؟"]
    assert set(out) == {
        "summary",
        "decisions",
        "action_items",
        "proposed_changes",
        "open_questions",
    }


def test_recap_of_nothing_is_empty_and_lists_are_capped():
    empty = recap.build("")
    assert empty["decisions"] == [] and empty["summary"] == ""
    many = recap.build("\n".join(f"Decision: d{i}" for i in range(30)))
    assert len(many["decisions"]) == 10


def test_calls_flag_is_listed_for_the_admin_screen(settings):
    from apps.core.flags import FLAGS

    assert any(f.setting == "CALLS_ENABLED" and f.kind == "env" for f in FLAGS)
