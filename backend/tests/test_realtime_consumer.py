"""Spec 07 tasks 1, 2: WebSocket auth on the first message, membership, push engine."""

import time

import pytest
from asgiref.sync import async_to_sync, sync_to_async
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from apps.platform import messaging
from apps.platform.models import Conversation
from apps.realtime.consumers import CLOSE_UNAUTHENTICATED
from config.asgi import application
from tests.factories import UserFactory

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


def token(user):
    return str(RefreshToken.for_user(user).access_token)


def convo(*members):
    c = Conversation.objects.create(title="Room")
    c.members.set(members)
    return c


async def atoken(user):
    return await sync_to_async(token)(user)


async def connect(user=None, auth=True):
    comm = WebsocketCommunicator(application, "/ws/", headers=[(b"origin", b"http://localhost")])
    ok, _ = await comm.connect()
    assert ok
    if user is not None and auth:
        await comm.send_json_to({"type": "auth", "token": await atoken(user)})
        assert (await comm.receive_json_from())["type"] == "auth.ok"
    return comm


def run(coro):
    return async_to_sync(coro)()


def test_no_frame_works_before_auth_and_a_bad_token_closes():
    async def go():
        comm = await connect()
        await comm.send_json_to({"type": "subscribe", "conversation_id": "x"})
        out = await comm.receive_output()
        assert out == {"type": "websocket.close", "code": CLOSE_UNAUTHENTICATED}
        bad = await connect()
        await bad.send_json_to({"type": "auth", "token": "not-a-jwt"})
        assert (await bad.receive_output())["code"] == CLOSE_UNAUTHENTICATED

    run(go)


def test_token_in_the_url_is_not_accepted_as_auth():
    user = UserFactory()

    async def go():
        comm = WebsocketCommunicator(
            application,
            f"/ws/?token={await atoken(user)}",
            headers=[(b"origin", b"http://localhost")],
        )
        await comm.connect()
        await comm.send_json_to({"type": "ping"})
        assert (await comm.receive_output())["code"] == CLOSE_UNAUTHENTICATED

    run(go)


def test_inactive_user_and_wrong_origin_are_refused():
    user = UserFactory(is_active=False)

    async def go():
        comm = await connect()
        await comm.send_json_to({"type": "auth", "token": await atoken(user)})
        assert (await comm.receive_output())["code"] == CLOSE_UNAUTHENTICATED
        evil = WebsocketCommunicator(
            application, "/ws/", headers=[(b"origin", b"http://evil.test")]
        )
        ok, _ = await evil.connect()
        assert ok is False

    run(go)


def test_auth_timeout_closes_an_idle_socket(settings):
    settings.REALTIME_AUTH_TIMEOUT_S = 0.05

    async def go():
        comm = await connect()
        assert (await comm.receive_output(timeout=2))["code"] == CLOSE_UNAUTHENTICATED

    run(go)


def test_subscribe_needs_membership_and_answers_the_same_for_unknown_ids():
    a, outsider = UserFactory(), UserFactory()
    c = convo(a)

    async def go():
        comm = await connect(outsider)
        for conv in (str(c.uuid), "3b7e1b9e-7e0c-4a4e-8d5e-000000000000"):
            await comm.send_json_to({"type": "subscribe", "conversation_id": conv})
            msg = await comm.receive_json_from()
            assert msg["type"] == "error" and msg["code"] == "not_found"
        await comm.send_json_to({"type": "subscribe", "conversation_id": "nope"})
        assert (await comm.receive_json_from())["code"] == "bad_conversation"
        await comm.disconnect()

    run(go)


def test_new_message_reaches_the_other_member_and_the_badge_the_sender_does_not_get_it():
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)

    async def go():
        ca, cb = await connect(a), await connect(b)
        for comm in (ca, cb):
            await comm.send_json_to({"type": "subscribe", "conversation_id": str(c.uuid)})
        # drain: subscribed + presence events
        seen_b = []
        while len(seen_b) < 2:
            seen_b.append((await cb.receive_json_from())["type"])

        # Celery runs eagerly in tests: on commit the outbox event reaches realtime.push.
        await sync_to_async(messaging.post)(c, a, "hello there")
        got = {}
        for _ in range(4):
            if await cb.receive_nothing(0.5):
                break
            m = await cb.receive_json_from()
            got[m["type"]] = m
        assert got["message.new"]["message"]["body"] == "hello there"
        assert got["message.new"]["message"]["seq"] == 1
        assert got["unread"] == {"type": "unread", "conversation_id": str(c.uuid), "delta": 1}
        # the sender sees the message event (own tab) but no unread bump
        types_a = []
        while not await ca.receive_nothing(0.3):
            types_a.append((await ca.receive_json_from())["type"])
        assert "message.new" in types_a and "unread" not in types_a
        await ca.disconnect()
        await cb.disconnect()

    run(go)


def test_removed_member_stops_receiving_events():
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)

    async def go():
        cb = await connect(b)
        await cb.send_json_to({"type": "subscribe", "conversation_id": str(c.uuid)})
        await cb.receive_json_from()  # subscribed
        await cb.receive_json_from()  # own presence
        await sync_to_async(c.members.remove)(b)
        from apps.realtime.services import push_conversation

        await sync_to_async(push_conversation)(c.uuid, {"type": "message.new", "message": {}})
        assert await cb.receive_nothing(0.4)
        await cb.disconnect()

    run(go)


def test_typing_is_relayed_to_others_and_needs_a_subscription():
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)

    async def go():
        ca, cb = await connect(a), await connect(b)
        await ca.send_json_to({"type": "typing", "conversation_id": str(c.uuid), "typing": True})
        assert (await ca.receive_json_from())["code"] == "not_found"  # not subscribed yet
        for comm in (ca, cb):
            await comm.send_json_to({"type": "subscribe", "conversation_id": str(c.uuid)})
        await ca.send_json_to({"type": "typing", "conversation_id": str(c.uuid), "typing": True})
        types = []
        while not await cb.receive_nothing(0.4):
            types.append(await cb.receive_json_from())
        typing = [m for m in types if m["type"] == "typing"]
        assert typing and typing[0]["user_id"] == str(a.uuid) and typing[0]["typing"] is True
        await ca.disconnect()
        await cb.disconnect()

    run(go)


def test_read_receipt_marks_messages_and_notifies_the_sender():
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    last = messaging.post(c, a, "read me")

    async def go():
        cb = await connect(b)
        await cb.send_json_to({"type": "subscribe", "conversation_id": str(c.uuid)})
        await cb.receive_json_from()
        await cb.send_json_to(
            {"type": "read", "conversation_id": str(c.uuid), "message_id": last["id"]}
        )
        seen = []
        while not await cb.receive_nothing(0.4):
            seen.append(await cb.receive_json_from())
        assert {"type": "read.ok", "conversation_id": str(c.uuid), "count": 1} in seen
        await cb.disconnect()

    run(go)
    from apps.core.models import OutboxEvent

    assert OutboxEvent.objects.filter(event_type="message.read").count() == 1


def test_expired_token_stops_delivery_until_a_fresh_auth():
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)

    async def go():
        from apps.realtime.services import push_group, user_group

        comm = await connect(a)
        await comm.send_json_to({"type": "subscribe", "conversation_id": str(c.uuid)})
        await comm.receive_json_from()  # subscribed
        await comm.receive_json_from()  # own presence
        real = time.time
        try:
            time.time = lambda: real() + 3600  # the 15-minute access token is now stale
            await sync_to_async(push_group)(user_group(a), {"type": "notification"})
            assert (await comm.receive_json_from())["type"] == "auth.expired"
        finally:
            time.time = real
        await comm.send_json_to({"type": "auth", "token": await atoken(a)})
        assert (await comm.receive_json_from())["type"] == "auth.ok"
        await sync_to_async(push_group)(user_group(a), {"type": "notification"})
        assert (await comm.receive_json_from())["type"] == "notification"
        await comm.disconnect()

    run(go)


def test_flood_and_oversize_frames_close_the_socket():
    a = UserFactory()

    async def go():
        comm = await connect(a)
        await comm.send_to(text_data="x" * 9000)
        assert (await comm.receive_output())["code"] == 1009
        comm2 = await connect(a)
        for _ in range(70):
            await comm2.send_json_to({"type": "ping"})
        codes = []
        while not await comm2.receive_nothing(0.2):
            out = await comm2.receive_output()
            codes.append(out.get("code"))
        assert 4429 in codes

    run(go)


def test_bad_json_is_an_error_not_a_crash():
    a = UserFactory()

    async def go():
        comm = await connect(a)
        await comm.send_to(text_data="{not json")
        assert (await comm.receive_json_from())["code"] == "bad_frame"
        await comm.send_json_to([1, 2])
        assert (await comm.receive_json_from())["code"] == "bad_frame"
        await comm.send_json_to({"type": "bogus"})
        assert (await comm.receive_json_from())["code"] == "unknown_type"
        await comm.disconnect()

    run(go)
