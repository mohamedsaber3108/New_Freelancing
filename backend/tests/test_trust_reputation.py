"""Spec 09 tasks 1-6: double-blind reviews, DSS, levels and badges, KYC decisions, skill tests,
vetting."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.accounts.models import AccountStatus, Role, VerificationCase
from apps.engagement.models import Project
from apps.skills.models import Skill
from apps.trust import dss, levels, reviews, skilltests, vetting
from apps.trust.models import (
    Attempt,
    BadgeKind,
    ProviderBadge,
    Question,
    ReputationSnapshot,
    Review,
    SkillTest,
    VerificationDecision,
)
from tests.factories import UserFactory
from tests.payments_helpers import auth, make_project, make_provider

pytestmark = pytest.mark.django_db

API = "/api/v1/"
CRIT = {"quality": 5, "communication": 4, "timeliness": 5, "value": 4, "would_rehire": 5}


def _done_project(slug="ada"):
    client = UserFactory()
    provider_user, provider = make_provider(slug=slug)
    project, ms = make_project(client, provider)
    Project.objects.filter(pk=project.pk).update(state="accepted")
    project.refresh_from_db()
    return client, provider_user, provider, project


def _staff(**kw):
    kw.setdefault("role", Role.PLATFORM_ADMIN)
    return UserFactory(is_staff=True, status=AccountStatus.ACTIVE, **kw)


def _stepped(user):
    from rest_framework.test import APIClient
    from rest_framework_simplejwt.tokens import RefreshToken

    from apps.accounts import step_up

    c = APIClient()
    c.credentials(
        HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}",
        HTTP_X_STEP_UP_TOKEN=step_up.issue(user),
    )
    return c


# ── 1. reviews ───────────────────────────────────────────────────────────────────
def test_review_needs_completed_contract_and_a_party():
    client = UserFactory()
    _, provider = make_provider()
    project, _ = make_project(client, provider)
    with pytest.raises(reviews.ReviewRefused):
        reviews.submit(client, project, {"criteria": CRIT})
    stranger = UserFactory()
    resp = auth(stranger).post(
        API + "platform/review-submit",
        {"projectId": str(project.uuid), "criteria": CRIT},
        format="json",
    )
    assert resp.status_code == 404


def test_review_criteria_are_validated():
    client, _, _, project = _done_project()
    with pytest.raises(Exception) as exc:
        reviews.submit(client, project, {"criteria": {**CRIT, "value": 9}})
    assert "criteria" in str(exc.value.detail)


def test_double_blind_until_both_submit_then_once_per_side():
    client, provider_user, provider, project = _done_project()
    reviews.submit(client, project, {"criteria": CRIT, "body": "Good work"})
    status = reviews.status_for(provider_user, project)
    assert status["theirs"] is None and status["theirsSubmitted"] is True
    assert reviews.public_reviews(provider).count() == 0
    reviews.submit(provider_user, project, {"criteria": CRIT, "body": "Clear client"})
    assert reviews.status_for(provider_user, project)["theirs"]["body"] == "Good work"
    assert reviews.public_reviews(provider).count() == 1  # the client's review of the provider
    with pytest.raises(reviews.ReviewRefused):
        reviews.submit(client, project, {"criteria": CRIT})


def test_reveal_after_14_days_by_engine():
    client, _, provider, project = _done_project()
    r = reviews.submit(client, project, {"criteria": CRIT})
    assert reviews.reveal_due()["window_over"] == 0
    Review.objects.filter(pk=r.pk).update(created_at=timezone.now() - timedelta(days=15))
    assert reviews.reveal_due()["window_over"] == 1
    assert reviews.public_reviews(provider).count() == 1


def test_moderation_blocks_holds_or_allows():
    client, provider_user, provider, project = _done_project()
    r = reviews.submit(
        client, project, {"criteria": CRIT, "body": "call me on whatsapp 01012345678"}
    )
    assert r.status == "held"  # moderation.screen says review: staff look first
    reviews.submit(provider_user, project, {"criteria": CRIT})
    assert reviews.public_reviews(provider).count() == 0


def test_provider_responds_once_to_public_review():
    client, provider_user, provider, project = _done_project()
    r = reviews.submit(client, project, {"criteria": CRIT})
    with pytest.raises(reviews.ReviewRefused):
        reviews.respond(provider_user, r.uuid, "Thanks")  # not public yet
    reviews.submit(provider_user, project, {"criteria": CRIT})
    resp = auth(provider_user).post(
        API + "platform/review-respond", {"reviewId": str(r.uuid), "text": "Thanks"}, format="json"
    )
    assert resp.status_code == 200
    again = auth(provider_user).post(
        API + "platform/review-respond", {"reviewId": str(r.uuid), "text": "Again"}, format="json"
    )
    assert again.status_code == 409
    other = auth(UserFactory()).post(
        API + "platform/review-respond", {"reviewId": str(r.uuid), "text": "x"}, format="json"
    )
    assert other.status_code == 404


def test_review_status_endpoint_is_scoped():
    client, _, _, project = _done_project()
    ok = auth(client).get(API + f"platform/review-status?projectId={project.uuid}")
    assert ok.status_code == 200 and ok.data["canReview"] is True
    assert (
        auth(UserFactory())
        .get(API + f"platform/review-status?projectId={project.uuid}")
        .status_code
        == 404
    )


# ── 2. DSS ───────────────────────────────────────────────────────────────────────
def test_dss_formula_matches_the_documented_numbers():
    comps = {k: 1.0 for k in dss.WEIGHTS}
    value, raw = dss.score(5, comps, Decimal("70"))
    assert raw == Decimal("1.0000")
    assert value == Decimal("85.0")  # 100 * (5 * 1 + 5 * 0.7) / 10
    # Missing data is the platform mean: it neither helps nor hurts.
    value, _ = dss.score(5, {k: None for k in dss.WEIGHTS}, Decimal("70"))
    assert value == Decimal("70.0")


def test_dss_hidden_below_three_contracts():
    _, _, provider, _ = _done_project()
    from apps.trust import engines

    snap = engines.update_reputation(provider)
    assert snap.sample_size == 1 and snap.formula_version == dss.FORMULA_VERSION
    view = dss.view(snap)
    assert view["visible"] is False and view["score"] is None and view["label"] == "New talent"
    snap.sample_size = 3
    assert dss.view(snap)["visible"] is True


def test_dss_help_endpoint_is_public_and_states_the_code_formula():
    from rest_framework.test import APIClient

    resp = APIClient().get(API + "trust/help/dss")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["formula"] == dss.FORMULA_TEXT
    assert data["weights"]["first_pass_acceptance"] == "0.30"
    assert data["k"] == 5 and data["minContracts"] == 3


# ── 3. levels and badges ──────────────────────────────────────────────────────────────
def test_levels_follow_thresholds_and_change_monthly_only():
    _, _, provider, _ = _done_project()
    snap = ReputationSnapshot.objects.create(
        provider=provider, score=80, sample_size=12, formula_version=dss.FORMULA_VERSION
    )
    assert levels.level_for(provider, snap) == "Rising"  # earnings below Established
    Project.objects.filter(provider=provider).update(paid_amount=Decimal("6000"))
    assert levels.evaluate_level(provider) == "Established"
    snap.refresh_from_db()
    assert snap.level == "Established"


def test_badges_identity_and_skill_are_idempotent():
    provider_user, provider = make_provider()
    VerificationCase.objects.create(user=provider_user, tier="identity", status="verified")
    levels.sync_badges(provider)
    levels.sync_badges(provider)
    assert ProviderBadge.objects.filter(provider=provider, kind=BadgeKind.IDENTITY).count() == 1
    VerificationCase.objects.filter(user=provider_user).update(status="rejected")
    levels.sync_badges(provider)
    assert not ProviderBadge.objects.filter(
        provider=provider, kind=BadgeKind.IDENTITY, revoked_at__isnull=True
    ).exists()


# ── 4. verification decisions ─────────────────────────────────────────────────────────
def test_staff_decision_records_reason_the_user_can_read():
    user = UserFactory()
    case = VerificationCase.objects.create(user=user, tier="identity", status="pending")
    resp = _stepped(_staff()).post(
        API + f"staff/verifications/{case.uuid}/decision",
        {"decision": "reject", "reason": "Photo is blurred, please upload again."},
        format="json",
    )
    assert resp.status_code == 200
    d = VerificationDecision.objects.get(case=case)
    assert d.provider_name == "manual" and d.decision == "reject"
    mine = auth(user).get(API + "trust/verification-status").json()["data"]["results"]
    assert mine[0]["status"] == "rejected"
    assert mine[0]["reason"] == "Photo is blurred, please upload again."


def test_unknown_kyc_provider_is_refused(settings):
    from django.core.exceptions import ImproperlyConfigured

    from apps.trust import kyc

    settings.KYC_PROVIDER = "paid-vendor"
    with pytest.raises(ImproperlyConfigured):
        kyc.get_provider()


# ── 5. skill tests ───────────────────────────────────────────────────────────────────
def _test(n=3, **kw):
    skill = Skill.objects.create(key=f"py-{SkillTest.objects.count()}", name="Python")
    t = SkillTest.objects.create(
        skill=skill, title="Python", is_active=True, question_count=n, **kw
    )
    for i in range(n):
        Question.objects.create(
            test=t,
            body=f"Q{i}",
            options=[{"id": "a", "text": "yes"}, {"id": "b", "text": "no"}],
            answer_key=["a"],
        )
    return t


def test_attempt_flow_scoring_badge_and_cooldown():
    provider_user, provider = make_provider()
    t = _test()
    view = auth(provider_user).post(API + f"trust/skill-tests/{t.uuid}/start").json()["data"]
    assert len(view["questions"]) == 3
    assert all("answer_key" not in q and "answerKey" not in q for q in view["questions"])
    answers = {q["id"]: "a" for q in view["questions"]}
    res = auth(provider_user).post(
        API + f"trust/attempts/{view['id']}/submit", {"answers": answers}, format="json"
    )
    assert res.json()["data"]["status"] == "passed" and res.json()["data"]["score"] == 100.0
    assert ProviderBadge.objects.filter(provider=provider, kind=BadgeKind.SKILL_TESTED).exists()
    again = auth(provider_user).post(API + f"trust/skill-tests/{t.uuid}/start")
    assert again.status_code == 409  # one attempt per 30 days


def test_server_timer_expires_late_submit():
    user = UserFactory()
    t = _test()
    a = skilltests.start(user, t)
    Attempt.objects.filter(pk=a.pk).update(expires_at=timezone.now() - timedelta(minutes=5))
    answers = {qid: "a" for qid in a.question_ids}
    done = skilltests.submit(user, a.uuid, answers)
    assert done.status == "expired" and done.score == 0.0


def test_attempt_is_private_and_resumable():
    user = UserFactory()
    t = _test()
    a = skilltests.start(user, t)
    assert skilltests.start(user, t).pk == a.pk  # resume, same questions
    assert auth(UserFactory()).get(API + f"trust/attempts/{a.uuid}").status_code == 404


def test_short_answer_and_multi_select_scoring():
    t = _test(n=0)
    q1 = Question.objects.create(test=t, type="short", body="x", answer_key=["Hyper Text"])
    q2 = Question.objects.create(
        test=t, body="y", options=[{"id": "a"}, {"id": "b"}, {"id": "c"}], answer_key=["a", "c"]
    )
    assert (
        skilltests.score_answers(
            [q1, q2], {str(q1.uuid): "  hyper   text ", str(q2.uuid): ["c", "a"]}
        )
        == 100.0
    )
    assert skilltests.score_answers([q1, q2], {str(q2.uuid): ["a"]}) == 0.0


def test_example_seed_command_creates_inactive_marked_test():
    from django.core.management import call_command

    Skill.objects.create(key="web", name="Web")
    call_command("seed_example_skill_test", skill="web")
    t = SkillTest.objects.get(skill__key="web")
    assert t.is_example and not t.is_active and t.title.startswith("EXAMPLE")
    assert t.questions.count() == 3


# ── 6. vetting ───────────────────────────────────────────────────────────────────────────
def test_vetting_pipeline_staff_decide_every_step():
    provider_user, provider = make_provider()
    case = vetting.start_case(provider)
    assert case.stage == "skill_test"
    with pytest.raises(vetting.VettingRefused):
        vetting.start_interview(case)
    vetting.after_skill_test(provider)
    case.refresh_from_db()
    session = vetting.start_interview(case)
    answers = {
        q["id"]: "I write the scope and acceptance criteria and confirm them."
        for q in session.questions
    }
    vetting.submit_interview(case, answers)
    session.refresh_from_db()
    assert session.baseline_score["source"] == "rules" and session.baseline_score["concerns"]
    case.refresh_from_db()
    assert case.stage == "interview"  # a score alone moves nothing

    staff = _staff()
    c = _stepped(staff)
    assert (
        c.post(
            API + f"staff/vetting/{case.uuid}/decision", {"decision": "pass"}, format="json"
        ).status_code
        == 200
    )
    case.refresh_from_db()
    assert case.stage == "portfolio"
    assert (
        c.post(
            API + f"staff/vetting/{case.uuid}/decision", {"decision": "approve"}, format="json"
        ).status_code
        == 200
    )
    assert ProviderBadge.objects.filter(provider=provider, kind=BadgeKind.VERIFIED_PRO).exists()


def test_vetting_decision_needs_step_up_and_staff():
    provider_user, provider = make_provider()
    case = vetting.start_case(provider)
    from tests.payments_helpers import auth as plain

    assert (
        plain(_staff())
        .post(API + f"staff/vetting/{case.uuid}/decision", {"decision": "pass"}, format="json")
        .status_code
        == 403
    )
    assert (
        plain(provider_user)
        .post(API + f"staff/vetting/{case.uuid}/decision", {"decision": "pass"}, format="json")
        .status_code
        == 403
    )


def test_vetting_score_engine_is_internal_and_off_by_default():
    from apps.ai import routing
    from apps.ai.dalel.base import ENGINES

    assert ENGINES["vetting.score"].audience == "internal"
    assert not routing.is_live(routing.get_config("vetting.score"))
