"""Freelancer analytics: real numbers, and None (not 0) when there is nothing to measure."""

from datetime import date
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.engagement.models import ClientRequest, Project, Proposal
from apps.talent.models import Provider
from tests.factories import UserFactory

pytestmark = pytest.mark.integration

URL = "/api/v1/freelancer/analytics"


def _get(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c.get(URL).json()["data"]


def _proposal(user, status, n):
    req = ClientRequest.objects.create(
        owner_user=UserFactory(), reference=f"R-{n}", title="x", status="matching"
    )
    return Proposal.objects.create(
        freelancer=user, request=req, status=status, sent_at=timezone.now()
    )


def test_new_freelancer_gets_none_not_zero(db):
    data = _get(UserFactory())
    assert data["winRatePct"] is None
    assert data["conversionPct"] is None
    assert data["averageProject"] is None
    assert data["rating"] is None
    assert data["revenue"] == [] and data["funnel"] == []


def test_win_rate_and_conversion_come_from_proposals(db):
    user = UserFactory()
    _proposal(user, "accepted", 1)
    _proposal(user, "rejected", 2)
    _proposal(user, "sent", 3)
    _proposal(user, "sent", 4)
    data = _get(user)
    assert data["winRatePct"] == 50  # 1 accepted of 2 decided
    assert data["conversionPct"] == 25  # 1 accepted of 4 sent
    assert data["funnel"][0] == {"stage": "Proposals sent", "count": 4}


def test_drafts_are_not_counted_as_sent(db):
    user = UserFactory()
    req = ClientRequest.objects.create(owner_user=UserFactory(), reference="R-d", title="x")
    Proposal.objects.create(freelancer=user, request=req, status="draft")
    assert _get(user)["conversionPct"] is None


def test_projects_give_average_and_revenue_in_one_currency(db):
    user = UserFactory()
    provider = Provider.objects.create(owner_user=user, name="P", slug="p", currency="USD")
    today = date.today()
    for i, (budget, paid, cur) in enumerate(
        [("1000", "400", "USD"), ("3000", "600", "USD"), ("9999", "9999", "EUR")]
    ):
        Project.objects.create(
            provider=provider,
            reference=f"PRJ-{i}",
            name="n",
            currency=cur,
            budget_amount=Decimal(budget),
            paid_amount=Decimal(paid),
            started_at=today,
        )
    data = _get(user)
    assert data["currency"] == "USD"
    assert data["averageProject"] == 2000.0  # the EUR project is not mixed in
    assert data["revenue"][-1]["value"] == 1000.0
    assert len(data["revenue"]) == 6
