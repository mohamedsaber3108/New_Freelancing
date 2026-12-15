"""Spec 01 gap tests: authz unit tests, accept race, webhook queue, view counter, deploy files."""

from __future__ import annotations

import json
import threading
from pathlib import Path

import pytest
from django.contrib.auth.models import AnonymousUser
from django.db import connection
from django.test import TestCase
from rest_framework.test import APIClient

from apps.core import authz
from apps.engagement.models import ClientRequest, Project
from apps.engine import registry
from apps.engine.models import EngineRun, RunStatus
from apps.finance.models import PaymentIntent, PaymentStatus, PaymentWebhookEvent
from apps.trust import engines as trust_engines
from tests.factories import UserFactory
from tests.integration.test_p0_acceptance_and_access import (
    _accept,
    _org_with_member,
    _project,
    _releases,
)

pytestmark = pytest.mark.django_db

REPO = Path(__file__).resolve().parents[2]


# ── Task 2.1: authz.py, tested directly ─────────────────────────────────────────
def test_visible_projects_for_client_org_member_provider_and_stranger():
    client = UserFactory()
    provider_user, own, _ = _project(client, slug="own")
    _, other, _ = _project(UserFactory(), slug="other")
    owner, org, member = _org_with_member(["milestone.accept"])
    _, org_project, _ = _project(organization=org, slug="org")
    assert set(authz.visible_projects(client)) == {own}
    assert set(authz.visible_projects(provider_user)) == {own}
    assert set(authz.visible_projects(member)) == {org_project}
    assert not authz.visible_projects(UserFactory()).exists()
    assert not authz.visible_projects(AnonymousUser()).exists()
    assert other not in authz.visible_projects(client)


def test_visible_requests_for_owner_org_member_and_stranger():
    owner, org, member = _org_with_member([])
    mine = ClientRequest.objects.create(owner_user=owner, reference="R-A", title="a")
    org_req = ClientRequest.objects.create(organization=org, reference="R-B", title="b")
    assert set(authz.visible_requests(owner)) == {mine}
    assert set(authz.visible_requests(member)) == {org_req}
    assert not authz.visible_requests(UserFactory()).exists()
    assert not authz.visible_requests(AnonymousUser()).exists()


def test_has_org_permission_needs_active_membership_in_that_org_with_that_permission():
    owner, org, member = _org_with_member(["payment.release"])
    assert authz.has_org_permission(member, org.id, "payment.release")
    assert not authz.has_org_permission(member, org.id, "milestone.accept")
    assert not authz.has_org_permission(UserFactory(), org.id, "payment.release")
    assert not authz.has_org_permission(member, None, "payment.release")
    assert not authz.has_org_permission(AnonymousUser(), org.id, "payment.release")
    from apps.organizations.models import Membership

    Membership.objects.filter(user=member).update(status="suspended")
    assert not authz.has_org_permission(member, org.id, "payment.release")
    assert authz.org_ids(AnonymousUser()) == []


def test_can_accept_milestone_matrix():
    client = UserFactory()
    _, project, _ = _project(client, slug="m1")
    assert authz.can_accept_milestone(client, project)
    assert not authz.can_accept_milestone(UserFactory(), project)
    assert not authz.can_accept_milestone(AnonymousUser(), project)
    _, org, both = _org_with_member(["milestone.accept", "payment.release"])
    _, org_project, _ = _project(organization=org, slug="m2")
    assert authz.can_accept_milestone(both, org_project)
    _, org2, one = _org_with_member(["milestone.accept"])
    _, org_project2, _ = _project(organization=org2, slug="m3")
    assert not authz.can_accept_milestone(one, org_project2)  # needs both permissions
    _, orphan, _ = _project(slug="m4")
    assert not authz.can_accept_milestone(UserFactory(), orphan)
    assert isinstance(orphan, Project)


# ── Task 4.1: two acceptances of one milestone pay once ─────────────────────────
def test_two_requests_holding_stale_copies_of_the_milestone_pay_once():
    """Both callers read the milestone as funded and in review before either one writes. The
    engine re-reads it under the row lock, so the second caller gets the first acceptance."""
    from apps.engagement.models import Milestone

    client = UserFactory()
    _, _, milestone = _project(client, slug="race")
    first_copy = Milestone.objects.get(pk=milestone.pk)
    second_copy = Milestone.objects.get(pk=milestone.pk)
    assert first_copy.payment == second_copy.payment == "funded"
    a = trust_engines.accept_milestone(first_copy, user=client)
    b = trust_engines.accept_milestone(second_copy, user=client)
    assert a.pk == b.pk
    assert _releases() == 1


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="row locks need PostgreSQL; SQLite cannot run parallel writers",
)
@pytest.mark.django_db(transaction=True)
def test_eight_parallel_accept_requests_release_the_money_once():
    # Run with DATABASE_URL pointing at PostgreSQL to execute this test (not run on SQLite).
    client = UserFactory()
    _, _, milestone = _project(client, slug="par")
    codes: list[int] = []

    def go():
        try:
            codes.append(_accept(client, milestone).status_code)
        finally:
            connection.close()

    threads = [threading.Thread(target=go) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert codes.count(200) == 8
    assert _releases() == 1


# ── Task 6.2: webhooks are applied by an engine on the critical queue ───────────
def _stripe_event(evt_id="evt_q1"):
    return {
        "id": evt_id,
        "type": "payment_intent.succeeded",
        "data": {"object": {"id": "pi_q1", "amount": 5000, "currency": "usd"}},
    }


def test_webhook_processing_is_an_engine_on_the_critical_queue(settings):
    from decimal import Decimal

    settings.STRIPE_WEBHOOK_ALLOW_UNSIGNED = True
    assert registry.get("payment.process_event").queue == "critical"
    intent = PaymentIntent.objects.create(
        reference="PAY-Q1",
        amount=Decimal("50"),
        currency="USD",
        status=PaymentStatus.PROCESSING,
        gateway="stripe",
        gateway_ref="pi_q1",
    )
    api = APIClient()
    # Not on commit yet: the request stored the event and queued a run, nothing is applied.
    with TestCase.captureOnCommitCallbacks(execute=False) as callbacks:
        resp = api.post("/api/v1/webhooks/stripe", _stripe_event(), format="json")
    assert resp.status_code == 200
    run = EngineRun.objects.get(engine="payment.process_event")
    assert run.status == RunStatus.QUEUED
    assert len(callbacks) == 1
    intent.refresh_from_db()
    assert intent.status == PaymentStatus.PROCESSING
    assert PaymentWebhookEvent.objects.get(event_id="evt_q1").processed is False
    callbacks[0]()  # the broker hands the task to a critical worker (eager here)
    intent.refresh_from_db()
    run.refresh_from_db()
    assert intent.status == PaymentStatus.SUCCEEDED and run.status == RunStatus.SUCCEEDED
    assert PaymentWebhookEvent.objects.get(event_id="evt_q1").processed is True


def test_a_replayed_webhook_queues_no_second_run(settings):
    settings.STRIPE_WEBHOOK_ALLOW_UNSIGNED = True
    api = APIClient()
    with TestCase.captureOnCommitCallbacks(execute=True):
        api.post("/api/v1/webhooks/stripe", _stripe_event("evt_q2"), format="json")
        again = api.post("/api/v1/webhooks/stripe", _stripe_event("evt_q2"), format="json")
    assert again.json()["data"]["duplicate"] is True
    assert EngineRun.objects.filter(engine="payment.process_event").count() == 1


# ── Task 8: service page view counter ───────────────────────────────────────────
def test_service_page_adds_one_view_per_request_and_not_for_unpublished():
    from apps.marketplace.models import Service, ServiceStatus
    from apps.talent.models import Provider

    owner = UserFactory(role="freelancer")
    provider = Provider.objects.create(
        owner_user=owner, provider_type="freelancer", slug="v-prov", name="V"
    )
    live = Service.objects.create(
        provider=provider, slug="v-live", title="Live", status=ServiceStatus.PUBLISHED
    )
    draft = Service.objects.create(
        provider=provider, slug="v-draft", title="Draft", status=ServiceStatus.DRAFT
    )
    api = APIClient()
    start = Service.objects.get(pk=live.pk).views
    for _ in range(3):
        assert api.get("/api/v1/offerings/service/v-live").status_code == 200
    assert Service.objects.get(pk=live.pk).views == start + 3
    assert api.get("/api/v1/offerings/service/v-draft").status_code == 404
    assert Service.objects.get(pk=draft.pk).views == 0


# ── Task 1.2 / 9.1: restart policy and backup files ─────────────────────────────
def test_every_long_running_compose_service_restarts_unless_stopped():
    yaml = pytest.importorskip("yaml")
    services = yaml.safe_load((REPO / "docker-compose.yml").read_text())["services"]
    missing = [n for n, s in services.items() if "restart" not in s and not s.get("profiles")]
    assert missing == [], f"no restart policy: {missing}"
    assert all(s["restart"] == "unless-stopped" for s in services.values() if "restart" in s)


def test_backup_retention_rule_is_30_days_and_timer_runs_daily():
    rule = json.loads((REPO / "deploy" / "backup-lifecycle.json").read_text())["Rules"][0]
    assert rule["Status"] == "Enabled" and rule["Expiration"]["Days"] == 30
    timer = (REPO / "deploy" / "systemd" / "usam-backup.timer").read_text()
    assert "OnCalendar=*-*-* 03:15:00" in timer and "Persistent=true" in timer
    service = (REPO / "deploy" / "systemd" / "usam-backup.service").read_text()
    assert "deploy/backup.sh" in service and "EnvironmentFile=" in service
