"""T7 / MS-01: Message table, JSON copy + rollback, participant-only access."""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.platform.models import Conversation, Message
from tests.factories import UserFactory

pytestmark = pytest.mark.integration

OLD = [
    {
        "id": "m1",
        "author": "Sara",
        "authorRole": "client",
        "at": "10:42",
        "body": "Hi",
        "mine": False,
    },
    {
        "id": "m2",
        "author": "Me",
        "authorRole": "freelancer",
        "at": "10:43",
        "body": "مرحبا",
        "mine": True,
    },
]


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _convo(*members, messages=None):
    c = Conversation.objects.create(title="Logo job", messages=messages or [])
    c.members.set(members)
    return c


def test_json_thread_still_served_before_copy(db):
    u = UserFactory()
    c = _convo(u, messages=OLD)
    got = _auth(u).get(f"/api/v1/platform/thread/{c.uuid}").json()["data"]
    assert got["messages"] == OLD


def test_both_concurrent_posts_are_kept_and_shape_is_stable(db):
    a, b = UserFactory(), UserFactory()
    c = _convo(a, b)
    ra = _auth(a).post(f"/api/v1/platform/thread/{c.uuid}", {"body": "from a"}, format="json")
    rb = _auth(b).post(f"/api/v1/platform/thread/{c.uuid}", {"body": "from b"}, format="json")
    assert ra.status_code == rb.status_code == 201
    assert Message.objects.filter(conversation=c).count() == 2  # two rows, no lost update
    msgs = _auth(a).get(f"/api/v1/platform/thread/{c.uuid}").json()["data"]["messages"]
    assert [m["body"] for m in msgs] == ["from a", "from b"]
    assert [m["mine"] for m in msgs] == [True, False]
    assert {"id", "author", "authorRole", "at", "body", "mine"} <= set(msgs[0])


def test_only_participants_read_or_write(db):
    a, outsider = UserFactory(), UserFactory()
    c = _convo(a, messages=OLD)
    api = _auth(outsider)
    assert api.get(f"/api/v1/platform/thread/{c.uuid}").status_code == 404
    r = api.post(f"/api/v1/platform/thread/{c.uuid}", {"body": "hi"}, format="json")
    assert r.status_code == 404
    assert not Message.objects.exists()
    assert APIClient().get(f"/api/v1/platform/thread/{c.uuid}").status_code == 401
    assert APIClient().post(f"/api/v1/platform/thread/{c.uuid}", {"body": "x"}).status_code == 401


def test_empty_or_huge_body_rejected(db):
    a = UserFactory()
    c = _convo(a)
    api = _auth(a)
    for body in ("", "   ", "x" * 5001, None, 5):
        r = api.post(f"/api/v1/platform/thread/{c.uuid}", {"body": body}, format="json")
        assert r.status_code == 400


def test_non_object_json_body_is_400_not_500(db):
    a = UserFactory()
    c = _convo(a)
    for payload in (["x"], "text", 5, None):
        r = _auth(a).post(f"/api/v1/platform/thread/{c.uuid}", payload, format="json")
        assert r.status_code == 400


def test_json_history_kept_in_order_after_first_post(db):
    a = UserFactory()
    c = _convo(a, messages=OLD)
    r = _auth(a).post(f"/api/v1/platform/thread/{c.uuid}", {"body": "new"}, format="json")
    assert r.status_code == 201
    got = _auth(a).get(f"/api/v1/platform/thread/{c.uuid}").json()["data"]["messages"]
    assert [m["body"] for m in got] == ["Hi", "مرحبا", "new"]
    # a second post does not copy the history again
    _auth(a).post(f"/api/v1/platform/thread/{c.uuid}", {"body": "again"}, format="json")
    assert Message.objects.filter(conversation=c).count() == 4


def test_author_is_real_role_and_never_the_email(db):
    a = UserFactory(first_name="", last_name="")
    c = _convo(a)  # conversation kind is "client"
    got = _auth(a).post(f"/api/v1/platform/thread/{c.uuid}", {"body": "x"}, format="json").json()
    m = got["data"] if "data" in got else got
    assert m["authorRole"] == a.role
    assert a.email not in m["author"] and m["author"] == "Member"


def test_get_returns_last_n_with_cursor(db):
    a = UserFactory()
    c = _convo(a)
    Message.objects.bulk_create([Message(conversation=c, body=f"m{i}") for i in range(5)])
    url = f"/api/v1/platform/thread/{c.uuid}"
    first = _auth(a).get(url, {"limit": 2}).json()["data"]
    assert [m["body"] for m in first["messages"]] == ["m3", "m4"]
    assert first["page"]["hasMore"] is True
    older = _auth(a).get(url, {"limit": 2, "before": first["page"]["nextBefore"]}).json()["data"]
    assert [m["body"] for m in older["messages"]] == ["m1", "m2"]
    last = _auth(a).get(url, {"limit": 5, "before": older["page"]["nextBefore"]}).json()["data"]
    assert [m["body"] for m in last["messages"]] == ["m0"]
    assert last["page"] == {"hasMore": False, "nextBefore": None}
    assert _auth(a).get(url, {"limit": "x"}).status_code == 400


def test_post_is_throttled(db, monkeypatch):
    from django.core.cache import cache
    from rest_framework.throttling import ScopedRateThrottle

    cache.clear()
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"thread_post": "2/min"})
    a = UserFactory()
    c = _convo(a)
    url = f"/api/v1/platform/thread/{c.uuid}"
    codes = [_auth(a).post(url, {"body": "x"}, format="json").status_code for _ in range(3)]
    assert codes == [201, 201, 429]
    assert _auth(a).get(url).status_code == 200  # reading is not throttled
    cache.clear()


@pytest.fixture
def migrate(transactional_db):
    def go(target):
        ex = MigrationExecutor(connection)
        ex.migrate([("platform_shared", target)] if target else [])
        return ex.loader.project_state([("platform_shared", target)]).apps

    yield go
    ex = MigrationExecutor(connection)
    ex.migrate(ex.loader.graph.leaf_nodes())


def test_copy_keeps_every_message_and_rollback_loses_none(migrate):
    apps = migrate("0003_message")
    conv_m = apps.get_model("platform_shared", "Conversation")
    conv_m.objects.create(title="a", messages=OLD)
    conv_m.objects.create(title="b", messages=[])
    conv_m.objects.create(title="c", messages=[{"id": "x", "body": "one"}, "odd string"])

    apps = migrate("0004_copy_conversation_messages")
    msg_m = apps.get_model("platform_shared", "Message")
    assert msg_m.objects.count() == 4
    first = msg_m.objects.filter(conversation__title="a").order_by("id")
    assert [m.legacy for m in first] == OLD
    # JSON column untouched
    assert apps.get_model("platform_shared", "Conversation").objects.get(title="a").messages == OLD

    # a new message written after the copy must survive a rollback
    conv_a = apps.get_model("platform_shared", "Conversation").objects.get(title="a")
    msg_m.objects.create(conversation=conv_a, body="written after copy", author="Sara")

    apps = migrate("0003_message")
    back = apps.get_model("platform_shared", "Conversation").objects.get(title="a").messages
    assert back[:2] == OLD
    assert back[2]["body"] == "written after copy"
    apps = migrate("0002_calendarevent_dataroom_documentfolder_document")
    assert apps.get_model("platform_shared", "Conversation").objects.count() == 3

    apps = migrate("0004_copy_conversation_messages")  # forward again works, no duplicates
    assert apps.get_model("platform_shared", "Message").objects.count() == 5
