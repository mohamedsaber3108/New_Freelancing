"""Spec 07 tasks 2, 3, 6: message features, seq, missed events, masking, FraudSignal."""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.models import OutboxEvent
from apps.platform.models import Conversation, Message
from apps.trust.models import FraudSignal
from tests.factories import UserFactory

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def _fresh_throttle_counters():
    from django.core.cache import cache

    cache.clear()  # the thread_post throttle (30/min) lives in the cache shared by all tests
    yield
    cache.clear()


def auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def convo(*members):
    c = Conversation.objects.create(title="Logo job")
    c.members.set(members)
    return c


def post(user, c, body="hello", **extra):
    return auth(user).post(
        f"/api/v1/platform/thread/{c.uuid}", {"body": body, **extra}, format="json"
    )


def test_seq_counts_up_per_conversation_and_old_shape_keeps_working(db):
    a, b = UserFactory(), UserFactory()
    c1, c2 = convo(a, b), convo(a, b)
    for text in ("one", "two"):
        post(a, c1, text)
    post(b, c2, "other")
    got = auth(a).get(f"/api/v1/platform/thread/{c1.uuid}").json()["data"]["messages"]
    assert [m["seq"] for m in got] == [1, 2]
    assert Message.objects.get(conversation=c2).seq == 1
    assert {"id", "author", "authorRole", "at", "body", "mine", "flagged"} <= set(got[0])


def test_post_emits_an_outbox_event_for_the_push_engine(db):
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    post(a, c, "hi")
    ev = OutboxEvent.objects.get(event_type="message.created")
    assert ev.payload["conversation_id"] == str(c.uuid)
    assert ev.payload["sender_id"] == str(a.uuid)
    assert set(ev.payload["member_ids"]) == {str(a.uuid), str(b.uuid)}


def test_reply_edit_and_delete(db):
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    first = post(a, c, "first").json()["data"]
    reply = post(b, c, "reply", replyTo=first["id"]).json()["data"]
    assert reply["replyTo"] == first["id"]
    url = f"/api/v1/platform/thread/{c.uuid}/messages/{first['id']}"
    r = auth(a).patch(url, {"body": "first, fixed"}, format="json")
    assert r.status_code == 200
    assert r.json()["data"]["body"] == "first, fixed" and r.json()["data"]["editedAt"]
    assert auth(b).patch(url, {"body": "x"}, format="json").status_code == 404  # not yours
    assert auth(b).delete(url).status_code == 404
    r = auth(a).delete(url)
    assert r.status_code == 200 and r.json()["data"]["deleted"] is True
    assert r.json()["data"]["body"] == ""
    assert Message.objects.get(uuid=first["id"]).deleted_at is not None  # soft delete: row kept
    assert auth(a).patch(url, {"body": "x"}, format="json").status_code == 404  # deleted


def test_reply_to_unknown_message_is_404(db):
    a = UserFactory()
    c = convo(a)
    r = post(a, c, "x", replyTo="3b7e1b9e-7e0c-4a4e-8d5e-000000000000")
    assert r.status_code == 404


def test_edit_window_is_fifteen_minutes(db):
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    m = post(a, c, "old").json()["data"]
    Message.objects.filter(uuid=m["id"]).update(created_at=timezone.now() - timedelta(minutes=16))
    r = auth(a).patch(
        f"/api/v1/platform/thread/{c.uuid}/messages/{m['id']}", {"body": "late"}, format="json"
    )
    assert r.status_code == 409


def test_html_is_stripped_from_text(db):
    a = UserFactory()
    c = convo(a)
    got = post(a, c, "<b>hi</b><script>alert(1)</script> there").json()["data"]
    assert "<" not in got["body"] and "there" in got["body"]


def test_non_member_cannot_edit_delete_or_sync(db):
    a, outsider = UserFactory(), UserFactory()
    c = convo(a)
    m = post(a, c, "x").json()["data"]
    url = f"/api/v1/platform/thread/{c.uuid}/messages/{m['id']}"
    assert auth(outsider).patch(url, {"body": "y"}, format="json").status_code == 404
    assert auth(outsider).delete(url).status_code == 404
    r = auth(outsider).get("/api/v1/realtime/missed", {"conversation": str(c.uuid)})
    assert r.status_code == 404


def test_missed_events_after_seq_and_edits_since(db):
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    for t in ("1", "2", "3"):
        post(a, c, t)
    first = auth(b).get("/api/v1/realtime/missed", {"conversation": str(c.uuid), "after_seq": 1})
    d = first.json()["data"]
    assert [m["body"] for m in d["messages"]] == ["2", "3"] and d["lastSeq"] == 3
    # an edit to message 1 shows up under `updated` once the client passes `since`
    m1 = Message.objects.get(conversation=c, seq=1)
    since = d["serverTime"]
    auth(a).patch(
        f"/api/v1/platform/thread/{c.uuid}/messages/{m1.uuid}", {"body": "one!"}, format="json"
    )
    again = (
        auth(b)
        .get(
            "/api/v1/realtime/missed",
            {"conversation": str(c.uuid), "after_seq": 3, "since": since},
        )
        .json()["data"]
    )
    assert again["messages"] == [] and [m["body"] for m in again["updated"]] == ["one!"]
    bad = auth(b).get("/api/v1/realtime/missed", {"conversation": "nope"})
    assert bad.status_code == 400


def test_missed_query_count_is_constant(db, django_assert_max_num_queries):
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    for i in range(12):
        post(a, c, f"m{i}")
    with django_assert_max_num_queries(8):
        r = auth(b).get("/api/v1/realtime/missed", {"conversation": str(c.uuid)})
    assert len(r.json()["data"]["messages"]) == 12


def test_unread_counts_in_list_and_badge_and_read_receipt(db, django_assert_max_num_queries):
    from apps.platform import messaging

    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    for t in ("1", "2", "3"):
        post(a, c, t)
    post(b, c, "mine")
    with django_assert_max_num_queries(6):
        row = auth(b).get("/api/v1/platform/conversations").json()["data"]["results"][0]
    assert row["unread"] == 3
    assert auth(b).get("/api/v1/platform/unread").json()["data"]["messages"] == 3
    second = Message.objects.get(conversation=c, seq=2)
    assert messaging.mark_read(c, b, second.uuid) == 2
    assert OutboxEvent.objects.filter(event_type="message.read").exists()
    assert auth(b).get("/api/v1/platform/unread").json()["data"]["messages"] == 1
    assert messaging.mark_read(c, b, second.uuid) == 0  # nothing new, no second event


def test_phone_is_masked_before_a_contract_and_a_fraud_signal_is_kept(db):
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    r = post(a, c, "call 01012345678 or ٠١٠١٢٣٤٥٦٧٨")
    got = r.json()["data"]
    assert r.status_code == 201
    assert "0101" not in got["body"] and "•••" in got["body"]
    assert got["maskedNotice"] == "contact_masked"
    seen_by_b = auth(b).get(f"/api/v1/platform/thread/{c.uuid}").json()["data"]["messages"][0]
    assert "0101" not in seen_by_b["body"]
    assert "0101" not in Message.objects.get().body  # the original is not stored
    sig = FraudSignal.objects.get()
    assert sig.subject_id == str(a.uuid) and sig.signal == "contact_masked"
    assert "0101" not in sig.detail and sig.severity == "low"
    a.refresh_from_db()
    assert a.is_active  # never auto-banned


def test_repeated_masking_raises_severity_but_never_bans(db):
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    for _ in range(4):
        post(a, c, "email me x@y.com")
    sev = list(FraudSignal.objects.order_by("created_at").values_list("severity", flat=True))
    assert sev == ["low", "low", "medium", "medium"]
    a.refresh_from_db()
    assert a.is_active


def test_no_masking_once_a_contract_links_the_two_users(db):
    from apps.engagement.models import ContractRecord, Project
    from apps.talent.models import Provider

    client, freelancer = UserFactory(), UserFactory()
    c = convo(client, freelancer)
    provider = Provider.objects.create(owner_user=freelancer, name="F", provider_type="freelancer")
    contract = ContractRecord.objects.create(reference="C-1", title="Deal")
    assert "•••" in post(client, c, "01012345678").json()["data"]["body"]
    Project.objects.create(
        reference="P-1", name="Job", client_user=client, provider=provider, contract=contract
    )
    got = post(freelancer, c, "my number is 01012345678").json()["data"]
    assert "01012345678" in got["body"] and "maskedNotice" not in got
    assert FraudSignal.objects.count() == 1  # only the first message, before the contract


def test_staff_in_the_conversation_means_no_masking(db):
    a, staff = UserFactory(), UserFactory(is_staff=True)
    c = convo(a, staff)
    assert "01012345678" in post(a, c, "01012345678").json()["data"]["body"]


def test_edit_is_masked_too(db):
    a, b = UserFactory(), UserFactory()
    c = convo(a, b)
    m = post(a, c, "hello").json()["data"]
    r = auth(a).patch(
        f"/api/v1/platform/thread/{c.uuid}/messages/{m['id']}",
        {"body": "ring 01012345678"},
        format="json",
    )
    assert "0101" not in r.json()["data"]["body"] and FraudSignal.objects.count() == 1
