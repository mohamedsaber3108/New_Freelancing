"""Builders for the Spec 08 tests (proposals, contracts, delivery, timesheets)."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import step_up
from apps.engagement import contracts
from apps.engagement.models import ClientRequest, ContractRecord, Milestone, Project, Proposal
from apps.talent.models import Provider
from tests.factories import UserFactory


class Client(APIClient):
    """Unwraps the {success, data} envelope; errors keep `code` and `message` at the top."""

    def request(self, **kwargs):
        resp = super().request(**kwargs)
        raw = resp.json

        def unwrapped():
            body = raw()
            if isinstance(body, dict) and body.get("success") is True:
                return body["data"]
            return body

        resp.json = unwrapped
        return resp


def api(user) -> Client:
    c = Client()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def stepped(user) -> dict:
    """Header that carries a fresh step-up proof for `user`."""
    return {"HTTP_X_STEP_UP_TOKEN": step_up.issue(user)}


def make_provider(slug="ada"):
    user = UserFactory(role="freelancer")
    provider = Provider.objects.create(
        owner_user=user, provider_type="freelancer", slug=slug, name="Ada Dev"
    )
    return user, provider


def sent_proposal(request, freelancer, price="1500.00", currency="EGP", **kw) -> Proposal:
    now = timezone.now()
    return Proposal.objects.create(
        freelancer=freelancer,
        request=request,
        cover_letter="I will deliver the redesign in three weeks with weekly demos.",
        price=Decimal(price),
        currency=currency,
        timeline="3 weeks",
        status="sent",
        sent_at=now,
        expires_at=now + timedelta(days=14),
        **kw,
    )


def make_request(owner, title="Shop redesign", status="matching") -> ClientRequest:
    return ClientRequest.objects.create(
        owner_user=owner, reference="R-1", title=title, status=status, owner_name="Owner"
    )


def active_contract(client, provider_user, **kw) -> ContractRecord:
    """A signed (active) contract built through the real service."""
    c = contracts.create_contract(
        client=client,
        provider_user=provider_user,
        title=kw.pop("title", "Brand site"),
        scope=["Design and build"],
        milestones=kw.pop("milestones", [{"name": "Delivery", "amount": "1000.00", "days": 14}]),
        currency="EGP",
        **kw,
    )
    c.status = "active"
    c.is_signed = True
    c.save()
    return c


def project_for(client, provider, contract=None, funded=True, amounts=("500.00",), **ms_kw):
    project = Project.objects.create(
        client_user=client,
        provider=provider,
        contract=contract,
        reference="PRJ-S8",
        name="Brand site",
        state="in_progress",
        currency="EGP",
    )
    ms = [
        Milestone.objects.create(
            project=project,
            name=f"M{i}",
            amount=Decimal(a),
            currency="EGP",
            payment="funded" if funded else "unfunded",
            acceptance="pending",
            position=i,
            **ms_kw,
        )
        for i, a in enumerate(amounts)
    ]
    return project, ms
