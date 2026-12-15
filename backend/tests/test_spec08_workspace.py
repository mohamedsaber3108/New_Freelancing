"""Spec 08 tasks 6 to 10: milestone delivery, workspace, timesheets, monitor, digest, continuity."""

from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from django.utils import timezone

from apps.core.models import AuditLog
from apps.engagement import continuity, monitoring, timesheets
from apps.engagement.models import (
    Dispute,
    HandoverPack,
    Milestone,
    MilestoneSubmission,
    ProjectRisk,
    Task,
    Timesheet,
)
from apps.engine import runner
from apps.files.models import StoredFile
from apps.platform.models import NotificationPreference, PlatformNotification
from tests.factories import UserFactory
from tests.spec08_helpers import active_contract, api, make_provider, project_for

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def world():
    client = UserFactory()
    provider_user, provider = make_provider()
    contract = active_contract(client, provider_user)
    project, ms = project_for(client, provider, contract=contract, amounts=("500.00", "500.00"))
    return client, provider_user, provider, contract, project, ms


def _file(user, project, name="design.pdf"):
    return StoredFile.objects.create(
        owner=user, scope="deliverable", context_id=str(project.uuid), original_name=name,
        key=f"k-{name}-{StoredFile.objects.count()}", status="ready", scan_status="clean",
    )  # fmt: skip


GOOD = {
    "links": ["https://example.com/demo"],
    "notes": "Done",
    "checklist": [{"text": "Pages", "done": True}],
}


# ── task 6: submit / QA / changes / dispute ──────────────────────────────────────
def test_submit_records_files_links_checklist_and_qa_and_notifies_the_client(world):
    client, puser, _, _, project, ms = world
    f = _file(puser, project)
    r = api(puser).post(
        f"/api/v1/engagement/milestones/{ms[0].uuid}/submit",
        {**GOOD, "files": [str(f.uuid)]},
        format="json",
    )
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["state"] == "submitted" and body["submission"]["files"][0]["name"] == "design.pdf"
    qa = body["submission"]["qa"]
    assert qa["status"] == "passed" and qa["blocking"] is False and len(qa["checks"]) == 3
    assert body["autoReleaseAt"]  # the escrow timer started (reused submit_milestone)
    assert PlatformNotification.objects.filter(user=client, type="milestone.submitted").exists()
    assert MilestoneSubmission.objects.get().number == 1
    # the client reads the same result
    seen = api(client).get(f"/api/v1/engagement/milestones/{ms[0].uuid}").json()
    assert seen["results"][0]["qa"]["status"] == "passed"


def test_failed_qa_is_shown_but_never_blocks(world):
    _, puser, _, _, _, ms = world
    r = api(puser).post(
        f"/api/v1/engagement/milestones/{ms[0].uuid}/submit",
        {"links": [], "checklist": []},
        format="json",
    )
    assert r.status_code == 201
    qa = r.json()["submission"]["qa"]
    assert qa["status"] == "failed" and qa["blocking"] is False


def test_submit_rules(world):
    client, puser, provider, _, project, ms = world
    url = f"/api/v1/engagement/milestones/{ms[0].uuid}/submit"
    assert api(client).post(url, GOOD, format="json").status_code == 403
    assert api(UserFactory()).post(url, GOOD, format="json").status_code == 404
    other_file = _file(UserFactory(), project, "theirs.pdf")
    assert (
        api(puser).post(url, {**GOOD, "files": [str(other_file.uuid)]}, format="json").status_code
        == 400
    )
    assert (
        api(puser)
        .post(url, {**GOOD, "links": ["http://insecure.example"]}, format="json")
        .status_code
        == 400
    )
    private = api(puser).post(url, {**GOOD, "links": ["https://127.0.0.1/x"]}, format="json")
    assert private.json()["submission"]["qa"]["checks"][1]["status"] == "failed"
    unfunded_project, unfunded = project_for(client, provider, funded=False)
    assert (
        api(puser)
        .post(f"/api/v1/engagement/milestones/{unfunded[0].uuid}/submit", GOOD, format="json")
        .status_code
        == 409
    )


def test_request_changes_counts_revisions_then_opens_a_change_request(world):
    client, puser, _, _, project, ms = world
    m = ms[0]
    Milestone.objects.filter(pk=m.pk).update(revisions_included=1)
    for round_no in (1, 2):
        api(puser).post(f"/api/v1/engagement/milestones/{m.uuid}/submit", GOOD, format="json")
        r = api(client).post(
            f"/api/v1/engagement/milestones/{m.uuid}/changes",
            {"comments": "Fix the header"},
            format="json",
        )
        assert r.status_code == 200, r.content
        assert r.json()["revisionsUsed"] == round_no
    assert r.json()["changeRequestId"]  # the second one is past the included revision
    assert project.change_requests.count() == 1
    assert (
        MilestoneSubmission.objects.filter(milestone=m, review_comments="Fix the header").count()
        == 2
    )
    m.refresh_from_db()
    assert m.auto_release_at is None
    assert api(puser).post(
        f"/api/v1/engagement/milestones/{m.uuid}/changes", {"comments": "x"}, format="json"
    ).status_code in (403, 409)


def test_accept_is_once_only_through_the_existing_trust_path(world):
    client, puser, _, _, _, ms = world
    api(puser).post(f"/api/v1/engagement/milestones/{ms[1].uuid}/submit", GOOD, format="json")
    with mock.patch("apps.trust.engines._release_escrow"):
        first = api(client).post(
            "/api/v1/engagement/milestone-accept", {"milestoneId": str(ms[1].uuid)}, format="json"
        )
        again = api(client).post(
            "/api/v1/engagement/milestone-accept", {"milestoneId": str(ms[1].uuid)}, format="json"
        )
    assert first.status_code == 200 and again.json()["alreadyAccepted"] is True


def test_open_dispute_holds_the_milestone_and_records_a_dispute(world):
    client, puser, _, _, project, ms = world
    api(puser).post(f"/api/v1/engagement/milestones/{ms[0].uuid}/submit", GOOD, format="json")
    url = f"/api/v1/engagement/milestones/{ms[0].uuid}/dispute"
    assert api(client).post(url, {"reason": "short"}, format="json").status_code == 400
    assert (
        api(UserFactory())
        .post(url, {"reason": "Work does not match scope"}, format="json")
        .status_code
        == 404
    )
    r = api(client).post(url, {"reason": "Work does not match the agreed scope"}, format="json")
    assert r.status_code == 201
    ms[0].refresh_from_db()
    assert ms[0].state == "disputed" and ms[0].auto_release_at is None
    assert Dispute.objects.get().project_id == project.pk
    assert PlatformNotification.objects.filter(user=puser, type="dispute.opened").exists()
    assert (
        api(client)
        .post(url, {"reason": "Work does not match the agreed scope"}, format="json")
        .status_code
        == 409
    )


# ── task 7: workspace ────────────────────────────────────────────────────────────
def test_workspace_is_the_same_for_both_parties_and_hidden_from_others(
    world, django_assert_max_num_queries
):
    client, puser, _, contract, project, _ = world
    url = f"/api/v1/projects/{project.uuid}/workspace"
    with django_assert_max_num_queries(30):
        r = api(client).get(url)
    assert r.status_code == 200
    assert r.json()["role"] == "client" and r.json()["contractRef"]["id"] == str(contract.uuid)
    provider_view = api(puser).get(url).json()
    assert provider_view["role"] == "provider"
    assert set(provider_view["finance"]) == {"milestones", "payouts"}  # no client payment data
    assert api(UserFactory()).get(url).status_code == 404
    assert "revisionsUsed" in r.json()["milestones"][0]


def test_task_board_create_move_reorder_and_isolation(world):
    client, puser, provider, _, project, ms = world
    c = api(puser)
    board = c.get(f"/api/v1/projects/{project.uuid}/tasks").json()
    assert [col["name"] for col in board["columns"]] == ["To do", "In progress", "Done"]
    todo, doing = board["columns"][0]["id"], board["columns"][1]["id"]
    a = c.post(
        f"/api/v1/projects/{project.uuid}/tasks",
        {"title": "A", "assignee": "provider", "milestoneId": str(ms[0].uuid)},
        format="json",
    ).json()
    b = c.post(f"/api/v1/projects/{project.uuid}/tasks", {"title": "B"}, format="json").json()
    assert (a["position"], b["position"]) == (0, 1) and a["milestoneId"] == str(ms[0].uuid)
    moved = api(client).patch(
        f"/api/v1/projects/{project.uuid}/tasks/{b['id']}",
        {"columnId": doing, "position": 0},
        format="json",
    )
    assert moved.status_code == 200 and moved.json()["columnId"] == doing
    cols = c.get(f"/api/v1/projects/{project.uuid}/tasks").json()["columns"]
    assert [t["title"] for t in cols[0]["cards"]] == ["A"] and [
        t["title"] for t in cols[1]["cards"]
    ] == ["B"]
    # keyboard path sends the same PATCH: a position inside the column
    c.post(
        f"/api/v1/projects/{project.uuid}/tasks", {"title": "C", "columnId": todo}, format="json"
    )
    t = Task.objects.get(title="C")
    c.patch(f"/api/v1/projects/{project.uuid}/tasks/{t.uuid}", {"position": 0}, format="json")
    assert [
        x["title"]
        for x in c.get(f"/api/v1/projects/{project.uuid}/tasks").json()["columns"][0]["cards"]
    ] == ["C", "A"]
    # other projects and strangers
    other, other_ms = project_for(UserFactory(), provider)
    assert (
        c.patch(
            f"/api/v1/projects/{other.uuid}/tasks/{a['id']}", {"title": "x"}, format="json"
        ).status_code
        == 404
    )
    assert api(UserFactory()).get(f"/api/v1/projects/{project.uuid}/tasks").status_code == 404
    assert (
        c.post(
            f"/api/v1/projects/{project.uuid}/tasks",
            {"title": "Z", "milestoneId": str(other_ms[0].uuid)},
            format="json",
        ).status_code
        == 400
    )
    assert (
        c.post(
            f"/api/v1/projects/{project.uuid}/tasks",
            {"title": "Z", "assignee": "bob"},
            format="json",
        ).status_code
        == 400
    )
    assert c.delete(f"/api/v1/projects/{project.uuid}/tasks/{a['id']}").status_code == 204


def test_activity_log_speaks_plain_language_and_hides_actor_ids(world):
    client, puser, _, _, project, ms = world
    api(puser).post(f"/api/v1/engagement/milestones/{ms[0].uuid}/submit", GOOD, format="json")
    rows = api(client).get(f"/api/v1/projects/{project.uuid}/activity").json()["results"]
    texts = {r["textEn"] for r in rows}
    assert "Deliverables submitted" in texts and "Milestone submitted" in texts
    assert all(r["textAr"] for r in rows) and all(
        r["actor"] in ("client", "provider", "system") for r in rows
    )
    assert api(UserFactory()).get(f"/api/v1/projects/{project.uuid}/activity").status_code == 404
    assert AuditLog.objects.filter(action="milestone.submitted").exists()


# ── task 8: timesheets ───────────────────────────────────────────────────────────
@pytest.fixture
def hourly():
    client = UserFactory()
    puser, provider = make_provider("hr")
    c = active_contract(
        client, puser, billing_mode="hourly", hourly_rate=Decimal("120.00"),
        weekly_cap_minutes=600, milestones=[{"name": "Hours", "amount": "1", "days": 0}],
    )  # fmt: skip
    return client, puser, c


def _log(user, c, minutes, day=None, note="Worked"):
    day = day or timezone.localdate()
    return api(user).post(
        f"/api/v1/contracts/{c.uuid}/timesheets",
        {"date": day.isoformat(), "minutes": minutes, "description": note},
        format="json",
    )


def test_log_time_cap_and_roles(hourly):
    client, puser, c = hourly
    assert _log(puser, c, 300).status_code == 201
    assert _log(puser, c, 301).status_code == 409  # over the weekly cap of 600
    assert _log(client, c, 10).status_code == 403
    assert _log(UserFactory(), c, 10).status_code == 404
    assert _log(puser, c, 10, day=timezone.localdate() + timedelta(days=1)).status_code == 400
    assert _log(puser, c, 10, day=timezone.localdate() - timedelta(days=40)).status_code == 400
    sheets = api(client).get(f"/api/v1/contracts/{c.uuid}/timesheets").json()["results"]
    assert sheets[0]["totalMinutes"] == 300 and sheets[0]["status"] == "open"


def test_fixed_contract_takes_no_time_entries(world):
    client, puser, _, contract, _, _ = world
    assert _log(puser, contract, 30).status_code == 409


def test_submit_approve_prices_from_the_rate_and_emits_a_billing_request(hourly):
    from apps.core.models import OutboxEvent

    client, puser, c = hourly
    _log(puser, c, 90)
    week = timesheets.week_start(timezone.localdate()).isoformat()
    base = f"/api/v1/contracts/{c.uuid}/timesheets"
    assert (
        api(client).post(f"{base}/approve", {"week": week}, format="json").status_code == 409
    )  # not sent yet
    s = api(puser).post(f"{base}/submit", {"week": week}, format="json")
    assert s.status_code == 200 and s.json()["amount"] == "180.00" and s.json()["autoApproveAt"]
    assert _log(puser, c, 5).status_code == 409  # a sent week is closed
    assert api(puser).post(f"{base}/approve", {"week": week}, format="json").status_code == 403
    a = api(client).post(f"{base}/approve", {"week": week}, format="json")
    assert a.json()["status"] == "approved" and a.json()["billingStatus"] == "pending"
    ev = OutboxEvent.objects.get(event_type="timesheet.billing_requested")
    assert ev.payload["amount"] == "180.00" and ev.payload["reference"].startswith("timesheet:")


def test_auto_approve_after_five_days_unless_disputed(hourly):
    client, puser, c = hourly
    _log(puser, c, 60, day=timezone.localdate() - timedelta(days=14))
    _log(puser, c, 60)
    for ts in Timesheet.objects.all():
        timesheets.submit(puser, c.uuid, ts.week_start)
    old, new = Timesheet.objects.order_by("week_start")
    assert timesheets.AUTO_APPROVE_DAYS == 5
    Timesheet.objects.filter(pk=old.pk).update(auto_approve_at=timezone.now() - timedelta(hours=1))
    assert (
        api(client)
        .post(
            f"/api/v1/contracts/{c.uuid}/timesheets/dispute",
            {"week": new.week_start.isoformat(), "reason": "Hours look wrong"},
            format="json",
        )
        .status_code
        == 200
    )
    Timesheet.objects.filter(pk=new.pk).update(auto_approve_at=timezone.now() - timedelta(hours=1))
    run = runner.execute("engagement.auto_approve_timesheets", {"run_key": "ts1"})
    assert run.result == {"approved": 1, "billed": 0}  # billing retry was added to this engine
    old.refresh_from_db(), new.refresh_from_db()
    assert old.status == "approved" and old.approved_by_system and new.status == "disputed"


# ── task 9: risk monitor and digest ──────────────────────────────────────────────
def test_risk_monitor_flags_once_notifies_the_client_and_resolves(world):
    client, puser, _, _, project, ms = world
    Milestone.objects.filter(pk=ms[0].pk).update(
        due=date.today() + timedelta(days=1), state="in_progress"
    )
    out = monitoring.scan_all()
    assert out["created"] == 1
    risk = ProjectRisk.objects.get(source="monitor")
    assert risk.code == f"milestone_due_soon:{ms[0].uuid}" and risk.severity == "medium"
    assert (
        PlatformNotification.objects.filter(user=client, type="risk.milestone_due_soon").count()
        == 1
    )
    assert monitoring.scan_all()["created"] == 0  # not twice
    Milestone.objects.filter(pk=ms[0].pk).update(state="submitted")
    assert monitoring.scan_all()["resolved"] == 1
    risk.refresh_from_db()
    assert risk.resolved_at is not None
    assert api(client).get(f"/api/v1/projects/{project.uuid}/risks").json()["count"] == 0


def test_risk_monitor_silent_provider_and_many_revisions(world):
    _, _, _, _, project, ms = world
    type(project).objects.filter(pk=project.pk).update(
        created_at=timezone.now() - timedelta(days=6)
    )
    project.refresh_from_db()
    Milestone.objects.filter(pk=ms[0].pk).update(state="in_progress", revisions_used=3)
    monitoring.scan_all()
    codes = sorted(r.code.split(":")[0] for r in ProjectRisk.objects.filter(source="monitor"))
    assert codes == ["many_revisions", "provider_silent"]
    high = ProjectRisk.objects.get(code__startswith="many_revisions")
    assert high.severity == "high"


def test_risk_scan_engine_runs_through_the_runtime(world):
    run = runner.execute("engagement.risk_scan", {"run_key": "r1"})
    assert run.status == "succeeded" and run.result["projects"] >= 1


def test_digest_is_the_deterministic_baseline_of_real_events(world):
    client, _, _, _, project, ms = world
    Milestone.objects.filter(pk=ms[0].pk).update(state="submitted")
    d = api(client).get(f"/api/v1/projects/{project.uuid}/digest").json()
    assert d["events"] >= 1 and ms[0].name in d["needs_your_action"][0]
    assert d["headline"].startswith(project.name)
    assert api(UserFactory()).get(f"/api/v1/projects/{project.uuid}/digest").status_code == 404


def test_digest_engine_sends_by_preference(world):
    client, _, _, _, project, ms = world
    Milestone.objects.filter(pk=ms[0].pk).update(state="submitted")
    NotificationPreference.objects.create(user=client, digest="off")
    assert monitoring.send_digests() == {"sent": 0}
    NotificationPreference.objects.filter(user=client).update(digest="daily")
    assert monitoring.send_digests() == {"sent": 1}
    n = PlatformNotification.objects.get(type="project.digest")
    assert project.name in n.title and n.data["titleAr"]
    sunday = timezone.now() + timedelta(days=(6 - timezone.now().weekday()) % 7 or 7)
    NotificationPreference.objects.filter(user=client).update(digest="weekly")
    assert monitoring.send_digests(now=sunday - timedelta(days=1)) == {"sent": 0}  # not Sunday


# ── task 10: continuity ──────────────────────────────────────────────────────────
@mock.patch("apps.search.recruiter.enqueue_shortlist")
def test_end_contract_writes_a_handover_pack_and_asks_for_a_shortlist(enqueue, world):
    client, puser, _, contract, project, ms = world
    Milestone.objects.filter(pk=ms[0].pk).update(
        state="released", payment="released", acceptance="accepted"
    )
    url = f"/api/v1/projects/{project.uuid}/end-contract"
    assert api(puser).post(url, {"reason": "Not working out"}, format="json").status_code == 403
    assert (
        api(UserFactory()).post(url, {"reason": "Not working out"}, format="json").status_code
        == 404
    )
    r = api(client).post(url, {"reason": "Not working out"}, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["contract"]["status"] == "terminated"
    pack = HandoverPack.objects.get()
    assert enqueue.called and pack.match_request.status == "searching"
    assert [m["name"] for m in pack.content["acceptedMilestones"]] == ["M0"]
    assert [m["name"] for m in pack.content["openMilestones"]] == ["M1"]
    assert PlatformNotification.objects.filter(user=puser, type="contract.ended").exists()
    assert (
        api(client).post(url, {"reason": "Again"}, format="json").status_code == 409
    )  # not active now


@mock.patch("apps.search.recruiter.enqueue_shortlist")
def test_handover_is_visible_to_the_new_provider_only_after_approval(_enqueue, world):
    client, _, _, _, project, _ = world
    api(client).post(
        f"/api/v1/projects/{project.uuid}/end-contract",
        {"reason": "Not working out"},
        format="json",
    )
    pack = HandoverPack.objects.get()
    new_user, new_provider = make_provider("new")
    base = f"/api/v1/handover/{pack.uuid}"
    assert api(client).get(base).status_code == 200
    assert api(new_user).get(base).status_code == 404
    assert api(client).post(f"{base}/approve").status_code == 409  # nobody invited yet
    assert (
        api(client)
        .post(f"{base}/invite", {"providerId": str(new_provider.uuid)}, format="json")
        .status_code
        == 409
    )  # not on the shortlist
    pack.match_request.shortlist = [{"providerId": str(new_provider.uuid)}]
    pack.match_request.save()
    assert (
        api(client)
        .post(f"{base}/invite", {"providerId": str(new_provider.uuid)}, format="json")
        .status_code
        == 200
    )
    assert PlatformNotification.objects.filter(user=new_user, type="handover.invited").exists()
    assert api(new_user).get(base).status_code == 404  # invited, not approved
    assert api(client).post(f"{base}/approve").status_code == 200
    assert api(new_user).get(base).json()["content"]["project"]["name"] == project.name
    assert api(new_user).post(f"{base}/approve").status_code == 404  # only the client approves
    assert api(client).post(f"{base}/approve").status_code == 409


def test_cannot_end_a_contract_with_an_open_dispute(world):
    client, _, _, _, project, _ = world
    Dispute.objects.create(project=project, opened_by=client, status="open")
    with pytest.raises(continuity.ContractRefused):
        continuity.end_contract(client, project.uuid, "Because")
