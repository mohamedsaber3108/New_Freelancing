"""Spec 11 gap closing: one contract and one invoice for a squad, and the rehire and retainer
shortcuts from a completed project (both through the Spec 08 contract service)."""

from decimal import Decimal

import pytest

from apps.buying.models import TeamRequest
from apps.engagement.models import ContractRecord, Project
from apps.marketplace.models import Solution, SolutionRole
from apps.talent.models import Provider
from tests.factories import UserFactory
from tests.payments_helpers import auth
from tests.spec08_helpers import active_contract, api, make_provider, project_for

pytestmark = pytest.mark.django_db
API = "/api/v1"


def _prov(slug, rate, title):
    return Provider.objects.create(
        owner_user=UserFactory(), provider_type="freelancer", slug=slug, name=slug.title(),
        title=title, rating=4.0, hourly_rate_amount=rate, currency="USD",
    )  # fmt: skip


def _solution():
    return Solution.objects.create(slug="shop", title="Store", status="published", duration_weeks=2)


# ── squad: one contract, one invoice ─────────────────────────────────────────────────
def _team(client, budget="5000"):
    sol = _solution()
    SolutionRole.objects.create(solution=sol, role="Frontend developer", count=1)
    SolutionRole.objects.create(solution=sol, role="Product designer", count=1)
    _prov("fe", Decimal("20"), "Frontend developer")
    _prov("ds", Decimal("10"), "Product designer")
    r = auth(client).post(
        f"{API}/buying/team-requests",
        {"solutionId": str(sol.uuid), "budget": budget},
        format="json",
    )
    assert r.status_code == 201, r.content
    return r.json()["data"]["id"]


def test_a_squad_gets_one_contract_with_one_milestone_per_member():
    client = UserFactory()
    rid = _team(client)
    r = auth(client).post(f"{API}/buying/team-requests/{rid}/contract")
    assert r.status_code == 201, r.content
    data = r.json()["data"]
    assert data["status"] == "contracted" and Decimal(data["total"]) == Decimal("2400.00")
    assert sorted(s["role"] for s in data["split"]) == ["Frontend developer", "Product designer"]
    c = ContractRecord.objects.get()
    assert c.owner_user_id == client.pk and c.status == "draft"
    assert len(c.milestones) == 2 and c.value_amount == Decimal("2400.00")
    assert Decimal(sum(Decimal(m["amount"]) for m in c.milestones)) == c.value_amount
    # the contract is a normal Spec 08 draft: the client can open it
    assert api(client).get(f"{API}/contracts/{c.uuid}").status_code == 200
    again = auth(client).post(f"{API}/buying/team-requests/{rid}/contract")
    assert again.json()["data"]["contractId"] == data["contractId"]
    assert ContractRecord.objects.count() == 1


def test_one_invoice_lists_every_member_and_adds_up_to_the_contract():
    client = UserFactory()
    rid = _team(client)
    assert auth(client).get(f"{API}/buying/team-requests/{rid}/invoice").status_code == 400
    auth(client).post(f"{API}/buying/team-requests/{rid}/contract")
    inv = auth(client).get(f"{API}/buying/team-requests/{rid}/invoice").json()["data"]
    assert inv["total"] == "2400.00" and len(inv["lines"]) == 2
    assert sum(Decimal(x["amount"]) for x in inv["lines"]) == Decimal(inv["total"])
    assert inv["reference"] == ContractRecord.objects.get().reference
    listing = auth(client).get(f"{API}/buying/team-requests").json()["data"]["results"][0]
    assert listing["contractId"] == inv["contractId"] and listing["status"] == "contracted"


def test_a_squad_with_a_gap_or_another_owner_gets_no_contract():
    client = UserFactory()
    sol = _solution()
    SolutionRole.objects.create(solution=sol, role="Frontend developer", count=1)
    SolutionRole.objects.create(solution=sol, role="Data scientist", count=1)
    _prov("fe", Decimal("20"), "Frontend developer")
    rid = (
        auth(client)
        .post(
            f"{API}/buying/team-requests",
            {"solutionId": str(sol.uuid), "budget": "5000"},
            format="json",
        )
        .json()["data"]["id"]
    )
    r = auth(client).post(f"{API}/buying/team-requests/{rid}/contract")
    assert r.status_code == 400 and "Data scientist" in r.content.decode()
    assert auth(UserFactory()).post(f"{API}/buying/team-requests/{rid}/contract").status_code == 404
    assert auth(UserFactory()).get(f"{API}/buying/team-requests/{rid}/invoice").status_code == 404
    assert not ContractRecord.objects.exists()
    assert TeamRequest.objects.get().status == "proposed"


# ── rehire and retainer ──────────────────────────────────────────────────────────────
@pytest.fixture
def finished():
    client = UserFactory()
    puser, provider = make_provider("rehire-pro")
    Provider.objects.filter(pk=provider.pk).update(
        hourly_rate_amount=Decimal("300"), currency="EGP"
    )
    contract = active_contract(
        client, puser, title="Brand site",
        milestones=[{"name": "Design", "amount": "400.00", "days": 7},
                    {"name": "Build", "amount": "600.00", "days": 14}],
    )  # fmt: skip
    project, _ = project_for(client, provider, contract=contract)
    return client, puser, provider, contract, project


def _accept(project):
    Project.objects.filter(pk=project.pk).update(state="accepted")


def test_rehire_makes_a_draft_with_the_same_provider_and_terms_and_only_once(finished):
    client, puser, _, contract, project = finished
    url = f"{API}/contracts/{contract.uuid}/rehire"
    assert api(client).post(url).status_code == 409  # project not accepted yet
    _accept(project)
    r = api(client).post(url)
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["status"] == "draft" and body["title"] == "Rehire: Brand site"
    assert body["value"] == "1000.00" and [m["name"] for m in body["milestones"]] == [
        "Design",
        "Build",
    ]
    new = ContractRecord.objects.get(uuid=body["id"])
    assert new.provider_user_id == puser.pk and new.owner_user_id == client.pk
    assert new.pk != contract.pk and contract.status == "active"
    again = api(client).post(url)
    assert again.status_code == 200 and again.json()["id"] == body["id"]
    assert ContractRecord.objects.filter(status="draft").count() == 1


def test_only_the_client_of_a_finished_contract_can_rehire(finished):
    client, puser, _, contract, project = finished
    _accept(project)
    url = f"{API}/contracts/{contract.uuid}/rehire"
    assert api(UserFactory()).post(url).status_code == 404
    assert api(puser).post(url).status_code == 404  # the provider cannot rehire themselves
    assert not ContractRecord.objects.filter(status="draft").exists()


def test_retainer_is_an_hourly_draft_at_the_providers_own_rate_with_a_weekly_cap(finished):
    client, puser, _, contract, project = finished
    _accept(project)
    url = f"{API}/contracts/{contract.uuid}/retainer"
    assert api(client).post(url, {"weeklyHours": 0}, format="json").status_code == 400
    assert api(client).post(url, {"weeklyHours": 41}, format="json").status_code == 400
    r = api(client).post(url, {"weeklyHours": 10, "hourlyRate": "1"}, format="json")
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["billingMode"] == "hourly" and body["weeklyCapMinutes"] == 600
    assert Decimal(body["hourlyRate"]) == Decimal("300.00")  # the client's number is ignored
    assert body["currency"] == "EGP" and body["status"] == "draft"
    assert api(client).post(url, {"weeklyHours": 10}, format="json").json()["id"] == body["id"]


def test_retainer_needs_a_listed_rate_and_a_finished_project(finished):
    client, _, provider, contract, project = finished
    url = f"{API}/contracts/{contract.uuid}/retainer"
    assert api(client).post(url, {"weeklyHours": 5}, format="json").status_code == 409
    _accept(project)
    Provider.objects.filter(pk=provider.pk).update(hourly_rate_amount=None)
    r = api(client).post(url, {"weeklyHours": 5}, format="json")
    assert r.status_code == 409 and "hourly rate" in r.content.decode()


def test_contract_list_says_which_contracts_can_be_rehired(finished):
    client, _, _, contract, project = finished
    rows = api(client).get(f"{API}/contracts").json()["results"]
    assert rows[0]["completedProject"] is False
    _accept(project)
    rows = api(client).get(f"{API}/contracts").json()["results"]
    assert rows[0]["completedProject"] is True


# ── consultations: my bookings ────────────────────────────────────────────────────────
def test_consultations_mine_lists_each_side_and_nobody_elses():
    from datetime import timedelta

    from django.utils import timezone

    from apps.buying import services
    from apps.buying.models import ConsultationSlot
    from apps.marketplace.models import ConsultationType, Expert

    puser, provider = make_provider("exp-one")
    expert = Expert.objects.create(provider=provider, slug="exp-one", name="Dr One")
    ctype = ConsultationType.objects.create(
        expert=expert,
        label="Diagnosis",
        duration_minutes=45,
        price_amount=Decimal("300"),
        currency="EGP",
    )
    start = timezone.now() + timedelta(days=2)
    slot = ConsultationSlot.objects.create(
        expert=expert, start=start, end=start + timedelta(hours=1)
    )
    client = UserFactory()
    services.book(client, slot.uuid, ctype.uuid, "per_minute", {})
    mine = api(client).get(f"{API}/consultations/mine").json()
    assert len(mine["asClient"]) == 1 and mine["asClient"][0]["metering"] == "per_minute"
    assert mine["asExpert"] == [] and mine["experts"] == []
    theirs = api(puser).get(f"{API}/consultations/mine").json()
    assert len(theirs["asExpert"]) == 1 and theirs["experts"] == [
        {"id": str(expert.uuid), "name": "Dr One"}
    ]
    assert theirs["asClient"] == []
    other = api(UserFactory()).get(f"{API}/consultations/mine").json()
    assert other["asClient"] == [] and other["asExpert"] == []
