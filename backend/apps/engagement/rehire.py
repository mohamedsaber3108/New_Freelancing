"""
Rehire and retainer shortcuts from a completed project (Spec 11 task 8, Req 3.3).

Both build a DRAFT contract through the Spec 08 contract service (`contracts.create_contract`), so
the normal send, sign and fund steps follow and nothing is charged by the shortcut itself.

* rehire: the same provider and the same terms as the finished contract (scope, milestone list
  and prices, revisions, IP rule). The client reviews the draft before sending it.
* retainer: ongoing capacity as an HOURLY contract with a weekly hour cap, which the Spec 08
  timesheets already bill. The hourly rate is the provider's own listed rate (server data);
  if the provider lists none, nothing is created and the client is told to ask for an offer.

Only the client side of a contract whose project was accepted may use them.
"""

from __future__ import annotations

from rest_framework.exceptions import NotFound

from . import contracts
from .access import party_role, visible_contracts
from .models import ContractRecord, Project

MAX_WEEKLY_HOURS = 40


class NotRehireable(contracts.ContractRefused):
    pass


def source_contract(user, contract_id) -> ContractRecord:
    try:
        c = visible_contracts(user).select_related("provider_user").filter(uuid=contract_id).first()
    except (ValueError, TypeError):
        c = None
    if c is None or party_role(user, c) != "client":
        raise NotFound("Contract not found.")
    if not Project.objects.filter(contract=c, state="accepted").exists():
        raise NotRehireable("You can rehire after the project is accepted.")
    if c.provider_user is None:
        raise NotRehireable("This contract has no provider to rehire.")
    return c


def _existing_draft(c: ContractRecord, title: str):
    return ContractRecord.objects.filter(
        owner_user=c.owner_user, provider_user=c.provider_user, title=title, status="draft"
    ).first()


def rehire(user, contract_id) -> tuple[ContractRecord, bool]:
    """Returns (draft, created). A second click returns the draft that is already waiting."""
    c = source_contract(user, contract_id)
    title = f"Rehire: {c.title}"[:255]
    waiting = _existing_draft(c, title)
    if waiting is not None:
        return waiting, False
    hourly = c.billing_mode == "hourly"
    draft = contracts.create_contract(
        client=c.owner_user,
        provider_user=c.provider_user,
        title=title,
        scope=list(c.scope),
        milestones=(
            []
            if hourly
            else [
                {"name": m["name"], "amount": m["amount"], "days": m.get("days", 0)}
                for m in c.milestones
            ]
        ),
        currency=c.currency,
        revisions=c.revisions_included,
        ip_transfer=c.ip_transfer,
        organization=c.organization,
        billing_mode=c.billing_mode,
        hourly_rate=c.hourly_rate if hourly else None,
        weekly_cap_minutes=c.weekly_cap_minutes if hourly else None,
    )
    return draft, True


def retainer(user, contract_id, weekly_hours) -> tuple[ContractRecord, bool]:
    from .access import provider_for

    try:
        hours = int(weekly_hours)
    except (TypeError, ValueError):
        raise contracts.ContractRefused("Enter the hours per week as a whole number.") from None
    if not 1 <= hours <= MAX_WEEKLY_HOURS:
        raise contracts.ContractRefused(f"Choose 1 to {MAX_WEEKLY_HOURS} hours per week.")
    c = source_contract(user, contract_id)
    provider = provider_for(c.provider_user)
    if provider is None or not provider.hourly_rate_amount or provider.hourly_rate_amount <= 0:
        raise contracts.ContractRefused(
            "This provider has no hourly rate listed. Ask them for an offer in a message."
        )
    title = f"Retainer: {c.title}"[:255]
    waiting = _existing_draft(c, title)
    if waiting is not None:
        return waiting, False
    draft = contracts.create_contract(
        client=c.owner_user,
        provider_user=c.provider_user,
        title=title,
        scope=[f"Ongoing support, up to {hours} hours per week, billed from approved timesheets."],
        milestones=[],
        currency=provider.currency,
        revisions=c.revisions_included,
        ip_transfer=c.ip_transfer,
        organization=c.organization,
        billing_mode="hourly",
        hourly_rate=provider.hourly_rate_amount,
        weekly_cap_minutes=hours * 60,
    )
    return draft, True
