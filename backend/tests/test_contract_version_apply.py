"""Spec 08 task 4: a new contract version is applied to the live milestones, safely."""

from decimal import Decimal

import pytest

from apps.engagement import contracts
from apps.engagement.models import ChangeRequest, ContractRecord, Milestone
from tests.factories import UserFactory
from tests.spec08_helpers import active_contract, make_provider, project_for

pytestmark = pytest.mark.django_db

TWO = [
    {"name": "Design", "amount": "500.00", "days": 7},
    {"name": "Build", "amount": "700.00", "days": 21},
]


@pytest.fixture
def setup():
    owner = UserFactory()
    provider_user, provider = make_provider()
    c = active_contract(owner, provider_user, milestones=TWO)
    project, ms = project_for(
        owner, provider, contract=c, funded=False, amounts=("500.00", "700.00")
    )
    for m, spec in zip(ms, TWO):  # the live rows carry the names of the signed contract
        Milestone.objects.filter(pk=m.pk).update(name=spec["name"])
    cr = ChangeRequest.objects.create(project=project, title="Change", status="approved")
    return owner, c, project, cr


def _version(owner, c, cr, milestones):
    return contracts.new_version(c, owner, cr, milestones=milestones)


def _live(project):
    return list(project.milestones.order_by("position"))


def test_unfunded_milestones_change_and_a_new_one_is_added(setup):
    owner, c, project, cr = setup
    v2 = _version(
        owner,
        c,
        cr,
        [
            {"name": "Design v2", "amount": "600.00", "days": 5},
            {"name": "Build", "amount": "700.00", "days": 21},
            {"name": "Launch", "amount": "200.00", "days": 30},
        ],
    )
    contracts._activate(v2)
    live = _live(project)
    assert [(m.name, m.amount) for m in live] == [
        ("Design v2", Decimal("600.00")),
        ("Build", Decimal("700.00")),
        ("Launch", Decimal("200.00")),
    ]
    assert live[2].payment == "unfunded" and live[2].position == 2
    project.refresh_from_db()
    assert project.budget_amount == Decimal("1500.00")
    assert project.contract_id == v2.pk


def test_a_funded_milestone_keeps_its_amount_but_can_be_renamed(setup):
    owner, c, project, cr = setup
    Milestone.objects.filter(project=project, position=0).update(payment="funded")
    with pytest.raises(contracts.ContractRefused):
        _version(owner, c, cr, [TWO[0] | {"amount": "900.00"}, TWO[1]])
    assert ContractRecord.objects.filter(parent=c).count() == 0  # the draft was rolled back
    v2 = _version(owner, c, cr, [TWO[0] | {"name": "Design (renamed)"}, TWO[1]])
    contracts._activate(v2)
    first = _live(project)[0]
    assert first.name == "Design (renamed)" and first.payment == "funded"
    assert first.amount == Decimal("500.00")


def test_a_settled_milestone_cannot_change(setup):
    owner, c, project, cr = setup
    Milestone.objects.filter(project=project, position=0).update(
        payment="released", acceptance="accepted"
    )
    with pytest.raises(contracts.ContractRefused):
        _version(owner, c, cr, [TWO[0] | {"name": "Other"}, TWO[1]])


def test_unfunded_extra_milestones_are_removed_but_funded_ones_are_not(setup):
    owner, c, project, cr = setup
    v2 = _version(owner, c, cr, [TWO[0]])
    contracts._activate(v2)
    assert [m.name for m in _live(project)] == ["Design"]
    project.refresh_from_db()
    assert project.budget_amount == Decimal("500.00")


def test_a_funded_milestone_cannot_be_removed(setup):
    owner, c, project, cr = setup
    Milestone.objects.filter(project=project, position=1).update(payment="funded")
    with pytest.raises(contracts.ContractRefused):
        _version(owner, c, cr, [TWO[0]])


def test_activation_checks_again_when_the_milestone_was_funded_in_between(setup):
    owner, c, project, cr = setup
    v2 = _version(owner, c, cr, [TWO[0] | {"amount": "650.00"}, TWO[1]])
    Milestone.objects.filter(project=project, position=0).update(payment="funded")
    with pytest.raises(contracts.ContractRefused):
        contracts._activate(v2)
    assert _live(project)[0].amount == Decimal("500.00")


def test_a_dry_run_writes_nothing(setup):
    owner, c, project, cr = setup
    v2 = _version(owner, c, cr, [TWO[0] | {"name": "X"}, TWO[1]])
    out = contracts.apply_to_live_milestones(v2, dry_run=True)
    assert out["updated"] == 1 and _live(project)[0].name == "Design"
