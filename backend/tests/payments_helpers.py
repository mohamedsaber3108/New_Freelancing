"""Builders shared by the spec 06 payment tests."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.engagement.models import Milestone, Project
from apps.finance import ledger
from apps.finance.models import AccountType, Order
from apps.talent.models import Provider
from tests.factories import UserFactory


def auth(user) -> APIClient:
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def make_provider(slug="ada", level="identity"):
    user = UserFactory(role="freelancer")
    provider = Provider.objects.create(
        owner_user=user,
        provider_type="freelancer",
        slug=slug,
        name="Ada Dev",
        verification_level=level,
    )
    return user, provider


def make_project(
    client,
    provider,
    amounts=("100.00",),
    *,
    fee="10.00",
    funded=True,
    seed_ledger=True,
    order=True,
):
    """A project with milestones. Order total = sum + fee. Escrow is seeded when funded."""
    subtotal = sum((Decimal(a) for a in amounts), Decimal("0"))
    total = subtotal + Decimal(fee)
    the_order = None
    if order:
        the_order = Order.objects.create(
            user=client,
            provider_name="Ada Dev",
            engagement="Build",
            currency="EGP",
            subtotal=subtotal,
            platform_fee=Decimal(fee),
            total=total,
            milestones=[
                {"name": f"M{i}", "amount": a, "due": "2027-01-01"} for i, a in enumerate(amounts)
            ],
            status="funded" if funded else "pending",
        )
    project = Project.objects.create(
        client_user=client,
        provider=provider,
        order=the_order,
        reference="PRJ-T1",
        name="Build",
        state="in_progress",
        currency="EGP",
        budget_amount=total,
        started_at=date(2026, 8, 1),
    )
    milestones = []
    # The fee is part of the client's payment, so milestone amounts are shares of the total.
    for i, a in enumerate(amounts):
        share = (Decimal(a) / subtotal * total).quantize(Decimal("0.01")) if order else Decimal(a)
        if order and i == len(amounts) - 1:  # the last one takes the rounding
            share = total - sum((m.amount for m in milestones), Decimal("0"))
        milestones.append(
            Milestone.objects.create(
                project=project,
                name=f"M{i}",
                amount=share,
                currency="EGP",
                payment="funded" if funded else "unfunded",
                acceptance="pending",
                position=i,
            )
        )
    if funded and seed_ledger:
        paid = sum((m.amount for m in milestones), Decimal("0"))
        escrow = ledger.get_account("escrow", AccountType.ASSET)
        liab = ledger.get_account("client_funds", AccountType.LIABILITY, user=client)
        ledger.post(
            "SEED-T1",
            [(escrow, paid, Decimal("0")), (liab, Decimal("0"), paid)],
            kind="escrow",
        )
    return project, milestones
