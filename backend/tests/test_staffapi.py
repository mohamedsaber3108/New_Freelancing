"""FRL-ADM-01: read-only staff API (users, briefs, contracts, disputes, audit)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import mfa
from apps.accounts.models import MfaDevice, Role, VerificationCase
from apps.core.models import AuditLog
from apps.engagement.models import ClientRequest, ContractRecord, Dispute
from apps.finance import ledger
from apps.finance.models import LedgerAccount, LedgerEntry
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

BASE = "/api/v1/staff/"
NAMES = ["users", "briefs", "contracts", "disputes", "audit"]


def _client(user=None):
    c = APIClient()
    if user is not None:
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _staff(**kw):
    kw.setdefault("role", Role.PLATFORM_ADMIN)
    return UserFactory(is_staff=True, **kw)


@pytest.fixture
def data():
    owner = UserFactory(email="owner@usam.test")
    brief = ClientRequest.objects.create(
        owner_user=owner, reference="BR-1", title="Logo design", status="draft"
    )
    ClientRequest.objects.create(owner_user=owner, reference="BR-2", title="API", status="quoted")
    contract = ContractRecord.objects.create(
        owner_user=owner, reference="CT-1", title="Fixed", status="active", is_signed=True
    )
    dispute = Dispute.objects.create(opened_by=owner, reason="late", status="open")
    return {"owner": owner, "brief": brief, "contract": contract, "dispute": dispute}


@pytest.mark.parametrize("name", NAMES)
def test_anonymous_is_401(name):
    assert _client().get(BASE + name).status_code == 401


@pytest.mark.parametrize("name", NAMES)
def test_non_staff_is_403(name):
    # platform_admin role but not is_staff
    assert _client(UserFactory(role=Role.PLATFORM_ADMIN)).get(BASE + name).status_code == 403
    assert _client(UserFactory()).get(BASE + name).status_code == 403


@pytest.mark.parametrize("name", NAMES)
def test_staff_without_permission_is_403(name):
    staff = _staff(role=Role.INDIVIDUAL_CLIENT)
    assert _client(staff).get(BASE + name).status_code == 403
    # a superuser with an ordinary role is not a universal key either
    root = UserFactory(is_staff=True, is_superuser=True, role=Role.INDIVIDUAL_CLIENT)
    assert _client(root).get(BASE + name).status_code == 403


@pytest.mark.parametrize("name", NAMES)
def test_staff_with_permission_gets_200_and_audit_row(name, data):
    staff = _staff()
    resp = _client(staff).get(BASE + name)
    assert resp.status_code == 200
    assert "results" in resp.data
    row = AuditLog.objects.get(action=f"staff.{name}.list", actor_id=str(staff.uuid))
    assert row.actor_type == "user"
    assert row.after["count"] == resp.data["count"]


@pytest.mark.parametrize(
    "name,key",
    [("briefs", "brief"), ("contracts", "contract"), ("disputes", "dispute")],
)
def test_detail_200_and_audit_row(name, key, data):
    staff = _staff()
    obj = data[key]
    resp = _client(staff).get(f"{BASE}{name}/{obj.uuid}")
    assert resp.status_code == 200
    assert resp.data["uuid"] == str(obj.uuid)
    assert AuditLog.objects.filter(
        action=f"staff.{name}.read", actor_id=str(staff.uuid), resource_id=str(obj.uuid)
    ).exists()


def test_user_detail_and_bad_uuid(data):
    staff = _staff()
    client = _client(staff)
    assert client.get(f"{BASE}users/{data['owner'].uuid}").status_code == 200
    assert client.get(f"{BASE}users/not-a-uuid").status_code == 404
    assert client.get(f"{BASE}users/00000000-0000-0000-0000-000000000000").status_code == 404


def test_detail_denied_for_staff_without_permission(data):
    staff = _staff(role=Role.INDIVIDUAL_CLIENT)
    assert _client(staff).get(f"{BASE}briefs/{data['brief'].uuid}").status_code == 403
    assert not AuditLog.objects.filter(action="staff.briefs.read").exists()


def test_user_payload_has_no_secret_fields(data):
    staff = _staff()
    body = _client(staff).get(BASE + "users").content.decode()
    for banned in ("password", "secret", "otp", "mfa", "recovery"):
        assert banned not in body


def test_write_methods_not_allowed(data):
    client = _client(_staff())
    assert client.post(BASE + "users", {}, format="json").status_code == 405
    assert client.delete(f"{BASE}briefs/{data['brief'].uuid}").status_code == 405


def test_page_size_is_capped():
    AuditLog.objects.bulk_create([AuditLog(action="x.y") for _ in range(60)])
    resp = _client(_staff()).get(BASE + "audit?page_size=1000")
    assert resp.status_code == 200
    assert len(resp.data["results"]) == 50
    assert resp.data["count"] >= 60


def test_filters(data):
    client = _client(_staff())
    assert client.get(BASE + "briefs?status=quoted").data["count"] == 1
    assert client.get(BASE + "briefs?q=logo").data["count"] == 1
    assert client.get(f"{BASE}briefs?owner={data['owner'].uuid}").data["count"] == 2
    assert client.get(BASE + "briefs?owner=bad").status_code == 400
    assert client.get(BASE + "contracts?is_signed=false").data["count"] == 0
    assert client.get(BASE + "disputes?status=open").data["count"] == 1
    assert client.get(BASE + "users?q=owner@usam").data["count"] == 1
    assert client.get(BASE + "users?role=platform_admin&is_staff=true").data["count"] == 1


def test_audit_search_by_actor_action_date(data):
    staff = _staff()
    client = _client(staff)
    client.get(BASE + "users")
    actor = client.get(f"{BASE}audit?actor={staff.uuid}")
    assert actor.status_code == 200 and actor.data["count"] >= 1
    assert all(r["actor_id"] == str(staff.uuid) for r in actor.data["results"])
    by_action = client.get(BASE + "audit?action=staff.users")
    assert by_action.data["count"] >= 1
    today = timezone.now().date().isoformat()
    assert client.get(f"{BASE}audit?date_from={today}&date_to={today}").data["count"] >= 1
    assert client.get(BASE + "audit?date_from=2999-01-01").data["count"] == 0
    assert client.get(BASE + "audit?date_from=yesterday").status_code == 400


def test_audit_row_has_filter_names_not_values(data):
    staff = _staff()
    _client(staff).get(BASE + "users?q=owner@usam.test")
    row = AuditLog.objects.get(action="staff.users.list")
    assert row.after["filters"] == ["q"]
    assert "owner@usam.test" not in str(row.after)


def test_mfa_required_blocks_unenrolled_staff(settings, data):
    settings.STAFF_MFA_REQUIRED = True
    staff = _staff()
    assert _client(staff).get(BASE + "users").status_code == 403
    MfaDevice.objects.create(user=staff, secret_enc="x", confirmed_at=timezone.now())
    # enrolled, but the token has no mfa claim (session got without the second factor)
    assert _client(staff).get(BASE + "users").status_code == 403
    refresh = RefreshToken.for_user(staff)
    refresh[mfa.TOKEN_CLAIM] = True  # the access token inherits the claim
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    assert client.get(BASE + "users").status_code == 200


def test_mfa_flag_off_ignores_claim_and_enrolment(settings, data):
    settings.STAFF_MFA_REQUIRED = False
    assert _client(_staff()).get(BASE + "users").status_code == 200


def test_each_detail_read_writes_exactly_one_audit_row(data):
    staff = _staff()
    client = _client(staff)
    url = f"{BASE}briefs/{data['brief'].uuid}"
    for n in (1, 2):
        assert client.get(url).status_code == 200
        assert AuditLog.objects.filter(action="staff.briefs.read").count() == n


METRICS = BASE + "metrics/"


@pytest.fixture
def metrics_data():
    owner = UserFactory()
    for n, status in enumerate(["draft", "quoted", "in_delivery", "closed"]):
        ClientRequest.objects.create(owner_user=owner, reference=f"M-{n}", title="t", status=status)
    for n, status in enumerate(["active", "active", "draft"]):
        ContractRecord.objects.create(
            owner_user=owner, reference=f"C-{n}", title="t", status=status
        )
    for status in ["open", "mediation", "resolved"]:
        Dispute.objects.create(opened_by=owner, reason="r", status=status)
    for tier, status in [("basic", "pending"), ("identity", "pending"), ("skill", "verified")]:
        VerificationCase.objects.create(user=owner, tier=tier, status=status)
    ledger.fund_escrow("E-1", payer_user=owner, amount=Decimal("100.00"))
    ledger.fund_escrow("E-2", payer_user=owner, amount=Decimal("50.25"))
    earnings = ledger.get_account("provider_earnings", "liability", user=owner)
    ledger.post(
        "PO-1",
        [
            (earnings, Decimal("20.00"), Decimal("0.00")),
            (ledger.get_account("escrow", "asset"), Decimal("0.00"), Decimal("20.00")),
        ],
        kind="payout",
    )
    return owner


def _by_key(resp):
    return {m["key"]: m for m in resp.data["metrics"]}


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
def test_metrics_has_no_write_route(method):
    client = _client(_staff())
    assert getattr(client, method)(METRICS, {}, format="json").status_code == 405


def test_metrics_401_403_200(metrics_data):
    assert _client().get(METRICS).status_code == 401
    assert _client(UserFactory(role=Role.PLATFORM_ADMIN)).get(METRICS).status_code == 403
    assert _client(_staff(role=Role.INDIVIDUAL_CLIENT)).get(METRICS).status_code == 403
    assert _client(_staff()).get(METRICS).status_code == 200


def test_metrics_fixed_dataset_gives_fixed_numbers(metrics_data):
    got = _by_key(_client(_staff()).get(METRICS))
    assert list(got) == [
        "open_briefs",
        "active_contracts",
        "open_disputes",
        "verification_queue",
        "escrow_held",
    ]
    assert got["open_briefs"]["value"] == 2
    assert got["active_contracts"]["value"] == 2
    assert got["open_disputes"]["value"] == 2
    assert got["verification_queue"]["value"] == 2
    assert got["escrow_held"]["value"] == "130.25"
    assert got["escrow_held"]["unit"] == "USD"
    for m in got.values():
        assert m["definition"] and m["as_of"]


def test_metrics_empty_database_is_zero_and_escrow_none_held():
    got = _by_key(_client(_staff()).get(METRICS))
    assert [got[k]["value"] for k in list(got)[:4]] == [0, 0, 0, 0]
    assert got["escrow_held"]["value"] is None
    assert got["escrow_held"]["reason"] == "none held"
    assert got["escrow_held"]["unit"] is None


def test_a_second_platform_escrow_account_in_another_currency_is_refused(metrics_data):
    """There is one platform escrow account (finance 0016, unique on code + owner), so the
    view's "more than one currency" branch is now a guard that cannot be reached from data.
    The mixed-currency case this test used to build is refused by the database instead."""
    from django.db import IntegrityError, transaction

    with pytest.raises(IntegrityError), transaction.atomic():
        LedgerAccount.objects.create(code="escrow", type="asset", currency="EUR")
    escrow = _by_key(_client(_staff()).get(METRICS))["escrow_held"]
    assert escrow["value"] is not None and escrow["reason"] is None


def test_metrics_writes_one_audit_row_and_no_other_change(metrics_data):
    staff = _staff()
    before = LedgerEntry.objects.count()
    assert _client(staff).get(METRICS).status_code == 200
    assert (
        AuditLog.objects.filter(action="staff.metrics.read", actor_id=str(staff.uuid)).count() == 1
    )
    assert LedgerEntry.objects.count() == before


def test_metrics_denied_writes_no_audit_row(metrics_data):
    _client(_staff(role=Role.INDIVIDUAL_CLIENT)).get(METRICS)
    assert not AuditLog.objects.filter(action="staff.metrics.read").exists()


def test_metrics_mfa_required_blocks_unenrolled_staff(settings, metrics_data):
    settings.STAFF_MFA_REQUIRED = True
    assert _client(_staff()).get(METRICS).status_code == 403


def test_metrics_query_count_is_bounded(metrics_data, django_assert_max_num_queries):
    client = _client(_staff())
    with django_assert_max_num_queries(10):
        assert client.get(METRICS).status_code == 200


def test_list_query_count_is_bounded(data, django_assert_max_num_queries):
    client = _client(_staff())
    with django_assert_max_num_queries(12):
        assert client.get(BASE + "briefs").status_code == 200
