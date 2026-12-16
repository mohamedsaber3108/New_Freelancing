"""Spec 11 task 9: approval policies, budgets, private pool, spend analytics, consolidated invoice."""

from datetime import date
from decimal import Decimal
from unittest import mock

import pytest

from apps.engagement.models import Milestone, Project
from apps.finance import ledger
from apps.finance.models import Invoice, PaymentIntent
from apps.organizations import business
from apps.organizations.management_views import _seed_org_roles
from apps.organizations.models import (
    ApprovalPolicy,
    ApprovalRequest,
    Budget,
    Membership,
    Organization,
    PrivatePoolEntry,
)
from apps.talent.models import Provider
from tests.factories import UserFactory
from tests.payments_helpers import auth

API = "/api/v1"


@pytest.fixture
def org(db):
    owner = UserFactory()
    o = Organization.objects.create(name="Acme", owner=owner)
    _seed_org_roles(o)
    roles = {r.key: r for r in o.roles.all()}

    def member(role):
        u = owner if role == "owner" else UserFactory()
        Membership.objects.create(user=u, organization=o, role=roles[role])
        return u

    o.users = {k: member(k) for k in ("owner", "finance", "member")}
    return o


@pytest.fixture
def project(org):
    provider = Provider.objects.create(
        owner_user=UserFactory(), provider_type="freelancer", slug="pp", name="Ada Dev"
    )
    return Project.objects.create(
        organization=org,
        client_user=org.users["owner"],
        provider=provider,
        provider_name="Ada Dev",
        reference="PRJ-O1",
        name="Brand site",
        engagement_type="service",
        currency="EGP",
        budget_amount=Decimal("5000"),
    )


def _ms(project, amount="1000.00", payment="unfunded"):
    return Milestone.objects.create(
        project=project, name="M1", amount=Decimal(amount), currency="EGP", payment=payment
    )


def _spend(project, ms, ref="PAY-1"):
    """A milestone payment that settled and was posted to the ledger."""
    PaymentIntent.objects.create(
        reference=ref,
        user=project.client_user,
        amount=ms.amount,
        currency=ms.currency,
        status="succeeded",
        milestone_uuid=ms.uuid,
    )
    ledger.fund_escrow(ref, payer_user=project.client_user, amount=ms.amount, currency="EGP")


def _policy(org, threshold="500", roles=("finance",)):
    return ApprovalPolicy.objects.create(
        organization=org, threshold=Decimal(threshold), currency="EGP", approver_roles=list(roles)
    )


def _fund(client, ms):
    return client.post(
        f"{API}/finance/milestones/fund", {"milestoneId": str(ms.uuid)}, format="json"
    )


# ── policies and approvals ───────────────────────────────────────────────────────────────
class TestApprovals:
    def test_owner_creates_policy_member_cannot(self, org):
        body = {"threshold": "500", "currency": "EGP", "approverRoles": ["finance"]}
        url = f"{API}/organizations/{org.uuid}/approval-policies"
        assert auth(org.users["member"]).post(url, body, format="json").status_code == 403
        r = auth(org.users["owner"]).post(url, body, format="json")
        assert r.status_code == 201 and r.json()["data"]["approverRoles"] == ["finance"]

    def test_policy_rejects_unknown_role_and_bad_amount(self, org):
        c, url = auth(org.users["owner"]), f"{API}/organizations/{org.uuid}/approval-policies"
        assert (
            c.post(url, {"threshold": "5", "approverRoles": ["ghost"]}, format="json").status_code
            == 400
        )
        assert (
            c.post(
                url, {"threshold": "-5", "approverRoles": ["finance"]}, format="json"
            ).status_code
            == 400
        )
        assert (
            c.post(
                url, {"threshold": "abc", "approverRoles": ["finance"]}, format="json"
            ).status_code
            == 400
        )

    def test_outsider_gets_404(self, org):
        stranger = auth(UserFactory())
        assert stranger.get(f"{API}/organizations/{org.uuid}/approval-policies").status_code == 404
        assert stranger.get(f"{API}/organizations/{org.uuid}/budgets").status_code == 404
        assert stranger.get(f"{API}/organizations/{org.uuid}/spend").status_code == 404

    def test_funding_above_threshold_needs_approval_and_nothing_is_charged(self, org, project):
        _policy(org)
        ms = _ms(project, "1000.00")
        with mock.patch("apps.finance.funding.fund_milestone") as fund:
            r = _fund(auth(org.users["owner"]), ms)
        assert r.status_code == 409
        assert r.json()["code"] == "APPROVAL_REQUIRED"
        assert r.json()["data"]["approvalRequestId"]
        fund.assert_not_called()
        req = ApprovalRequest.objects.get()
        assert req.status == "pending" and req.amount == Decimal("1000.00")

    def test_second_attempt_reuses_the_pending_request(self, org, project):
        _policy(org)
        ms = _ms(project)
        c = auth(org.users["owner"])
        _fund(c, ms)
        _fund(c, ms)
        assert ApprovalRequest.objects.count() == 1

    def test_below_threshold_is_not_governed(self, org, project):
        _policy(org, threshold="5000")
        ms = _ms(project, "1000.00")
        with mock.patch(
            "apps.finance.funding.fund_milestone", return_value={"status": "processing"}
        ) as fund:
            r = _fund(auth(org.users["owner"]), ms)
        assert r.status_code == 200
        fund.assert_called_once()
        assert not ApprovalRequest.objects.exists()

    def test_approver_role_approves_then_funding_goes_once(self, org, project):
        _policy(org)
        ms = _ms(project)
        owner = auth(org.users["owner"])
        _fund(owner, ms)
        req = ApprovalRequest.objects.get()
        finance = auth(org.users["finance"])
        assert (
            finance.post(
                f"{API}/approvals/{req.uuid}/approve", {"note": "ok"}, format="json"
            ).status_code
            == 200
        )
        with mock.patch(
            "apps.finance.funding.fund_milestone", return_value={"status": "processing"}
        ) as fund:
            assert _fund(owner, ms).status_code == 200
            fund.assert_called_once()
        req.refresh_from_db()
        assert req.consumed_at is not None and req.decided_by == org.users["finance"]
        # The approval is single use: the same milestone asks again.
        with mock.patch("apps.finance.funding.fund_milestone") as fund:
            assert _fund(owner, ms).status_code == 409
            fund.assert_not_called()

    def test_requester_and_wrong_role_cannot_decide(self, org, project):
        _policy(org, roles=("finance",))
        ms = _ms(project)
        _fund(auth(org.users["owner"]), ms)
        req = ApprovalRequest.objects.get()
        url = f"{API}/approvals/{req.uuid}/approve"
        assert auth(org.users["owner"]).post(url, {}, format="json").status_code == 403  # self
        assert auth(org.users["member"]).post(url, {}, format="json").status_code == 403  # role
        assert auth(UserFactory()).post(url, {}, format="json").status_code == 404  # outsider
        req.refresh_from_db()
        assert req.status == "pending"

    def test_reject_blocks_funding_and_decision_is_audited(self, org, project):
        from apps.core.models import AuditLog

        _policy(org)
        ms = _ms(project)
        _fund(auth(org.users["owner"]), ms)
        req = ApprovalRequest.objects.get()
        url = f"{API}/approvals/{req.uuid}/reject"
        assert (
            auth(org.users["finance"]).post(url, {"note": "too much"}, format="json").status_code
            == 200
        )
        assert (
            auth(org.users["finance"]).post(url, {}, format="json").status_code == 400
        )  # decided already
        assert AuditLog.objects.filter(action="approval.rejected").exists()
        with mock.patch("apps.finance.funding.fund_milestone") as fund:
            _fund(auth(org.users["owner"]), ms)
            fund.assert_not_called()

    def test_different_currency_asks_for_approval(self, org, project):
        _policy(org, threshold="999999")
        ms = _ms(project, "10.00")
        ms.currency = "USD"
        ms.save(update_fields=["currency"])
        with mock.patch("apps.finance.funding.fund_milestone") as fund:
            assert _fund(auth(org.users["owner"]), ms).status_code == 409
            fund.assert_not_called()

    def test_personal_project_is_not_governed(self, db):
        client = UserFactory()
        p = Project.objects.create(client_user=client, reference="P", name="Solo", currency="EGP")
        ms = _ms(p)
        with mock.patch(
            "apps.finance.funding.fund_milestone", return_value={"status": "processing"}
        ):
            assert _fund(auth(client), ms).status_code == 200


# ── budgets ──────────────────────────────────────────────────────────────────────────────
class TestBudgets:
    def test_create_and_status_from_ledger_spend(self, org, project):
        spent = _ms(project, "800.00", "funded")
        _spend(project, spent)
        c = auth(org.users["owner"])
        url = f"{API}/organizations/{org.uuid}/budgets"
        r = c.post(url, {"name": "Q", "amount": "1000", "period": "total"}, format="json")
        assert r.status_code == 201
        data = c.get(url).json()["data"]["results"][0]
        assert data["spent"] == "800.00" and data["percent"] == 80.0 and data["state"] == "alert"

    def test_hard_stop_blocks_funding_at_100_percent(self, org, project):
        _spend(project, _ms(project, "800.00", "funded"))
        Budget.objects.create(
            organization=org,
            scope="organization",
            name="Cap",
            amount=Decimal("1000"),
            currency="EGP",
            period="total",
        )
        ms = _ms(project, "300.00")
        with mock.patch("apps.finance.funding.fund_milestone") as fund:
            r = _fund(auth(org.users["owner"]), ms)
        assert r.status_code == 409 and "BUDGET_EXCEEDED" in str(r.json())
        fund.assert_not_called()

    def test_soft_budget_allows_and_alerts_once(self, org, project):
        from apps.core.models import OutboxEvent

        _spend(project, _ms(project, "700.00", "funded"))
        Budget.objects.create(
            organization=org,
            scope="organization",
            name="Soft",
            amount=Decimal("1000"),
            currency="EGP",
            period="total",
            hard_stop=False,
        )
        ms = _ms(project, "200.00")
        with mock.patch(
            "apps.finance.funding.fund_milestone", return_value={"status": "processing"}
        ):
            assert _fund(auth(org.users["owner"]), ms).status_code == 200
            assert _fund(auth(org.users["owner"]), ms).status_code == 200
        assert OutboxEvent.objects.filter(event_type="budget.alert").count() == 1

    def test_project_budget_ignores_other_projects(self, org, project):
        other = Project.objects.create(
            organization=org,
            client_user=org.users["owner"],
            reference="PRJ-O2",
            name="Other",
            currency="EGP",
        )
        _spend(other, _ms(other, "900.00", "funded"), ref="PAY-2")
        b = Budget.objects.create(
            organization=org,
            scope="project",
            project=project,
            name="P",
            amount=Decimal("1000"),
            currency="EGP",
            period="total",
        )
        assert business.budget_status(b)["spent"] == "0.00"

    def test_budget_for_foreign_project_is_404(self, org):
        foreign = Project.objects.create(reference="X", name="Foreign", currency="EGP")
        r = auth(org.users["owner"]).post(
            f"{API}/organizations/{org.uuid}/budgets",
            {"name": "B", "amount": "10", "scope": "project", "projectId": str(foreign.uuid)},
            format="json",
        )
        assert r.status_code == 404

    def test_member_cannot_create_budget(self, org):
        r = auth(org.users["member"]).post(
            f"{API}/organizations/{org.uuid}/budgets", {"name": "B", "amount": "10"}, format="json"
        )
        assert r.status_code == 403


# ── private pool ─────────────────────────────────────────────────────────────────────────
class TestPrivatePool:
    def _providers(self):
        a = Provider.objects.create(
            owner_user=UserFactory(),
            provider_type="freelancer",
            slug="a",
            name="Alpha Dev",
            rating=3.0,
        )
        b = Provider.objects.create(
            owner_user=UserFactory(),
            provider_type="freelancer",
            slug="b",
            name="Beta Dev",
            rating=5.0,
        )
        hidden = Provider.objects.create(
            owner_user=UserFactory(),
            provider_type="freelancer",
            slug="h",
            name="Hidden Dev",
            visibility="private",
        )
        return a, b, hidden

    def test_add_tag_list_and_remove(self, org):
        a, _, _ = self._providers()
        c = auth(org.users["owner"])
        url = f"{API}/organizations/{org.uuid}/private-pool"
        r = c.post(url, {"providerId": str(a.uuid), "tags": ["preferred"]}, format="json")
        assert r.status_code == 201
        assert c.get(url).json()["data"]["results"][0]["tags"] == ["preferred"]
        assert c.delete(f"{url}/{r.json()['data']['id']}").status_code == 204
        assert not PrivatePoolEntry.objects.exists()

    def test_cannot_add_a_hidden_provider(self, org):
        _, _, hidden = self._providers()
        r = auth(org.users["owner"]).post(
            f"{API}/organizations/{org.uuid}/private-pool",
            {"providerId": str(hidden.uuid)},
            format="json",
        )
        assert r.status_code == 404

    def test_search_lists_pool_members_first_even_with_lower_rating(self, org):
        a, b, _ = self._providers()
        c = auth(org.users["owner"])
        c.post(
            f"{API}/organizations/{org.uuid}/private-pool",
            {"providerId": str(a.uuid)},
            format="json",
        )
        rows = c.get(f"{API}/organizations/{org.uuid}/private-pool/search?q=Dev").json()["data"][
            "results"
        ]
        assert [r["name"] for r in rows] == ["Alpha Dev", "Beta Dev"]
        assert [r["inPool"] for r in rows] == [True, False]
        assert "Hidden Dev" not in [r["name"] for r in rows]

    def test_pool_is_per_organization(self, org):
        a, _, _ = self._providers()
        auth(org.users["owner"]).post(
            f"{API}/organizations/{org.uuid}/private-pool",
            {"providerId": str(a.uuid)},
            format="json",
        )
        other_owner = UserFactory()
        other = Organization.objects.create(name="Other", owner=other_owner)
        _seed_org_roles(other)
        Membership.objects.create(
            user=other_owner, organization=other, role=other.roles.get(key="owner")
        )
        got = (
            auth(other_owner)
            .get(f"{API}/organizations/{other.uuid}/private-pool")
            .json()["data"]["results"]
        )
        assert got == []
        assert (
            auth(other_owner).get(f"{API}/organizations/{org.uuid}/private-pool").status_code == 404
        )

    def test_search_query_count(self, org, django_assert_max_num_queries):
        self._providers()
        c = auth(org.users["owner"])
        with django_assert_max_num_queries(12):
            assert (
                c.get(f"{API}/organizations/{org.uuid}/private-pool/search?q=Dev").status_code
                == 200
            )


# ── spend analytics, CSV and the consolidated invoice ────────────────────────────────────
class TestSpendAndInvoice:
    def test_analytics_group_by_dimension(self, org, project):
        _spend(project, _ms(project, "300.00", "funded"), ref="PAY-A")
        m2 = Milestone.objects.create(
            project=project, name="M2", amount=Decimal("200.00"), currency="EGP", payment="funded"
        )
        _spend(project, m2, ref="PAY-B")
        data = (
            auth(org.users["finance"]).get(f"{API}/organizations/{org.uuid}/spend").json()["data"]
        )
        assert data["total"] == [{"currency": "EGP", "amount": "500.00"}]
        assert data["byProvider"][0] == {
            "key": "Ada Dev",
            "currency": "EGP",
            "amount": "500.00",
            "payments": 2,
        }
        assert data["byCategory"][0]["key"] == "service"
        assert data["teamBreakdown"] is None

    def test_unposted_payment_is_not_spend(self, org, project):
        ms = _ms(project, "300.00", "funded")
        PaymentIntent.objects.create(
            reference="PAY-N",
            amount=ms.amount,
            currency="EGP",
            status="succeeded",
            milestone_uuid=ms.uuid,
        )
        assert business.spend_rows(org) == []

    def test_member_without_finance_read_is_refused(self, org):
        assert (
            auth(org.users["member"]).get(f"{API}/organizations/{org.uuid}/spend").status_code
            == 403
        )

    def test_csv_export_guards_formulas(self, org, project):
        project.name = "=HYPERLINK(1)"
        project.save(update_fields=["name"])
        _spend(project, _ms(project, "300.00", "funded"))
        r = auth(org.users["finance"]).get(f"{API}/organizations/{org.uuid}/spend.csv")
        assert r.status_code == 200 and r["Content-Type"].startswith("text/csv")
        body = r.content.decode()
        assert "'=HYPERLINK(1)" in body and ",=HYPERLINK" not in body

    def test_consolidated_invoice_lists_only_this_orgs_invoices(self, org, project):
        ms = _ms(project, "300.00", "funded")
        Invoice.objects.create(
            number="USAM-1",
            kind="order",
            milestone_uuid=ms.uuid,
            amount=Decimal("300.00"),
            currency="EGP",
            issued_at=date(2026, 11, 5),
            project="Brand site",
            status="paid",
        )
        stray = Project.objects.create(reference="Z", name="Elsewhere", currency="EGP")
        sm = _ms(stray)
        Invoice.objects.create(
            number="USAM-2",
            kind="order",
            milestone_uuid=sm.uuid,
            amount=Decimal("9.00"),
            currency="EGP",
            issued_at=date(2026, 11, 6),
            project="Elsewhere",
            status="paid",
        )
        c = auth(org.users["finance"])
        url = f"{API}/finance/org/{org.uuid}/consolidated-invoice?year=2026&month=11"
        data = c.get(url).json()["data"]
        assert [ln["number"] for ln in data["lines"]] == ["USAM-1"]
        assert data["totals"] == [{"currency": "EGP", "amount": "300.00"}]
        assert data["legalDocument"] is False
        assert "USAM-1" in c.get(url + "&export=csv").content.decode()
        assert (
            c.get(f"{API}/finance/org/{org.uuid}/consolidated-invoice?month=13").status_code == 400
        )

    def test_consolidated_invoice_permissions(self, org):
        url = f"{API}/finance/org/{org.uuid}/consolidated-invoice"
        assert auth(UserFactory()).get(url).status_code == 404
        assert auth(org.users["member"]).get(url).status_code == 403
