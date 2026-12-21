"""
Milestone refunds (spec 06 task 8): cancel before start, mutual partial refund, dispute-driven.

Every path: lock the milestone, move it through its state machine, post the ledger reversal
(client_funds DR, escrow CR), then ask the provider to return the money to the original method.
If the provider call fails, the ledger posting is rolled back with the rest of the transaction, so
money is never reversed on our books while the buyer has not been paid back.

Provider fee (spec 06 req 5.3): read from the published milestone RefundPolicyVersion
(`provider_fee_rule`). Who bears it and at what percentage is the owner's decision (open question
Q6); until a version carries the rule the fee is zero and the client gets everything back.
"""

from __future__ import annotations

import logging
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django_fsm import can_proceed
from rest_framework.exceptions import APIException

from apps.core import audit
from apps.core.authz import can_accept_milestone
from apps.core.events import emit

from . import fees, gateways, ledger
from .models import MilestoneRefundAgreement, PaymentIntent, PaymentStatus

logger = logging.getLogger(__name__)


class RefundRefused(APIException):
    status_code = 409
    default_code = "REFUND_REFUSED"


def _lock(milestone):
    from apps.engagement.models import Milestone

    return (
        Milestone.objects.select_for_update(of=("self",))
        .select_related("project")
        .get(pk=milestone.pk)
    )


def _paying_intent(ms) -> PaymentIntent | None:
    """The succeeded payment that holds this milestone's money."""
    own = PaymentIntent.objects.filter(
        milestone_uuid=ms.uuid, status=PaymentStatus.SUCCEEDED
    ).first()
    if own is not None:
        return own
    order = ms.project.order
    if order is None:
        return None
    return order.payment_intents.filter(status=PaymentStatus.SUCCEEDED).first()


def provider_fee_rule(amount: Decimal) -> tuple[Decimal, str]:
    """The processing fee on a refund, from the published milestone RefundPolicyVersion.

    The rule lives in `rules["provider_fee"]` as {"pct": "2.5", "bearer": "client"|"platform"}.
    With no published version or no such rule the fee is zero and the client gets everything
    back (the behaviour before this rule existed). The percentage is the owner's to set in the
    policy: this code carries no processor rate."""
    from .models import RefundPolicy

    policy = RefundPolicy.objects.filter(engagement_type="milestone", active=True).first()
    version = policy.current_version() if policy else None
    rule = (version.rules or {}).get("provider_fee") if version else None
    if not isinstance(rule, dict):
        return Decimal("0.00"), "platform"
    try:
        pct = Decimal(str(rule.get("pct", "0")))
    except ArithmeticError:
        return Decimal("0.00"), "platform"
    bearer = "client" if rule.get("bearer") == "client" else "platform"
    if pct <= 0 or pct > 100:
        return Decimal("0.00"), bearer
    return (amount * pct / 100).quantize(Decimal("0.01")), bearer


def _return_money(ms, amount: Decimal, kind: str) -> None:
    """Ledger reversal first, then the provider. Any failure raises and rolls both back."""
    fee, bearer = provider_fee_rule(amount)
    ledger.post_refund(
        f"RFD-{kind}-{ms.uuid.hex.upper()}",
        client_user=ms.project.client_user,
        amount=amount,
        currency=ms.currency,
        memo=f"Refund ({kind}) for milestone {ms.name}",
        provider_fee=fee,
        fee_bearer=bearer,
    )
    intent = _paying_intent(ms)
    if intent is not None:
        paid_back = amount - fee if bearer == "client" else amount
        # Same id as the ledger reference: a retry after a rolled-back attempt sends the same id,
        # so a provider that saw the first call does not refund twice.
        gateways.get_gateway(intent.gateway).refund(
            intent, paid_back, attempt_id=f"RFD-{kind}-{ms.uuid.hex.upper()}"
        )
        intent.refresh_from_db()
        if amount >= intent.amount and can_proceed(intent.refund):
            intent.refund()
            intent.save(update_fields=["status", "updated_at"])
    emit("milestone.refunded", "milestone", str(ms.uuid), {"amount": str(amount), "kind": kind})
    audit.record(
        "milestone.refunded",
        resource_type="milestone",
        resource_id=str(ms.uuid),
        after={"amount": str(amount), "kind": kind},
    )


def _after_refund(ms) -> None:
    order = ms.project.order
    if order is not None and not ms.project.milestones.exclude(payment="refunded").exists():
        if order.status == "funded":
            order.refund()
            order.save(update_fields=["status", "updated_at"])


@transaction.atomic
def cancel_before_start(milestone, user) -> None:
    """Client cancels a funded milestone that work has not started on. Full refund."""
    ms = _lock(milestone)
    if not can_accept_milestone(user, ms.project):
        raise RefundRefused("Only the client can cancel a milestone.")
    if ms.payment != "funded" or ms.state != "funded":
        raise RefundRefused("Only a funded milestone that has not started can be cancelled.")
    ms.cancel_refund()
    ms.save(update_fields=["state", "payment", "updated_at"])
    _return_money(ms, ms.amount, "cancel")
    _after_refund(ms)


@transaction.atomic
def propose_partial_refund(milestone, user, amount: Decimal) -> MilestoneRefundAgreement:
    ms = _lock(milestone)
    is_client = can_accept_milestone(user, ms.project)
    from apps.engagement.milestones import can_deliver

    is_provider = can_deliver(user, ms.project)
    if not (is_client or is_provider):
        raise RefundRefused("Only the client or the provider can propose a refund.")
    if ms.payment != "funded" or ms.state not in ("funded", "in_progress", "submitted"):
        raise RefundRefused("This milestone cannot be partially refunded now.")
    amount = Decimal(str(amount))
    if amount <= 0 or amount >= ms.amount:
        raise RefundRefused("A partial refund must be more than zero and less than the milestone.")
    now = timezone.now()
    return MilestoneRefundAgreement.objects.create(
        milestone_uuid=ms.uuid,
        amount=amount,
        proposed_by=user,
        client_agreed_at=now if is_client else None,
        provider_agreed_at=now if (is_provider and not is_client) else None,
    )


@transaction.atomic
def agree_partial_refund(agreement: MilestoneRefundAgreement, user) -> MilestoneRefundAgreement:
    """The other side agrees. When both have, the refund runs."""
    from apps.engagement.milestones import can_deliver
    from apps.engagement.models import Milestone

    agreement = MilestoneRefundAgreement.objects.select_for_update().get(pk=agreement.pk)
    if agreement.executed_at is not None:
        return agreement
    ms = _lock(Milestone.objects.get(uuid=agreement.milestone_uuid))
    now = timezone.now()
    if can_accept_milestone(user, ms.project) and agreement.client_agreed_at is None:
        agreement.client_agreed_at = now
    elif can_deliver(user, ms.project) and agreement.provider_agreed_at is None:
        agreement.provider_agreed_at = now
    else:
        raise RefundRefused("You cannot agree to this refund.")
    agreement.save(update_fields=["client_agreed_at", "provider_agreed_at", "updated_at"])
    if agreement.client_agreed_at and agreement.provider_agreed_at:
        if ms.payment != "funded":
            raise RefundRefused("The milestone is no longer funded.")
        _split(ms, agreement.amount, "mutual")
        agreement.executed_at = now
        agreement.save(update_fields=["executed_at", "updated_at"])
    return agreement


def _release_rest(ms, refund_amount: Decimal) -> None:
    """The part not refunded goes to the provider through the normal release posting.
    shortcut: no warranty hold on a split or dispute release."""
    parts = fees.release_breakdown(ms, gross=ms.amount - refund_amount)
    provider = ms.project.provider
    ledger.post_release(
        f"REL-{ms.uuid.hex.upper()}",
        client_user=ms.project.client_user,
        provider_user=provider.owner_user if provider else None,
        gross=parts["gross"],
        fee=parts["fee"],
        tax=parts["tax"],
        currency=ms.currency,
        memo=f"Release of the agreed part of milestone {ms.name}",
    )
    ms.platform_fee = parts["fee"]
    ms.released_at = timezone.now()
    ms.save(update_fields=["platform_fee", "released_at", "updated_at"])


def _split(ms, refund_amount: Decimal, kind: str) -> None:
    """Refund part, release the rest. The state machine decides what is allowed."""
    ms.agree_split()
    ms.save(update_fields=["state", "payment", "updated_at"])
    _return_money(ms, refund_amount, kind)
    _release_rest(ms, refund_amount)
    _after_refund(ms)


@transaction.atomic
def apply_dispute_decision(milestone, refund_amount: Decimal, *, decided_by=None) -> None:
    """Called when a dispute is decided (spec 09). refund_amount == milestone amount is a full
    refund; 0 releases everything to the provider; in between splits the money."""
    ms = _lock(milestone)
    if ms.state != "disputed":
        raise RefundRefused("The milestone is not in dispute.")
    refund_amount = Decimal(str(refund_amount))
    if refund_amount < 0 or refund_amount > ms.amount:
        raise RefundRefused("The refund must be between zero and the milestone amount.")
    if refund_amount == ms.amount:
        ms.resolve_refund()
        ms.save(update_fields=["state", "payment", "updated_at"])
        _return_money(ms, refund_amount, "dispute")
        _after_refund(ms)
    elif refund_amount == 0:
        ms.resolve_release()
        ms.save(update_fields=["state", "payment", "updated_at"])
        _release_rest(ms, Decimal("0.00"))
    else:
        ms.resolve_split()
        ms.save(update_fields=["state", "payment", "updated_at"])
        _return_money(ms, refund_amount, "dispute")
        _release_rest(ms, refund_amount)
        _after_refund(ms)
    audit.record(
        "milestone.dispute_decided",
        resource_type="milestone",
        resource_id=str(ms.uuid),
        after={"refund": str(refund_amount)},
    )
