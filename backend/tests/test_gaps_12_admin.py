"""Spec 12 gap closing: moderation of reviews, messages and profiles; risk signals and sessions in
the user detail; STAFF_MFA_REQUIRED default; editable payout schedule, budgets and ranking."""

from __future__ import annotations

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import AccountStatus, Role
from apps.core.models import AuditLog
from apps.marketplace.models import ContentModerationDecision
from apps.platform.models import Conversation, Message
from apps.talent.models import ProfileVisibility, Provider
from apps.trust import reviews as trust_reviews
from apps.trust.models import Review
from tests.factories import UserFactory
from tests.payments_helpers import make_provider

pytestmark = pytest.mark.django_db

API = "/api/v1/"
Q = API + "staff/moderation/content"


def _staff(**kw):
    kw.setdefault("role", Role.PLATFORM_ADMIN)
    return UserFactory(is_staff=True, status=AccountStatus.ACTIVE, **kw)


def _client(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _decide(staff, kind, uuid, action, reason=""):
    return _client(staff).post(
        f"{Q}/{kind}/{uuid}/decision", {"action": action, "reason": reason}, format="json"
    )


def _review(status="held", body="Call me on 01012345678 and pay outside", side="client"):
    _, provider = make_provider(slug=f"p{Review.objects.count()}")
    return Review.objects.create(
        provider=provider, author=UserFactory(), author_name="a@x.test", side=side,
        rating=4, body=body, status=status, project_label="Site",
    )  # fmt: skip


# ── reviews ───────────────────────────────────────────────────────────────────────────
def test_held_review_is_queued_and_approve_publishes_it():
    r = _review()
    staff = _staff()
    rows = _client(staff).get(Q + "?kind=review").json()["data"]["results"]
    assert [x["id"] for x in rows] == [str(r.uuid)]
    assert _decide(staff, "review", r.uuid, "approve").status_code == 200
    r.refresh_from_db()
    assert r.status == "submitted"
    d = ContentModerationDecision.objects.get()
    assert (d.kind, d.action, d.from_status, d.to_status) == ("review", "approve", "held", "submitted")
    assert AuditLog.objects.filter(action="content.moderation.approve").exists()
    assert _client(staff).get(Q + "?kind=review").json()["data"]["results"] == []


def test_reject_and_hide_need_a_reason_and_hide_removes_a_review_from_the_public():
    r = _review(status="held")
    staff = _staff()
    assert _decide(staff, "review", r.uuid, "reject").status_code == 400
    assert _decide(staff, "review", r.uuid, "reject", "Contains contact details").status_code == 200
    r.refresh_from_db()
    assert r.status == "rejected"
    assert _decide(staff, "review", r.uuid, "approve").status_code == 409  # not held any more

    live = _review(status="submitted", side="")  # a legacy review is public until staff hide it
    assert live in list(trust_reviews.public_reviews(live.provider))
    assert _decide(staff, "review", live.uuid, "hide", "Fake review").status_code == 200
    assert list(trust_reviews.public_reviews(live.provider)) == []
    assert _decide(staff, "review", live.uuid, "restore").status_code == 200
    assert list(trust_reviews.public_reviews(live.provider)) == [live]
    actions = list(ContentModerationDecision.objects.filter(subject_uuid=live.uuid).values_list("action", flat=True))
    assert sorted(actions) == ["hide", "restore"]


# ── messages ──────────────────────────────────────────────────────────────────────────
def _message(flagged=True, body="send the money to my own account 01012345678"):
    conv = Conversation.objects.create(title="Project chat")
    return Message.objects.create(conversation=conv, sender=UserFactory(), body=body, flagged=flagged)


def test_only_flagged_messages_are_queued_and_remove_hides_without_deleting():
    flagged, clean = _message(), _message(flagged=False, body="hello")
    staff = _staff()
    rows = _client(staff).get(Q + "?kind=message").json()["data"]["results"]
    assert [x["id"] for x in rows] == [str(flagged.uuid)] and clean.uuid
    assert rows[0]["screen"]["source"] == "rules"
    assert _decide(staff, "message", flagged.uuid, "remove").status_code == 400
    assert _decide(staff, "message", flagged.uuid, "remove", "Asks to pay outside").status_code == 200
    flagged.refresh_from_db()
    assert flagged.deleted_at is not None and flagged.body  # soft: the text is kept
    removed = _client(staff).get(Q + "?kind=message&status=removed").json()["data"]["results"]
    assert [x["id"] for x in removed] == [str(flagged.uuid)]
    assert _decide(staff, "message", flagged.uuid, "restore").status_code == 200
    flagged.refresh_from_db()
    assert flagged.deleted_at is None and flagged.flagged is False


def test_dismiss_clears_the_flag():
    m = _message()
    assert _decide(_staff(), "message", m.uuid, "dismiss").status_code == 200
    m.refresh_from_db()
    assert m.flagged is False and m.deleted_at is None


# ── profiles ──────────────────────────────────────────────────────────────────────────
def test_profile_hide_and_restore_keep_the_old_visibility():
    _, p = make_provider(slug="shop")
    Provider.objects.filter(pk=p.pk).update(
        about="Pay me directly on whatsapp 01012345678, skip the platform",
        visibility=ProfileVisibility.PUBLIC,
    )
    staff = _staff()
    rows = _client(staff).get(Q + "?kind=profile").json()["data"]["results"]
    assert [x["id"] for x in rows] == [str(p.uuid)]
    assert _decide(staff, "profile", p.uuid, "hide").status_code == 400
    assert _decide(staff, "profile", p.uuid, "hide", "Moves payments off the platform").status_code == 200
    p.refresh_from_db()
    assert p.visibility == ProfileVisibility.PRIVATE
    hidden = _client(staff).get(Q + "?kind=profile&status=hidden").json()["data"]["results"]
    assert [x["id"] for x in hidden] == [str(p.uuid)]
    assert _decide(staff, "profile", p.uuid, "restore").status_code == 200
    p.refresh_from_db()
    assert p.visibility == ProfileVisibility.PUBLIC  # not just "marketplace"


def test_profile_dismiss_takes_it_out_of_the_queue_until_it_changes():
    _, p = make_provider(slug="shop2")
    Provider.objects.filter(pk=p.pk).update(about="Contact me on 01012345678 for a discount")
    staff = _staff()
    assert len(_client(staff).get(Q + "?kind=profile").json()["data"]["results"]) == 1
    assert _decide(staff, "profile", p.uuid, "dismiss").status_code == 200
    assert _client(staff).get(Q + "?kind=profile").json()["data"]["results"] == []


# ── guards ────────────────────────────────────────────────────────────────────────────
def test_content_moderation_is_staff_only_and_validates_input():
    r = _review()
    user = UserFactory()
    assert _client(user).get(Q + "?kind=review").status_code == 403
    assert _decide(user, "review", r.uuid, "approve").status_code == 403
    assert _client(_staff()).get(Q + "?kind=nope").status_code == 400
    assert _client(_staff()).get(Q + "?kind=review&status=nope").status_code == 400
    assert _decide(_staff(), "review", r.uuid, "bogus").status_code == 400
    assert _decide(_staff(), "review", "00000000-0000-0000-0000-000000000000", "approve").status_code == 404
    r.refresh_from_db()
    assert r.status == "held"
