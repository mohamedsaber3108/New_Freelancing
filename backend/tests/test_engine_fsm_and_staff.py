"""Spec 03: state machines (django-fsm-2) and the staff Engines API."""

from __future__ import annotations

import importlib
from decimal import Decimal

import pytest
from django.apps import apps as django_apps
from django_fsm import TransitionNotAllowed
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import step_up
from apps.accounts.models import Role
from apps.core.exceptions import envelope_exception_handler
from apps.core.models import AuditLog, OutboxEvent
from apps.engagement.models import (
    ClientRequest,
    Dispute,
    Milestone,
    MilestoneState,
    Project,
    Proposal,
    milestone_state_from_legacy,
)
from apps.engine import registry, runner
from apps.engine.models import EngineRun, RunStatus
from apps.finance.models import RefundCase
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def project():
    return Project.objects.create(reference="PRJ-FSM", name="FSM", client_name="A")


def _milestone(project, **kw):
    return Milestone.objects.create(project=project, name="M", amount=Decimal("100"), **kw)


# ── Milestone ───────────────────────────────────────────────────────────────────
def test_new_milestone_starts_in_draft_and_state_is_protected(project):
    m = _milestone(project)
    assert m.state == "draft"
    with pytest.raises(AttributeError):
        m.state = "released"


def test_milestone_happy_path_keeps_legacy_fields_in_step(project):
    m = _milestone(project)
    steps = [
        ("fund", "funded", ("funded", "pending")),
        ("start", "in_progress", ("funded", "pending")),
        ("submit", "submitted", ("funded", "in_review")),
        ("accept", "accepted", ("funded", "accepted")),
        ("release", "released", ("released", "accepted")),
    ]
    for name, state, (payment, acceptance) in steps:
        getattr(m, name)()
        m.save()
        m.refresh_from_db()
        assert (m.state, m.payment, m.acceptance) == (state, payment, acceptance)
        assert AuditLog.objects.filter(action=f"milestone.{name}", resource_id=str(m.uuid)).exists()
        assert OutboxEvent.objects.filter(event_type=f"milestone.{name}").exists()
    assert m.progress == 100


def test_milestone_revision_loop_and_dispute_outcomes(project):
    m = _milestone(project, payment="funded", acceptance="in_review")
    assert m.state == "submitted"
    m.request_revision()
    m.save()
    assert (m.state, m.acceptance) == ("revision_requested", "pending")
    m.resume()
    m.dispute()
    m.resolve_split()
    m.save()
    assert m.state == MilestoneState.SPLIT


@pytest.mark.parametrize(
    "start, call",
    [
        ("draft", "release"),
        ("draft", "accept"),
        ("funded", "submit"),
        ("submitted", "release"),
        ("released", "dispute"),
        ("disputed", "accept"),
    ],
)
def test_milestone_illegal_transitions_raise(project, start, call):
    m = _milestone(project)
    m.__dict__["state"] = start
    with pytest.raises(TransitionNotAllowed):
        getattr(m, call)()


@pytest.mark.parametrize(
    "payment, acceptance, progress, expected",
    [
        ("unfunded", "pending", 0, "draft"),
        ("funded", "pending", 0, "funded"),
        ("funded", "pending", 30, "in_progress"),
        ("funded", "in_review", 40, "submitted"),
        ("funded", "accepted", 100, "accepted"),
        ("released", "accepted", 100, "released"),
        ("released", "pending", 0, "released"),
        ("unfunded", "accepted", 100, "accepted"),
    ],
)
def test_legacy_mapping(payment, acceptance, progress, expected):
    assert milestone_state_from_legacy(payment, acceptance, progress) == expected


def test_data_migration_backfills_from_legacy_fields(project):
    rows = {
        "d": _milestone(project),
        "f": _milestone(project, payment="funded"),
        "s": _milestone(project, payment="funded", acceptance="in_review", progress=40),
        "r": _milestone(project, payment="released", acceptance="accepted", progress=100),
    }
    Milestone.objects.update(state="draft")  # as if rows pre-dated the state column
    mod = importlib.import_module("apps.engagement.migrations.0004_milestone_state_backfill")
    mod.backfill(django_apps, None)
    got = {k: Milestone.objects.get(pk=v.pk) for k, v in rows.items()}
    assert {k: (v.state, v.payment, v.acceptance) for k, v in got.items()} == {
        "d": ("draft", "unfunded", "pending"),
        "f": ("funded", "funded", "pending"),
        "s": ("submitted", "funded", "in_review"),
        "r": ("released", "released", "accepted"),
    }


def test_legacy_accept_milestone_still_works_and_syncs_state(project):
    from apps.trust.engines import accept_milestone

    # Legacy field says funded, the FSM state is still draft. Spec 01 refuses unfunded milestones,
    # so the legacy path is tested on a funded one.
    m = _milestone(project, payment="funded")
    accept_milestone(m)
    m.refresh_from_db()
    assert (m.payment, m.acceptance, m.state) == ("released", "accepted", "released")
    assert AuditLog.objects.filter(action="milestone.state_synced").exists()


# ── Proposal, Dispute, RefundCase ───────────────────────────────────────────────
def test_proposal_transitions():
    user = UserFactory()
    req = ClientRequest.objects.create(owner_user=user, reference="R1", title="t", status="quoted")
    p = Proposal.objects.create(freelancer=user, request=req)
    p.send()
    p.save()
    assert p.status == "sent" and p.sent_at
    assert OutboxEvent.objects.filter(event_type="proposal.send").exists()
    with pytest.raises(TransitionNotAllowed):
        p.send()
    p.accept()
    with pytest.raises(TransitionNotAllowed):
        p.withdraw()


def test_dispute_transitions():
    d = Dispute.objects.create(reason="late")
    d.collect_evidence()
    d.start_mediation()
    d.escalate()
    d.resolve()
    d.save()
    assert d.status == "resolved"
    with pytest.raises(TransitionNotAllowed):
        d.escalate()
    assert AuditLog.objects.filter(action="dispute.resolve").exists()


def test_refund_case_transitions():
    user = UserFactory()
    rc = RefundCase.objects.create(user=user)
    rc.review()
    rc.approve()
    rc.start_processing()
    rc.mark_refunded()
    rc.save()
    assert rc.status == "refunded"
    with pytest.raises(TransitionNotAllowed):
        rc.cancel()
    assert OutboxEvent.objects.filter(event_type="refund_case.mark_refunded").exists()


def test_transition_not_allowed_maps_to_409_invalid_transition():
    response = envelope_exception_handler(TransitionNotAllowed("nope"), {})
    assert response.status_code == 409
    assert response.data["code"] == "INVALID_TRANSITION" and response.data["success"] is False


# ── staff API ───────────────────────────────────────────────────────────────────
BASE = "/api/v1/staff/"


def _client(user=None, step=False):
    c = APIClient()
    if user is not None:
        creds = {"HTTP_AUTHORIZATION": f"Bearer {RefreshToken.for_user(user).access_token}"}
        if step:
            creds["HTTP_X_STEP_UP_TOKEN"] = step_up.issue(user)
        c.credentials(**creds)
    return c


def _staff(**kw):
    kw.setdefault("role", Role.PLATFORM_ADMIN)
    return UserFactory(is_staff=True, **kw)


@pytest.fixture
def failed_run():
    @registry.register(
        "test.staff",
        queue="default",
        timeout_s=5,
        max_retries=0,
        budget="none",
        idem_key_fn=lambda p: p["key"],
    )
    def flaky(payload):
        if payload.get("fail"):
            raise runner.PermanentError("bad")
        return {"ok": 1}

    run = runner.execute("test.staff", {"key": "x", "fail": True})
    assert run.status == RunStatus.FAILED_PERMANENT
    yield run
    registry.unregister("test.staff")


@pytest.mark.parametrize("path", ["engines", "engine-runs"])
def test_engines_api_requires_staff_with_config_manage(path):
    assert _client().get(BASE + path).status_code == 401
    assert _client(UserFactory(role=Role.PLATFORM_ADMIN)).get(BASE + path).status_code == 403
    ordinary = _staff(role=Role.INDIVIDUAL_CLIENT)
    assert _client(ordinary).get(BASE + path).status_code == 403


def test_engines_overview_shows_stats(failed_run):
    registry.register(
        "test.fast", queue="bulk", timeout_s=5, max_retries=0, budget="none", idem_key_fn=str
    )(lambda p: {})
    try:
        runner.execute("test.fast", {"a": 1})
        data = _client(_staff()).get(BASE + "engines").data
        rows = {r["name"]: r for r in data["engines"]}
        assert rows["test.staff"]["dead_letter_count"] == 1
        assert rows["test.staff"]["success_rate_24h"] == 0.0
        assert rows["test.fast"]["success_rate_24h"] == 1.0
        assert rows["test.fast"]["p95_duration_ms"] is not None
        assert rows["test.fast"]["last_run_at"] is not None
        assert rows["billing.process_payouts"]["queue"] == "critical"
        assert rows["billing.process_payouts"]["success_rate_24h"] is None
    finally:
        registry.unregister("test.fast")


def test_engines_overview_query_count(failed_run, django_assert_max_num_queries):
    client = _client(_staff())
    with django_assert_max_num_queries(12):
        assert client.get(BASE + "engines").status_code == 200


def test_runs_list_filters_and_query_count(failed_run, django_assert_max_num_queries):
    for i in range(5):
        runner.execute("test.staff", {"key": f"ok{i}"})
    client = _client(_staff())
    with django_assert_max_num_queries(12):
        body = client.get(BASE + "engine-runs?engine=test.staff&status=failed_permanent").data
    assert body["count"] == 1 and body["results"][0]["status"] == "failed_permanent"
    assert client.get(BASE + "engine-runs?engine=test.staff").data["count"] == 6


def test_retry_needs_step_up_and_a_reason(failed_run):
    url = f"{BASE}engine-runs/{failed_run.uuid}/retry"
    staff = _staff()
    first = _client(staff).post(url, {"reason": "fixed"}, format="json")
    assert first.status_code == 403 and first.data["code"] == "STEP_UP_REQUIRED"
    assert _client(staff, step=True).post(url, {}, format="json").status_code == 400


def test_retry_requeues_failed_run_and_audits(failed_run, django_capture_on_commit_callbacks):
    url = f"{BASE}engine-runs/{failed_run.uuid}/retry"
    staff = _staff()
    # make the engine succeed this time
    failed_run.input_ref = {"key": "x"}
    failed_run.save(update_fields=["input_ref"])
    with django_capture_on_commit_callbacks(execute=True):
        res = _client(staff, step=True).post(url, {"reason": "provider is back"}, format="json")
    assert res.status_code == 200
    failed_run.refresh_from_db()
    assert failed_run.status == RunStatus.SUCCEEDED
    row = AuditLog.objects.get(action="staff.engine_runs.retry")
    assert row.reason == "provider is back" and row.before["status"] == "failed_permanent"
    # a run that is not failed cannot be retried
    again = _client(staff, step=True).post(url, {"reason": "again"}, format="json")
    assert again.status_code == 409


def test_retry_unknown_run_is_404():
    url = f"{BASE}engine-runs/00000000-0000-4000-8000-000000000000/retry"
    assert _client(_staff(), step=True).post(url, {"reason": "x"}, format="json").status_code == 404
    assert EngineRun.objects.count() == 0
