"""Spec 12: admin control centre (guard, maker/checker, finance console, flags, config, audit
export, support inbox, help centre, MFA status)."""

from __future__ import annotations

import csv
import io
from datetime import timedelta
from decimal import Decimal

import pytest
from django.conf import settings as dj_settings
from django.core import checks
from django.urls import get_resolver
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import mfa, step_up
from apps.accounts.models import MfaDevice, Role
from apps.billing.models import PayoutBatch
from apps.core import flags
from apps.core.models import AuditLog, MakerChecker
from apps.core.staff_actions import SENSITIVE_ATTR
from apps.finance import governance
from apps.finance.models import FeeSchedule, RefundCase
from apps.helpcentre import services as help_services
from apps.helpcentre.models import ArticleStatus, HelpArticle
from apps.platform import support
from apps.platform.models import SupportTicket
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db
S = "/api/v1/staff/"


@pytest.fixture(autouse=True)
def _fresh_throttle_cache():
    """User ids repeat between tests (rolled-back DB), so throttle counters must not carry over."""
    from django.core.cache import cache

    cache.clear()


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


def _data(resp):
    return resp.json()["data"] if "data" in resp.json() else resp.json()


# ── Task 1: the guard ────────────────────────────────────────────────────────────
def _handlers():
    """Every (view class, method) reachable by URL that only staff can call and that writes."""
    from rest_framework.views import APIView

    from apps.legal.permissions import HasPlatformPermission
    from apps.staffapi.permissions import IsStaffWithPermission

    seen = {}

    def walk(patterns, prefix=""):
        for p in patterns:
            if hasattr(p, "url_patterns"):
                walk(p.url_patterns, prefix + str(p.pattern))
            else:
                cls = getattr(p.callback, "cls", None) or getattr(p.callback, "view_class", None)
                if cls and issubclass(cls, APIView):
                    seen.setdefault(cls, prefix + str(p.pattern))

    walk(get_resolver().url_patterns)
    staff_classes = (IsStaffWithPermission, HasPlatformPermission)
    for cls, path in seen.items():
        gates = [g for g in getattr(cls, "permission_classes", []) if isinstance(g, type)]
        if not any(issubclass(g, staff_classes) for g in gates):
            continue
        for method in ("post", "put", "patch", "delete"):
            if hasattr(cls, method):
                yield cls, method, path


# Spec 09 owns the dispute desk: its AI summary call is not changed here.
NOT_WRAPPED = {"apps.ai.views.StaffDisputeSummaryView"}


def test_every_staff_write_endpoint_is_wrapped_by_sensitive():
    unwrapped = []
    count = 0
    for cls, method, path in _handlers():
        count += 1
        name = f"{cls.__module__}.{cls.__name__}"
        if name in NOT_WRAPPED:
            continue
        if not hasattr(getattr(cls, method), SENSITIVE_ATTR):
            unwrapped.append(f"{name}.{method} ({path})")
    assert count >= 20, "the walker found too few staff write endpoints"
    assert unwrapped == []


def test_guard_needs_step_up_reason_and_writes_before_after():
    staff, target = _staff(), UserFactory(role=Role.FREELANCER)
    url = f"{S}users/{target.uuid}/suspend"
    r = _client(staff).post(url, {"reason": "fraud"}, format="json")
    assert r.status_code == 403 and r.json()["code"] == "STEP_UP_REQUIRED"
    assert _client(staff, True).post(url, {}, format="json").status_code == 400
    assert _client(staff, True).post(url, {"reason": "fraud"}, format="json").status_code == 200
    row = AuditLog.objects.get(action="staff.users.suspend")
    assert row.before["status"] == "active" and row.after["status"] == "suspended"
    assert row.reason == "fraud" and row.actor_id == str(staff.uuid)


def test_guard_refuses_a_role_without_the_permission(settings):
    weak = _staff(role=Role.INDIVIDUAL_CLIENT)
    r = _client(weak, True).post(
        f"{S}finance/payout-batches/build", {"reason": "weekly"}, format="json"
    )
    assert r.status_code == 403
    assert not AuditLog.objects.filter(action__startswith="staff.finance").exists()


def test_guard_enforces_the_mfa_claim_when_on(settings):
    settings.STAFF_MFA_REQUIRED = True
    r = _client(_staff(), True).post(
        f"{S}finance/payout-batches/build", {"reason": "weekly"}, format="json"
    )
    assert r.status_code == 403 and "MFA" in r.json()["message"]


def test_a_failed_action_writes_no_audit_row():
    staff = _staff()
    r = _client(staff, True).post(
        f"{S}finance/payout-batches/{PayoutBatch.objects.create(status='paid').uuid}/approve",
        {"reason": "ok"},
        format="json",
    )
    assert r.status_code == 409
    assert not AuditLog.objects.filter(action="staff.finance.payout_batch.approve").exists()


# ── Task 1: MFA stays off by default, with a warning and a status page ──────────────
def test_staff_mfa_default_is_off_and_startup_warns():
    from apps.staffapi.apps import check_staff_mfa_off

    assert dj_settings.STAFF_MFA_REQUIRED is False
    warnings = check_staff_mfa_off()
    assert warnings and warnings[0].id == "staffapi.W001"
    assert isinstance(warnings[0], checks.Warning)


def test_staff_mfa_check_is_silent_when_on(settings):
    from apps.staffapi.apps import check_staff_mfa_off

    settings.STAFF_MFA_REQUIRED = True
    assert check_staff_mfa_off() == []


def test_mfa_status_lists_who_is_not_enrolled():
    admin, other = _staff(), _staff()
    MfaDevice.objects.create(user=other, secret_enc="x", confirmed_at=timezone.now())
    body = _data(_client(admin).get(S + "mfa-status"))
    by_email = {r["email"]: r["enrolled"] for r in body["staff"]}
    assert by_email[other.email] is True and by_email[admin.email] is False
    assert body["unenrolled"] == 1 and body["readyToRequire"] is False and body["required"] is False
    assert _client(UserFactory(role=Role.PLATFORM_ADMIN)).get(S + "mfa-status").status_code == 403
    assert mfa.applies_to(admin) is False  # reading the page does not turn anything on


# ── Task 3: maker / checker ──────────────────────────────────────────────────────
def _approved_refund():
    case = RefundCase.objects.create(user=UserFactory(), amount_requested=Decimal("100"))
    governance.evaluate_refund(case, "before_work")
    case.refresh_from_db()
    assert case.status == "approved"
    return case


def _request_execution(maker, case):
    r = _client(maker, True).post(
        f"/api/v1/refunds/{case.uuid}/execute", {"reason": "client asked"}, format="json"
    )
    assert r.status_code == 202, r.content
    return MakerChecker.objects.get(resource_id=str(case.uuid))


def test_refund_needs_a_second_approver_and_money_moves_only_then():
    maker, checker, case = _staff(), _staff(), _approved_refund()
    row = _request_execution(maker, case)
    case.refresh_from_db()
    assert case.status == "approved" and row.status == "pending"
    url = f"{S}finance/approvals/{row.uuid}/decision"
    body = {"decision": "approve", "reason": "checked the order"}
    # The maker cannot approve their own request; neither can a caller without step-up.
    assert _client(maker, True).post(url, body, format="json").status_code == 403
    assert _client(checker).post(url, body, format="json").status_code == 403
    case.refresh_from_db()
    assert case.status == "approved"
    ok = _client(checker, True).post(url, body, format="json")
    assert ok.status_code == 200, ok.content
    case.refresh_from_db()
    row.refresh_from_db()
    assert case.status == "refunded" and row.status == "executed" and row.checker == checker
    audit = AuditLog.objects.get(action="staff.finance.approval.decide")
    assert audit.before["maker"] == maker.email and audit.after["status"] == "executed"
    # Deciding twice is refused.
    assert _client(checker, True).post(url, body, format="json").status_code == 409


def test_rejected_request_moves_no_money_and_one_pending_request_per_refund():
    maker, checker, case = _staff(), _staff(), _approved_refund()
    row = _request_execution(maker, case)
    again = _client(_staff(), True).post(
        f"/api/v1/refunds/{case.uuid}/execute", {"reason": "dup"}, format="json"
    )
    assert again.status_code == 409
    r = _client(checker, True).post(
        f"{S}finance/approvals/{row.uuid}/decision",
        {"decision": "reject", "reason": "wrong amount"},
        format="json",
    )
    assert r.status_code == 200
    case.refresh_from_db()
    row.refresh_from_db()
    assert case.status == "approved" and row.status == "rejected"


def test_unapproved_refund_cannot_be_requested():
    case = RefundCase.objects.create(user=UserFactory(), amount_requested=Decimal("10"))
    r = _client(_staff(), True).post(
        f"/api/v1/refunds/{case.uuid}/execute", {"reason": "x"}, format="json"
    )
    assert r.status_code == 409 and not MakerChecker.objects.exists()


def test_maker_checker_table_refuses_same_person_even_in_the_database():
    from django.db import IntegrityError, transaction

    u = _staff()
    with pytest.raises(IntegrityError), transaction.atomic():
        MakerChecker.objects.create(action="refund.execute", maker=u, checker=u)


def test_payout_batch_checker_must_differ_from_maker_and_each_step_audits():
    maker, checker = _staff(), _staff()
    built = _client(maker, True).post(
        S + "finance/payout-batches/build", {"reason": "weekly run"}, format="json"
    )
    assert built.status_code == 201
    batch = PayoutBatch.objects.get(uuid=built.json()["data"]["uuid"])
    base = f"{S}finance/payout-batches/{batch.uuid}/"
    body = {"reason": "numbers match"}
    assert _client(maker, True).post(base + "approve", body, format="json").status_code == 409
    assert _client(checker).post(base + "approve", body, format="json").status_code == 403
    assert _client(checker, True).post(base + "approve", body, format="json").status_code == 200
    exported = _client(checker, True).post(base + "export", body, format="json")
    assert exported.status_code == 200 and "csv" in _data(exported)
    paid = _client(checker, True).post(base + "paid", body, format="json")
    assert paid.status_code == 200
    batch.refresh_from_db()
    assert batch.status == "paid" and batch.checker == checker
    actions = set(AuditLog.objects.filter(action__startswith="staff.finance.payout_batch")
                  .values_list("action", flat=True))  # fmt: skip
    assert {"build", "approve", "export", "paid"} <= {a.rsplit(".", 1)[1] for a in actions}


def test_finance_reads_are_staff_only_and_flat_in_queries(django_assert_max_num_queries):
    for name in ("intents", "orders", "ledger", "mismatches", "refunds", "payout-batches",
                 "approvals"):  # fmt: skip
        assert _client().get(f"{S}finance/{name}").status_code == 401
        assert _client(UserFactory()).get(f"{S}finance/{name}").status_code == 403
    admin = _client(_staff())
    for _ in range(6):
        _approved_refund()
    with django_assert_max_num_queries(10):
        r = admin.get(S + "finance/refunds")
    assert r.status_code == 200 and r.data["count"] == 6
    for name in ("intents", "orders", "ledger", "mismatches", "payout-batches", "approvals"):
        assert admin.get(f"{S}finance/{name}").status_code == 200


# ── Task 5: flags ────────────────────────────────────────────────────────────────
def test_flag_list_shows_env_flags_read_only_and_switches_editable():
    rows = {r["key"]: r for r in _data(_client(_staff()).get(S + "flags"))["flags"]}
    assert rows["payments.gateway"]["editable"] is False
    assert rows["search.use_index"]["editable"] is True
    assert rows["realtime.message_notifications"]["kind"] == "switch"
    assert "PAYMOB_SECRET_KEY" not in str(rows)


def test_switch_override_changes_behaviour_is_audited_and_can_be_cleared(
    settings, django_capture_on_commit_callbacks
):
    # waffle clears its cache on commit; the test transaction never commits, so run those now.
    def post(client, url, body):
        with django_capture_on_commit_callbacks(execute=True):
            return client.post(url, body, format="json")

    settings.SEARCH_USE_INDEX = False
    staff = _staff()
    assert flags.is_on("search.use_index") is False
    url = S + "flags/search.use_index"
    assert post(_client(staff), url, {"value": True, "reason": "go"}).status_code == 403
    r = post(_client(staff, True), url, {"value": True, "reason": "pilot"})
    assert r.status_code == 200 and flags.is_on("search.use_index") is True
    row = AuditLog.objects.get(action="staff.flags.set")
    assert row.before["value"] is False and row.after["value"] is True and row.reason == "pilot"
    off = post(_client(staff, True), url, {"value": False, "reason": "rollback"})
    assert off.status_code == 200 and flags.is_on("search.use_index") is False
    settings.SEARCH_USE_INDEX = True  # clearing the override returns to the env value
    cleared = post(_client(staff, True), url, {"value": None, "reason": "env"})
    assert cleared.status_code == 200 and flags.is_on("search.use_index") is True


def test_env_only_flags_unknown_flags_and_missing_reason_are_refused():
    c = _client(_staff(), True)
    assert c.post(S + "flags/payments.gateway", {"value": True, "reason": "x"}, format="json"
                  ).status_code == 409  # fmt: skip
    assert (
        c.post(S + "flags/nope", {"value": True, "reason": "x"}, format="json").status_code == 404
    )
    assert c.post(S + "flags/search.use_index", {"value": True}, format="json").status_code == 400


def test_ai_engine_flag_toggles_only_when_a_model_adapter_is_set():
    from apps.ai.models import AIEngineConfig

    AIEngineConfig.objects.all().delete()
    AIEngineConfig.objects.create(engine="x.det", adapter="deterministic")
    AIEngineConfig.objects.create(engine="x.live", adapter="anthropic", model="m")
    c = _client(_staff(), True)
    det = c.post(S + "flags/ai.engine.x.det", {"value": True, "reason": "x"}, format="json")
    assert det.status_code == 409
    live = c.post(S + "flags/ai.engine.x.live", {"value": True, "reason": "x"}, format="json")
    assert live.status_code == 200
    assert AIEngineConfig.objects.get(engine="x.live").enabled is True
    assert AuditLog.objects.get(
        action="staff.flags.set", resource_type="ai_engine_config"
    ).after == {"enabled": True}


# ── Task 6: config ───────────────────────────────────────────────────────────────
def test_config_get_shows_limits_and_no_secrets():
    body = _data(_client(_staff()).get(S + "config"))
    assert "platform_fee_pct" in body["fees"]["values"] and "limits" in body["fees"]
    text = str(body)
    for secret in ("SECRET", "API_KEY", "HMAC", "PASSWORD"):
        assert secret not in text.upper().replace("SECRETS ARE NEVER", "")


@pytest.mark.parametrize(
    "payload",
    [
        {"platform_fee_pct": "-1"},
        {"platform_fee_pct": "51"},
        {"platform_fee_pct": "abc"},
        {"platform_fee_pct": "10.123"},
        {"auto_release_days": "0"},
        {"auto_release_days": "7.5"},
        {"warranty_days": "999"},
        {"payout_min_amount": "NaN"},
        {"secret_key": "x"},
    ],
)
def test_config_validation_refuses_bad_values(payload):
    seeded = FeeSchedule.objects.count()
    r = _client(_staff(), True).patch(S + "config", {**payload, "reason": "t"}, format="json")
    assert r.status_code == 400, payload
    assert FeeSchedule.objects.count() == seeded


def test_config_save_makes_a_new_version_and_audits_before_after():
    FeeSchedule.objects.all().delete()
    FeeSchedule.objects.create(name="default", platform_fee_pct=Decimal("10.00"))
    staff = _staff()
    assert _client(staff).patch(S + "config", {"platform_fee_pct": "12", "reason": "x"},
                                format="json").status_code == 403  # fmt: skip
    r = _client(staff, True).patch(
        S + "config", {"platform_fee_pct": "12.50", "auto_release_days": 10, "reason": "Q1"},
        format="json",
    )  # fmt: skip
    assert r.status_code == 200, r.content
    active = FeeSchedule.active()
    assert active.platform_fee_pct == Decimal("12.50") and active.auto_release_days == 10
    assert (
        FeeSchedule.objects.count() == 2 and FeeSchedule.objects.filter(is_active=True).count() == 1
    )
    row = AuditLog.objects.get(action="staff.config.fees.update")
    assert row.before["platform_fee_pct"] == "10.00" and row.after["platform_fee_pct"] == "12.50"
    assert row.reason == "Q1"


# ── Task 7: audit viewer and export ──────────────────────────────────────────────
def test_audit_filters_and_export_needs_step_up_and_is_audited():
    staff = _staff()
    AuditLog.objects.create(action="x.a", resource_type="thing", resource_id="1", reason="=cmd()")
    AuditLog.objects.create(action="y.b", resource_type="other", resource_id="2",
                            before={"secret": "s"}, after={"email": "a@b.c"}, ip="10.0.0.1")  # fmt: skip
    assert _client(staff).get(S + "audit?resource_id=1").data["count"] == 1
    assert _client(staff).get(S + "audit/export").status_code == 403
    r = _client(staff, True).get(S + "audit/export?action=x.")
    assert r.status_code == 200 and r.json()["data"]["filename"].endswith(".csv")
    rows = list(csv.reader(io.StringIO(_data(r)["csv"])))
    assert rows[0][3] == "action" and len(rows) == 2
    assert rows[1][7] == "'=cmd()"  # a formula is not left live in a spreadsheet
    everything = _data(_client(staff, True).get(S + "audit/export"))["csv"]
    assert "10.0.0.1" not in everything and "a@b.c" not in everything and "secret" not in everything
    log = AuditLog.objects.filter(action="staff.audit.export").order_by("created_at", "pk").first()
    assert log.after["filters"] == ["action"] and log.after["count"] == 1
    assert (
        _client(UserFactory(role=Role.INDIVIDUAL_CLIENT, is_staff=True), True)
        .get(S + "audit/export")
        .status_code
        == 403
    )


# ── Task 9: support inbox ────────────────────────────────────────────────────────
def _ticket(priority="normal", age_h=0, **kw):
    t = SupportTicket.objects.create(user=UserFactory(), subject="Help", priority=priority, **kw)
    created = timezone.now() - timedelta(hours=age_h)
    t.first_response_due_at, t.resolution_due_at = support.due_times(priority, created)
    t.save()
    SupportTicket.objects.filter(pk=t.pk).update(created_at=created)
    t.refresh_from_db()
    return t


def test_sla_states_move_from_ok_to_due_soon_to_breached_and_stop_when_met():
    now = timezone.now()
    ok, soon, late = _ticket(age_h=1), _ticket(age_h=19), _ticket(age_h=25)  # normal: 24 h reply
    assert support.sla_state(ok, now)["firstResponse"] == "ok"
    assert support.sla_state(soon, now)["firstResponse"] == "due_soon"
    assert support.sla_state(late, now)["firstResponse"] == "breached"
    support.reply(late, "hi", now - timedelta(hours=2))  # answered at hour 23: on time
    assert support.sla_state(late, now)["firstResponse"] == "met"


def test_priority_sets_the_due_time_and_customer_cannot_pick_a_made_up_one():
    from apps.platform import projections

    t = projections.open_ticket(UserFactory(), {"subject": "s", "priority": "mega", "body": "b"})
    row = SupportTicket.objects.get(uuid=t["id"])
    assert row.priority == "normal"
    assert row.first_response_due_at - row.created_at <= timedelta(hours=24, seconds=2)
    urgent = projections.open_ticket(UserFactory(), {"subject": "s", "priority": "urgent"})
    due = SupportTicket.objects.get(uuid=urgent["id"])
    assert due.resolution_due_at - due.created_at <= timedelta(hours=4, seconds=2)


def test_inbox_lists_filters_and_is_staff_only(django_assert_max_num_queries):
    a, b = _ticket("urgent", age_h=5), _ticket("low")
    for _ in range(8):
        _ticket()
    staff = _staff()
    assert _client().get(S + "support/tickets").status_code == 401
    assert _client(UserFactory()).get(S + "support/tickets").status_code == 403
    with django_assert_max_num_queries(8):
        r = _client(staff).get(S + "support/tickets?page_size=50")
    assert r.data["count"] == 10
    breached = _client(staff).get(S + "support/tickets?sla=breached").data["results"]
    assert [t["uuid"] for t in breached] == [str(a.uuid)]
    assert _client(staff).get(S + "support/tickets?priority=low").data["count"] == 1
    detail = _client(staff).get(f"{S}support/tickets/{b.uuid}")
    assert detail.status_code == 200 and "messages" in detail.data


def test_reply_assign_status_priority_each_audit_and_reply_text_stays_out_of_audit():
    staff, t = _staff(), _ticket()
    c = _client(staff)
    base = f"{S}support/tickets/{t.uuid}/"
    assert c.post(base + "assign", {"assign": True}, format="json").status_code == 200
    r = c.post(base + "reply", {"body": "We are on it. Card 4111 1111 1111 1111?"}, format="json")
    assert r.status_code == 200
    t.refresh_from_db()
    assert t.assignee == staff and t.first_response_at is not None
    assert t.messages[-1]["author"] == "USAM Support" and staff.email not in str(t.messages)
    assert c.post(base + "priority", {"priority": "urgent"}, format="json").status_code == 200
    t.refresh_from_db()
    assert t.resolution_due_at - t.created_at == timedelta(hours=4)
    assert c.post(base + "status", {"status": "resolved", "resolution": "done"},
                  format="json").status_code == 200  # fmt: skip
    t.refresh_from_db()
    assert t.resolved_at is not None
    assert c.post(base + "reply", {"body": "late"}, format="json").status_code == 409
    assert c.post(base + "status", {"status": "open"}, format="json").status_code == 200
    t.refresh_from_db()
    assert t.resolved_at is None
    names = set(AuditLog.objects.filter(action__startswith="staff.support.ticket")
                .values_list("action", flat=True))  # fmt: skip
    assert names == {f"staff.support.ticket.{a}" for a in ("assign", "reply", "priority", "status")}
    assert "4111" not in str(list(AuditLog.objects.values_list("after", flat=True)))
    assert c.post(base + "status", {"status": "bogus"}, format="json").status_code == 400


def test_customer_cannot_use_the_staff_inbox():
    t = _ticket()
    c = _client(t.user)
    assert c.get(f"{S}support/tickets/{t.uuid}").status_code == 403
    assert (
        c.post(f"{S}support/tickets/{t.uuid}/reply", {"body": "x"}, format="json").status_code
        == 403
    )


# ── Task 8: help centre and homepage metrics ─────────────────────────────────────
def _article(**kw):
    kw.setdefault("slug", "escrow")
    kw.setdefault("title_en", "How escrow works")
    kw.setdefault("body_en", "Funds are held until you accept.")
    return HelpArticle.objects.create(**kw)


def test_new_article_is_a_draft_and_status_cannot_be_set_by_the_request():
    staff = _staff()
    r = _client(staff).post(
        S + "help/articles/create",
        {"slug": "a", "title_en": "A", "body_en": "b", "status": "published", "source": "ai"},
        format="json",
    )
    assert r.status_code == 201
    a = HelpArticle.objects.get(slug="a")
    assert a.status == "draft" and a.source == "human" and a.created_by == staff
    patch = _client(staff).patch(f"{S}help/articles/{a.uuid}/edit", {"status": "published",
                                 "title_en": "B"}, format="json")  # fmt: skip
    a.refresh_from_db()
    assert patch.status_code == 200 and a.status == "draft" and a.title_en == "B"
    assert AuditLog.objects.get(action="staff.help_articles.update").before["title_en"] == "A"


def test_ai_draft_stays_hidden_until_a_human_publishes():
    draft = help_services.create_ai_draft(slug="ai", category="x", title_en="T", body_en="B")
    assert draft.status == "draft" and draft.source == "ai"
    anon = APIClient()
    assert anon.get("/api/v1/help/articles").json()["data"]["articles"] == []
    assert anon.get("/api/v1/help/articles/ai").status_code == 404
    with pytest.raises(PermissionError):
        draft.publish(UserFactory())  # not staff
    with pytest.raises(PermissionError):
        draft.publish(None)
    staff = _staff()
    assert _client(UserFactory(role=Role.INDIVIDUAL_CLIENT)).post(
        f"{S}help/articles/{draft.uuid}/publish").status_code == 403  # fmt: skip
    assert _client(staff).post(f"{S}help/articles/{draft.uuid}/publish").status_code == 200
    draft.refresh_from_db()
    assert draft.status == "published" and draft.published_by == staff and draft.source == "ai"
    assert anon.get("/api/v1/help/articles/ai").status_code == 200
    assert [a["slug"] for a in anon.get("/api/v1/help/articles").json()["data"]["articles"]] == [
        "ai"
    ]
    row = AuditLog.objects.get(action="staff.help_articles.publish")
    assert row.before == {"status": "draft"} and row.after["status"] == "published"


def test_database_refuses_a_published_row_with_no_publisher():
    from django.db import IntegrityError, transaction

    with pytest.raises(IntegrityError), transaction.atomic():
        _article(status="published")


def test_publish_needs_english_title_and_body_and_unpublish_hides_it():
    staff = _staff()
    empty = _article(slug="e", body_en="")
    assert _client(staff).post(f"{S}help/articles/{empty.uuid}/publish").status_code == 400
    ok = _article(slug="ok")
    c = _client(staff)
    assert c.post(f"{S}help/articles/{ok.uuid}/publish").status_code == 200
    assert c.post(f"{S}help/articles/{ok.uuid}/publish").status_code == 409
    assert c.post(f"{S}help/articles/{ok.uuid}/unpublish").status_code == 200
    assert APIClient().get("/api/v1/help/articles/ok").status_code == 404


def test_homepage_metrics_are_hidden_below_the_minimum_sample(settings, monkeypatch):
    settings.HOMEPAGE_METRICS_MIN_SAMPLE = 30
    monkeypatch.setattr(help_services, "_counts",
                        lambda: {"published_services": 29, "verified_providers": 30,
                                 "milestones_released": 0})  # fmt: skip
    body = help_services.homepage_metrics(use_cache=False)
    assert [m["key"] for m in body["metrics"]] == ["verified_providers"]
    assert body["metrics"][0]["value"] == 30 and body["minSample"] == 30
    monkeypatch.setattr(help_services, "_counts", lambda: {"published_services": 5})
    assert help_services.homepage_metrics(use_cache=False)["metrics"] == []


def test_homepage_metrics_endpoint_is_public_and_empty_on_an_empty_platform():
    from django.core.cache import cache

    cache.clear()
    r = APIClient().get("/api/v1/public/homepage-metrics")
    assert r.status_code == 200 and r.json()["data"]["metrics"] == []
