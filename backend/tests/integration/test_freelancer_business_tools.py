"""Spec 10 tasks 8 and 9: pricing stats, CRM, earnings from the ledger, capacity and vacations."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from apps.engagement.models import ClientRequest, Milestone, Project, Proposal
from apps.finance import ledger
from apps.platform import freelancer_pricing as pricing
from apps.platform.models import ClientRecord, Lead, PriceStat
from apps.skills.models import Skill, SkillCluster
from apps.talent import capacity
from apps.talent.models import AvailabilityPlan
from tests.factories import UserFactory
from tests.growth_helpers import client_for, make_provider

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def _cache():
    cache.clear()
    yield
    cache.clear()


# ── pricing stats ───────────────────────────────────────────────────────────────────────
def _accepted(
    price,
    n,
    problem="Rebuild my WordPress shop",
    currency="EGP",
    status="accepted",
    title="WordPress job",
):
    req = ClientRequest.objects.create(
        owner_user=UserFactory(),
        reference=f"P-{n}",
        title=title,
        problem=problem,
        status="matching",
    )
    return Proposal.objects.create(
        freelancer=UserFactory(),
        request=req,
        status=status,
        price=Decimal(price),
        currency=currency,
        sent_at=timezone.now(),
    )


@pytest.fixture
def wp(db):
    cluster = SkillCluster.objects.create(key="web-cms", label="CMS")
    Skill.objects.create(key="wordpress", name="WordPress", cluster=cluster)


def test_percentiles_interpolate():
    vals = [Decimal(x) for x in (100, 200, 300, 400)]
    assert pricing.percentile(vals, 0.25) == Decimal("175.00")
    assert pricing.percentile(vals, 0.5) == Decimal("250.00")
    assert pricing.percentile(vals, 0.75) == Decimal("325.00")
    assert pricing.percentile([Decimal("5")], 0.5) == Decimal("5.00")


def test_scope_rule_of_thumb():
    assert [pricing.scope_size(" ".join(["w"] * n)) for n in (0, 59, 60, 199, 200)] == [
        "small",
        "small",
        "medium",
        "medium",
        "large",
    ]


def test_compute_groups_by_cluster_scope_and_currency_and_ignores_the_rest(wp):
    for i, price in enumerate(range(100, 1100, 100)):  # 10 proposals: 100..1000
        _accepted(price, i)
    _accepted("999", 50, currency="USD")
    _accepted("500", 51, status="sent")  # not accepted
    _accepted("500", 52, problem="Design a logo", title="Logo")  # names no known skill
    out = pricing.compute()
    assert out["groups"] == 2
    egp = PriceStat.objects.get(currency="EGP")
    assert (egp.skill_cluster, egp.scope_size, egp.n) == ("web-cms", "small", 10)
    assert (egp.p25, egp.p50, egp.p75) == (Decimal("325.00"), Decimal("550.00"), Decimal("775.00"))
    assert PriceStat.objects.get(currency="USD").n == 1
    # A group that no longer has data is removed on the next run.
    Proposal.objects.filter(currency="USD").delete()
    assert pricing.compute()["removed"] == 1


def test_lookup_hides_prices_below_the_minimum_sample(wp):
    for i in range(9):
        _accepted(100 + i, i)
    pricing.compute()
    hidden = pricing.lookup("web-cms", "small")
    assert (
        hidden["available"] is False
        and hidden["sample"] == 9
        and hidden["reason"] == "small_sample"
    )
    assert "p50" not in hidden
    _accepted(200, 99)
    pricing.compute()
    shown = pricing.lookup("web-cms", "small")
    assert shown["available"] is True and shown["sample"] == 10 and shown["p50"]


@override_settings(PRICE_STATS_MIN_SAMPLE=3)
def test_minimum_sample_is_a_setting(wp):
    for i in range(3):
        _accepted(100 * (i + 1), i)
    pricing.compute()
    assert pricing.lookup("web-cms", "small")["available"] is True


def test_lookup_without_data_or_class(wp):
    assert pricing.lookup(None, "small")["reason"] == "unclassified"
    assert pricing.lookup("web-cms", "huge")["reason"] == "unclassified"
    assert pricing.lookup("web-cms", "small")["reason"] == "no_data"


def test_pricing_endpoint_for_a_request_and_privacy_of_drafts(wp):
    for i in range(10):
        _accepted(100 + i * 10, i)
    pricing.compute()
    viewer = UserFactory()
    open_req = ClientRequest.objects.create(
        owner_user=UserFactory(),
        reference="O",
        title="WordPress fix",
        problem="WordPress",
        status="matching",
    )
    draft = ClientRequest.objects.create(
        owner_user=UserFactory(), reference="D", title="WordPress", status="draft"
    )
    c = client_for(viewer)
    data = c.get(f"/api/v1/freelancer/pricing-stats?requestId={open_req.uuid}").json()
    assert data["available"] is True and data["sample"] == 10 and data["scopeSize"] == "small"
    assert c.get(f"/api/v1/freelancer/pricing-stats?requestId={draft.uuid}").status_code == 404
    assert (
        c.get("/api/v1/freelancer/pricing-stats?skill=web-cms&scope=small").json()["sample"] == 10
    )


def test_pricing_engine_is_registered_and_scheduled(db):
    from django_celery_beat.models import PeriodicTask

    from apps.engine import registry

    assert registry.get("pricing.stats").queue == "bulk"
    assert (
        PeriodicTask.objects.get(name="usam-pricing-stats").task == "usam.freelancer.pricing_stats"
    )
    assert PeriodicTask.objects.get(name="usam-alerts-digest").enabled is True


# ── CRM ─────────────────────────────────────────────────────────────────────────────────
def test_lead_lifecycle_and_notes_append(db):
    user = UserFactory()
    c = client_for(user)
    made = c.post(
        "/api/v1/freelancer/leads/create",
        {
            "name": "Acme",
            "stage": "qualified",
            "value": "1500.5",
            "note": "met at expo",
            "nextStepAt": "2026-03-01",
        },
        format="json",
    )
    assert made.status_code == 201
    lead = made.json()
    assert (
        lead["stage"] == "qualified"
        and lead["value"] == 1500.5
        and lead["notes"] == ["met at expo"]
    )
    url = f"/api/v1/freelancer/leads/{lead['id']}"
    upd = c.patch(url, {"stage": "won", "note": "signed", "nextStepAt": ""}, format="json").json()
    assert (
        upd["stage"] == "won"
        and upd["notes"] == ["met at expo", "signed"]
        and upd["nextStepAt"] == ""
    )
    assert [row["id"] for row in c.get("/api/v1/freelancer/leads").json()["results"]] == [
        lead["id"]
    ]
    assert c.delete(url).json() == {"deleted": True} and Lead.objects.count() == 0


def test_another_users_records_are_not_found(db):
    a, b = UserFactory(), UserFactory()
    lead = Lead.objects.create(owner_user=a, name="Mine")
    row = ClientRecord.objects.create(owner_user=a, name="Mine")
    cb = client_for(b)
    for method, url in (
        ("patch", f"/api/v1/freelancer/leads/{lead.uuid}"),
        ("delete", f"/api/v1/freelancer/leads/{lead.uuid}"),
        ("patch", f"/api/v1/freelancer/clients/{row.uuid}"),
        ("delete", f"/api/v1/freelancer/clients/{row.uuid}"),
    ):
        assert getattr(cb, method)(url, {"name": "x"}, format="json").status_code == 404
    assert Lead.objects.get().name == "Mine" and ClientRecord.objects.get().name == "Mine"
    assert cb.get("/api/v1/freelancer/leads").json()["results"] == []


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"name": "  "},
        {"name": "x", "stage": "hot"},
        {"name": "x", "value": "-3"},
        {"name": "x", "value": "NaN"},
        {"name": "x", "nextStepAt": "soon"},
        {"name": 5},
    ],
)
def test_lead_validation(db, body):
    assert (
        client_for(UserFactory())
        .post("/api/v1/freelancer/leads/create", body, format="json")
        .status_code
        == 400
    )


def test_client_lifecycle_and_validation(db):
    c = client_for(UserFactory())
    made = c.post(
        "/api/v1/freelancer/clients/create",
        {
            "name": "Nile Co",
            "risk": "medium",
            "paymentStatus": "pending",
            "satisfaction": 4.5,
            "lifetimeValue": 900,
            "since": "2025-01-10",
        },
        format="json",
    )
    assert made.status_code == 201 and made.json()["risk"] == "medium"
    url = f"/api/v1/freelancer/clients/{made.json()['id']}"
    assert (
        c.patch(url, {"paymentStatus": "overdue"}, format="json").json()["paymentStatus"]
        == "overdue"
    )
    assert c.patch(url, {"satisfaction": 9}, format="json").status_code == 400
    assert c.patch(url, {"risk": "none"}, format="json").status_code == 400
    assert c.patch(url, {"since": None}, format="json").json()["since"] == ""
    assert c.delete(url).json() == {"deleted": True}


def test_crm_row_limit(db):
    user = UserFactory()
    Lead.objects.bulk_create([Lead(owner_user=user, name=str(i)) for i in range(500)])
    assert (
        client_for(user)
        .post("/api/v1/freelancer/leads/create", {"name": "x"}, format="json")
        .status_code
        == 400
    )


# ── earnings ────────────────────────────────────────────────────────────────────────────
@pytest.fixture
def paid(db):
    client_user, me, other = UserFactory(), UserFactory(), UserFactory()
    ledger.post_release(
        "m1",
        client_user=client_user,
        provider_user=me,
        gross=Decimal("1000"),
        fee=Decimal("100"),
        warranty=Decimal("50"),
        currency="EGP",
        memo="Milestone 1",
    )
    ledger.post_release(
        "m2",
        client_user=client_user,
        provider_user=me,
        gross=Decimal("500"),
        fee=Decimal("50"),
        currency="EGP",
        memo="=HYPERLINK(evil)",
    )
    ledger.post_link_payment(
        "pl1", provider_user=me, amount=Decimal("200"), fee=Decimal("10"), currency="EGP"
    )
    ledger.post_payout_in_transit("po1", provider_user=me, amount=Decimal("400"), currency="EGP")
    ledger.post_payout_confirmed("po1", provider_user=me, amount=Decimal("300"), currency="EGP")
    ledger.post_release(
        "o1",
        client_user=client_user,
        provider_user=other,
        gross=Decimal("9999"),
        fee=Decimal("1"),
        currency="EGP",
    )
    return me, other


def test_summary_figures_come_from_the_callers_ledger(paid):
    me, _ = paid
    data = client_for(me).get("/api/v1/freelancer/earnings/summary").json()
    (egp,) = data["currencies"]
    # net released: (1000-100-50) + (500-50) + (200-10) = 1490, plus 50 held = 1540 earned
    assert egp["earned"] == 1540 and egp["held"] == 50 and egp["fees"] == 160
    assert egp["paidOut"] == 300 and egp["inTransit"] == 100
    assert egp["available"] == 1490 - 400
    this_year = timezone.now().year
    assert data["years"] == [
        {
            "year": this_year,
            "currency": "EGP",
            "earned": 1540,
            "fees": 160,
            "gross": 1700,
            "paidOut": 300,
        }
    ]


def test_user_with_no_money_gets_empty_lists_not_zeros(db):
    data = client_for(UserFactory()).get("/api/v1/freelancer/earnings/summary").json()
    assert data["currencies"] == [] and data["years"] == []


def test_escrow_counts_funded_milestones_of_own_projects_only(paid):
    me, other = paid
    from apps.talent.models import Provider

    mine = make_provider(me, "mine")
    theirs = Provider.objects.create(
        owner_user=other, slug="theirs", name="T", provider_type="freelancer"
    )
    for prov, amount in ((mine, "700"), (theirs, "5000")):
        proj = Project.objects.create(name="P", provider=prov, currency="EGP")
        Milestone.objects.create(
            project=proj, name="m", amount=Decimal(amount), currency="EGP", payment="funded"
        )
    egp = client_for(me).get("/api/v1/freelancer/earnings/summary").json()["currencies"][0]
    assert egp["inEscrow"] == 700


def test_csv_export_has_only_own_rows_and_guards_formulas(paid):
    me, other = paid
    resp = client_for(me).get("/api/v1/freelancer/earnings/export")
    assert resp.status_code == 200 and resp["Content-Type"].startswith("text/csv")
    assert "earnings-" in resp["Content-Disposition"]
    body = resp.content.decode()
    assert body.splitlines()[0] == "date,reference,kind,account,currency,credit,debit,memo"
    assert ",o1," not in body and "9999" not in body
    assert "'=HYPERLINK(evil)" in body and ",=HYPERLINK" not in body
    assert "m1" in body and "po1" in body
    last_year = client_for(me).get(
        f"/api/v1/freelancer/earnings/export?year={date.today().year - 1}"
    )
    assert last_year.content.decode().count("\n") == 1  # header only
    assert client_for(me).get("/api/v1/freelancer/earnings/export?year=abc").status_code == 400
    as_json = client_for(me).get("/api/v1/freelancer/earnings/export?format=json").json()
    assert as_json["filename"].startswith("earnings-") and as_json["csv"] == body


# ── capacity and vacations ──────────────────────────────────────────────────────────────
AVAIL = "/api/v1/freelancer/availability"


def test_availability_save_validates_and_ignores_unknown_fields(db):
    user = UserFactory()
    provider = make_provider(user, "cap")
    c = client_for(user)
    other = make_provider(UserFactory(), "x")
    resp = c.post(
        AVAIL,
        {
            "hoursPerWeek": 25,
            "status": "limited",
            "provider": str(other.pk),
            "uuid": "nope",
            "vacations": [{"from": "2026-08-01", "to": "2026-08-10", "label": "Trip", "x": 1}],
        },
        format="json",
    )
    assert resp.status_code == 200
    plan = AvailabilityPlan.objects.get(provider=provider)
    assert plan.provider_id == provider.pk and plan.hours_per_week == 25
    assert plan.vacations == [{"from": "2026-08-01", "to": "2026-08-10", "label": "Trip"}]


@pytest.mark.parametrize(
    "body",
    [
        {"hoursPerWeek": 200},
        {"hoursPerWeek": "ten"},
        {"hoursPerWeek": True},
        {"status": "asleep"},
        {"vacations": "always"},
        {"vacations": [{"from": "2026-08-10", "to": "2026-08-01"}]},
        {"vacations": [{"from": "x", "to": "y"}]},
    ],
)
def test_availability_validation(db, body):
    user = UserFactory()
    make_provider(user, "cap")
    assert client_for(user).post(AVAIL, body, format="json").status_code == 400


def test_matching_treats_a_provider_on_vacation_as_unavailable(db):
    from apps.discovery import matching

    user = UserFactory()
    provider = make_provider(user, "away", ["React"], availability="available")
    today = date.today()
    plan = AvailabilityPlan.objects.create(
        provider=provider,
        vacations=[
            {
                "from": (today - timedelta(days=1)).isoformat(),
                "to": (today + timedelta(days=3)).isoformat(),
                "label": "",
            }
        ],
    )
    provider.refresh_from_db()
    assert capacity.on_vacation(provider) is True
    assert matching.provider_features(provider)["availability"] == "unavailable"
    plan.vacations = [
        {
            "from": (today + timedelta(days=5)).isoformat(),
            "to": (today + timedelta(days=9)).isoformat(),
            "label": "",
        }
    ]
    plan.save()
    provider = type(provider).objects.get(pk=provider.pk)
    assert capacity.on_vacation(provider) is False
    assert matching.provider_features(provider)["availability"] == "available"


def test_capacity_forecast_counts_commitments_and_vacations(db):
    from apps.talent.models import CapacityCommitment

    user = UserFactory()
    provider = make_provider(user, "fc")
    today = date(2026, 3, 4)  # a Wednesday; its week starts on Monday 2026-03-02
    plan = AvailabilityPlan.objects.create(provider=provider, hours_per_week=30)
    CapacityCommitment.objects.create(
        provider=provider,
        label="A",
        hours_per_week=12,
        starts_on=date(2026, 3, 9),
        ends_on=date(2026, 3, 20),
    )
    CapacityCommitment.objects.create(provider=provider, label="B", hours_per_week=5)
    plan.vacations = [{"from": "2026-03-16", "to": "2026-03-22", "label": ""}]
    plan.save()
    provider = type(provider).objects.get(pk=provider.pk)
    rows = capacity.forecast(provider, weeks=4, today=today)
    assert [r["week"] for r in rows] == ["2026-03-02", "2026-03-09", "2026-03-16", "2026-03-23"]
    assert [r["committed"] for r in rows] == [5, 17, 17, 5]
    assert [r["capacity"] for r in rows] == [30, 30, 0, 30]


def test_capacity_endpoint_and_committed_hours_come_from_commitments(db):
    from apps.talent.models import CapacityCommitment

    user = UserFactory()
    provider = make_provider(user, "fc2")
    AvailabilityPlan.objects.create(provider=provider, hours_per_week=40, committed_hours=99)
    CapacityCommitment.objects.create(provider=provider, label="A", hours_per_week=10)
    c = client_for(user)
    assert c.get(AVAIL).json()["committedHours"] == 10  # not the stale stored 99
    data = c.get("/api/v1/freelancer/capacity").json()
    assert len(data["forecast"]) == 8 and data["forecast"][0]["committed"] == 10
