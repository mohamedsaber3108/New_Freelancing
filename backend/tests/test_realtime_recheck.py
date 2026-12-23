"""Spec 07 task 12 finding: one membership query per delivery was the first bottleneck of the
local load run. REALTIME_MEMBER_RECHECK_S trades a short stale window for far fewer queries."""

import pytest
from asgiref.sync import sync_to_async

from apps.realtime import services
from apps.realtime.services import push_conversation
from tests.factories import UserFactory
from tests.test_realtime_consumer import connect, convo, run

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


async def _subscribe(user, conv):
    comm = await connect(user)
    await comm.send_json_to({"type": "subscribe", "conversation_id": str(conv.uuid)})
    await comm.receive_json_from()  # subscribed
    await comm.receive_json_from()  # own presence
    return comm


def _count_checks(monkeypatch):
    calls = []
    real = services.is_member

    def counted(user, conv):
        calls.append(conv)
        return real(user, conv)

    monkeypatch.setattr(services, "is_member", counted)
    return calls


def test_default_asks_the_database_for_every_delivery(settings, monkeypatch):
    settings.REALTIME_MEMBER_RECHECK_S = 0
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    calls = _count_checks(monkeypatch)

    async def go():
        cb = await _subscribe(b, c)
        before = len(calls)
        for _ in range(5):
            await sync_to_async(push_conversation)(c.uuid, {"type": "message.new", "message": {}})
            await cb.receive_json_from()
        assert len(calls) - before == 5
        await cb.disconnect()

    run(go)


def test_a_recheck_window_asks_once_then_trusts_the_answer(settings, monkeypatch):
    settings.REALTIME_MEMBER_RECHECK_S = 60
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    calls = _count_checks(monkeypatch)

    async def go():
        cb = await _subscribe(b, c)
        before = len(calls)
        for _ in range(5):
            await sync_to_async(push_conversation)(c.uuid, {"type": "message.new", "message": {}})
            await cb.receive_json_from()
        # subscribe and the presence delivery asked once each; five more deliveries asked nobody
        assert before == 1 and len(calls) == before + 1
        await cb.disconnect()

    run(go)


def test_with_a_window_a_removed_member_keeps_receiving_until_it_ends(settings):
    """The documented cost of the window. With 0 the same removal stops at once (see
    test_removed_member_stops_receiving_events)."""
    settings.REALTIME_MEMBER_RECHECK_S = 60
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)

    async def go():
        cb = await _subscribe(b, c)
        await sync_to_async(push_conversation)(c.uuid, {"type": "message.new", "message": {}})
        await cb.receive_json_from()  # confirmed once, now trusted
        await sync_to_async(c.members.remove)(b)
        await sync_to_async(push_conversation)(c.uuid, {"type": "message.new", "message": {}})
        assert (await cb.receive_json_from())["type"] == "message.new"
        await cb.disconnect()

    run(go)


def test_a_window_still_refuses_someone_who_was_never_a_member(settings):
    settings.REALTIME_MEMBER_RECHECK_S = 60
    a, b, outsider = UserFactory(), UserFactory(), UserFactory()
    c = convo(a, b)

    async def go():
        co = await connect(outsider)
        await co.send_json_to({"type": "subscribe", "conversation_id": str(c.uuid)})
        assert (await co.receive_json_from())["code"] == "not_found"
        await sync_to_async(push_conversation)(c.uuid, {"type": "message.new", "message": {}})
        assert await co.receive_nothing(0.4)
        await co.disconnect()

    run(go)
