"""Spec 07 task 12: presence no longer costs N squared deliveries on subscribe."""

from __future__ import annotations

import pytest
from django.core.cache import cache

from apps.realtime import services
from tests.factories import UserFactory
from tests.test_realtime_consumer import connect, convo, run

# The consumer reads the database from its own thread, so the rows must be committed. A plain
# django_db test keeps them inside an open transaction: invisible to the consumer on PostgreSQL.
pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()


async def _subscribe(comm, conv):
    await comm.send_json_to({"type": "subscribe", "conversation_id": str(conv.uuid)})
    assert (await comm.receive_json_from())["type"] == "subscribed"
    return await comm.receive_json_from()  # the one snapshot


async def _drain(comm):
    out = []
    while not await comm.receive_nothing(0.3):
        out.append(await comm.receive_json_from())
    return out


def test_joiner_gets_one_snapshot_and_others_get_one_presence_event():
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)

    async def go():
        ca, cb = await connect(a), await connect(b)
        first = await _subscribe(ca, c)
        assert first["type"] == "presence.snapshot" and first["online"] == [str(a.uuid)]
        assert first["truncated"] is False
        snap = await _subscribe(cb, c)
        assert sorted(snap["online"]) == sorted([str(a.uuid), str(b.uuid)])
        assert await _drain(cb) == []  # no event per member, and no echo of its own join
        heard = await _drain(ca)
        assert heard == [
            {
                "type": "presence",
                "conversation_id": str(c.uuid),
                "user_id": str(b.uuid),
                "online": True,
            }
        ]
        await ca.disconnect()
        await cb.disconnect()

    run(go)


def test_a_second_tab_is_silent_and_only_the_last_one_to_close_says_offline():
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)

    async def go():
        ca = await connect(a)
        await _subscribe(ca, c)
        b1, b2 = await connect(b), await connect(b)
        await _subscribe(b1, c)
        assert len(await _drain(ca)) == 1  # b came online
        await _subscribe(b2, c)
        assert await _drain(ca) == []  # b's second tab: nothing new to say
        await b1.disconnect()
        assert await _drain(ca) == []  # b is still online through the other tab
        await b2.disconnect()
        left = await _drain(ca)
        assert [(e["type"], e["online"], e["user_id"]) for e in left] == [
            ("presence", False, str(b.uuid))
        ]
        await ca.disconnect()

    run(go)


def test_a_big_conversation_gets_snapshots_but_no_join_or_leave_events(settings):
    settings.REALTIME_PRESENCE_FANOUT_MAX = 2
    users = [UserFactory() for _ in range(3)]
    c = convo(*users)

    async def go():
        c0, c1 = await connect(users[0]), await connect(users[1])
        first = await _subscribe(c0, c)
        assert first["truncated"] is True
        await _subscribe(c1, c)
        assert await _drain(c0) == []
        await c1.disconnect()
        assert await _drain(c0) == []
        await c0.disconnect()

    run(go)


def test_counters_count_sockets_and_say_first_and_last():
    assert services.presence_join("c", "u") is True
    assert services.presence_join("c", "u") is False
    assert services.presence_leave("c", "u") is False
    assert services.presence_leave("c", "u") is True
    assert services.presence_leave("c", "u") is True  # already gone (expired): still "last"
