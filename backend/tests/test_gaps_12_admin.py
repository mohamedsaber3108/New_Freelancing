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
    assert (d.kind, d.action, d.from_status, d.to_status) == (
        "review",
        "approve",
        "held",
        "submitted",
    )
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
    actions = list(
        ContentModerationDecision.objects.filter(subject_uuid=live.uuid).values_list(
            "action", flat=True
        )
    )
    assert sorted(actions) == ["hide", "restore"]


# ── messages ──────────────────────────────────────────────────────────────────────────
def _message(flagged=True, body="send the money to my own account 01012345678"):
    conv = Conversation.objects.create(title="Project chat")
    return Message.objects.create(
        conversation=conv, sender=UserFactory(), body=body, flagged=flagged
    )


def test_only_flagged_messages_are_queued_and_remove_hides_without_deleting():
    flagged, clean = _message(), _message(flagged=False, body="hello")
    staff = _staff()
    rows = _client(staff).get(Q + "?kind=message").json()["data"]["results"]
    assert [x["id"] for x in rows] == [str(flagged.uuid)] and clean.uuid
    assert rows[0]["screen"]["source"] == "rules"
    assert _decide(staff, "message", flagged.uuid, "remove").status_code == 400
    assert (
        _decide(staff, "message", flagged.uuid, "remove", "Asks to pay outside").status_code == 200
    )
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
    assert (
        _decide(staff, "profile", p.uuid, "hide", "Moves payments off the platform").status_code
        == 200
    )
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
    assert (
        _decide(_staff(), "review", "00000000-0000-0000-0000-000000000000", "approve").status_code
        == 404
    )
    r.refresh_from_db()
    assert r.status == "held"


# ── 4. users detail: risk signals and sessions ───────────────────────────────────────
def test_user_detail_shows_risk_signals_and_sessions_without_ip_or_location():
    from apps.accounts.models import UserSession
    from apps.trust.models import FraudSignal

    target = UserFactory()
    FraudSignal.objects.create(
        subject_type="user", subject_id=str(target.uuid), signal="chargeback", severity="high",
        weight=40, detail="A chargeback was received on an order.", dedupe_key="t-1",
    )  # fmt: skip
    FraudSignal.objects.create(
        subject_type="user", subject_id=str(UserFactory().uuid), signal="other", dedupe_key="t-2"
    )
    UserSession.objects.create(
        user=target, device="Pixel 7", browser="Chrome", ip="10.1.2.3", location="Cairo"
    )
    UserSession.objects.create(user=target, device="Old laptop", revoked_at="2026-01-01T00:00:00Z")
    body = _client(_staff()).get(f"{API}staff/users/{target.uuid}").json()
    body = body.get("data", body)
    assert [s["signal"] for s in body["risk_signals"]] == ["chargeback"]
    assert (
        body["risk_signals"][0]["severity"] == "high"
        and body["risk_signals"][0]["resolved"] is False
    )
    sessions = {s["device"]: s for s in body["sessions"]}
    assert set(sessions) == {"Pixel 7", "Old laptop"}
    assert sessions["Old laptop"]["revoked"] is True and sessions["Pixel 7"]["revoked"] is False
    assert all("ip" not in s and "location" not in s for s in body["sessions"])


# ── 6. config: AI budgets, ranking, exploration share, payout schedule ───────────────
CFG = API + "staff/config"


def _stepped(user):
    from apps.accounts import step_up

    c = APIClient()
    c.credentials(
        HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}",
        HTTP_X_STEP_UP_TOKEN=step_up.issue(user),
    )
    return c


def _patch(staff, section, values, reason="Quarterly review"):
    return _stepped(staff).patch(
        CFG + "/runtime", {"section": section, "values": values, "reason": reason}, format="json"
    )


def test_config_lists_the_runtime_settings_staff_can_change():
    body = _client(_staff()).get(CFG).json()
    body = body.get("data", body)
    rt = body["runtime"]
    assert set(rt["aiBudgets"]["values"]) == {
        "user_daily",
        "org_monthly",
        "engine_daily",
        "global_monthly",
    }
    assert rt["explorationShare"]["value"] == 0.0 and rt["explorationShare"]["max"] == 0.5
    assert "skill" in rt["ranking"]["keys"] and "readOnly" not in body


def test_runtime_config_needs_step_up_a_reason_and_the_permission():
    staff = _staff()
    body = {"section": "exploration", "values": {"share": 0.1}, "reason": "test"}
    assert _client(staff).patch(CFG + "/runtime", body, format="json").status_code == 403
    assert _patch(staff, "exploration", {"share": 0.1}, reason="").status_code == 400
    weak = _staff(role=Role.INDIVIDUAL_CLIENT)
    assert _patch(weak, "exploration", {"share": 0.1}).status_code == 403
    assert _patch(staff, "bogus", {}).status_code == 400


def test_ai_budgets_change_what_the_gateway_enforces_and_are_audited():
    from apps.ai import budget

    staff = _staff()
    assert budget.limits()["user_daily"] == 0.5
    assert _patch(staff, "ai_budgets", {"user_daily": "2.25"}).status_code == 200
    assert budget.limits()["user_daily"] == 2.25 and budget.limits()["org_monthly"] == 25.0
    row = AuditLog.objects.get(action="staff.config.runtime.update")
    assert row.before["user_daily"] == 0.5 and row.after["user_daily"] == 2.25
    assert row.reason == "Quarterly review"
    for bad in (
        {"user_daily": "-1"},
        {"user_daily": "abc"},
        {"user_daily": "1000001"},
        {"nope": 1},
        {},
    ):
        assert _patch(staff, "ai_budgets", bad).status_code == 400
    assert budget.limits()["user_daily"] == 2.25


def test_exploration_share_is_capped_at_half_and_read_by_the_ranking_code():
    from apps.search import postprocess

    staff = _staff()
    assert postprocess.share() == 0.0
    assert _patch(staff, "exploration", {"share": "0.2"}).status_code == 200
    assert postprocess.share() == 0.2
    assert _patch(staff, "exploration", {"share": "0.6"}).status_code == 400
    assert _patch(staff, "exploration", {"share": "x"}).status_code == 400


def test_ranking_weights_make_a_new_active_version_and_retire_the_old_one():
    from apps.search.models import WEIGHT_KEYS, RankingConfig, RankingStatus

    old = RankingConfig.objects.get(status=RankingStatus.ACTIVE)  # seeded by a migration
    old_version, old_skill = old.version, old.weights["skill"]
    staff = _staff()
    new_weights = {k: 0.1 for k in WEIGHT_KEYS} | {"skill": 0.4}  # 6 x 0.1 + 0.4 = 1.0
    r = _patch(staff, "ranking", {"weights": new_weights})
    assert r.status_code == 200, r.content
    old.refresh_from_db()
    assert old.status == RankingStatus.RETIRED
    active = RankingConfig.objects.get(status=RankingStatus.ACTIVE)
    assert active.weights["skill"] == 0.4 and active.version != old_version
    row = AuditLog.objects.get(action="staff.config.runtime.update")
    assert (
        row.before["version"] == old_version
        and row.before["weights"]["skill"] == old_skill
        and row.after["weights"]["skill"] == 0.4
    )
    assert _patch(staff, "ranking", {"weights": {"skill": 1}}).status_code == 400  # keys missing
    assert _patch(staff, "ranking", {"weights": {k: -1 for k in WEIGHT_KEYS}}).status_code == 400
    assert _patch(staff, "ranking", {"weights": {k: 0 for k in WEIGHT_KEYS}}).status_code == 400
    assert (
        _patch(staff, "ranking", {"weights": {k: 0.5 for k in WEIGHT_KEYS}}).status_code == 400
    )  # sum 3.5
    assert RankingConfig.objects.get(status=RankingStatus.ACTIVE).pk == active.pk


def test_payout_schedule_moves_the_weekly_job():
    from django_celery_beat.models import PeriodicTask

    staff = _staff()
    task = PeriodicTask.objects.get(name="usam-process-payouts")
    assert (task.crontab.day_of_week, task.crontab.hour, task.enabled) == ("1", "4", True)
    r = _patch(staff, "payout_schedule", {"dayOfWeek": 3, "hour": 6, "enabled": True})
    assert r.status_code == 200, r.content
    task.refresh_from_db()
    assert (task.crontab.day_of_week, task.crontab.hour, task.crontab.minute) == ("3", "6", "0")
    row = AuditLog.objects.get(action="staff.config.runtime.update")
    assert row.before["dayOfWeek"] == "1" and row.after["dayOfWeek"] == "3"
    assert (
        _patch(staff, "payout_schedule", {"dayOfWeek": 3, "hour": 6, "enabled": False}).status_code
        == 200
    )
    task.refresh_from_db()
    assert task.enabled is False
    for bad in (
        {"dayOfWeek": 7, "hour": 6, "enabled": True},
        {"dayOfWeek": 1, "hour": 24, "enabled": True},
        {"dayOfWeek": 1, "hour": 5, "enabled": "yes"},
        {},
    ):
        assert _patch(staff, "payout_schedule", bad).status_code == 400
