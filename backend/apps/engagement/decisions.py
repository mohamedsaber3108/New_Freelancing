"""
Proposal decisions and custom offers (Spec 08 tasks 1 and 2).

The client shortlists, accepts or declines a received proposal. Accepting closes the request:
the other live proposals become `not_selected` with a polite notification, and a draft contract
is made from the accepted proposal. Unanswered proposals expire (default 14 days).

A custom offer is a chat message of kind `offer`. The provider sends it, the other member of the
conversation accepts or declines it, and accepting makes the contract.
"""

from __future__ import annotations

import re
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, PermissionDenied

from apps.core import audit
from apps.core.authz import has_org_permission, visible_requests
from apps.platform.models import Conversation, Message

from . import contracts
from .access import notify_both
from .models import PROPOSAL_LIVE, ClientRequest, Proposal, ProposalStatus, RequestStatus


def expiry_days() -> int:
    return int(getattr(settings, "PROPOSAL_EXPIRY_DAYS", 14))


def expiry_from(now=None):
    return (now or timezone.now()) + timedelta(days=expiry_days())


# ── proposal decisions ───────────────────────────────────────────────────────────
def received_by(user):
    return Proposal.objects.filter(request__in=visible_requests(user))


def _locked(user, proposal_id) -> Proposal:
    """The proposal on one of the user's requests, row locked. 404 for anyone else."""
    try:
        p = (
            received_by(user)
            .exclude(status__in=[ProposalStatus.DRAFT, ProposalStatus.WITHDRAWN])
            .select_related("request", "freelancer")
            .select_for_update(of=("self",))
            .filter(uuid=proposal_id)
            .first()
        )
    except (ValueError, TypeError):
        p = None
    if p is None:
        raise NotFound("Proposal not found.")
    r = p.request
    allowed = r.owner_user_id == user.id or (
        r.organization_id and has_org_permission(user, r.organization_id, "engagement.accept")
    )
    if not allowed:
        raise PermissionDenied("You may not decide on proposals for this request.")
    return p


def shortlist(user, proposal_id) -> Proposal:
    with transaction.atomic():
        p = _locked(user, proposal_id)
        p.shortlist()
        p.save()
        audit.record(
            "proposal.shortlisted", resource_type="proposal", resource_id=str(p.uuid), actor=user
        )
    return p


def decline(user, proposal_id, reason: str = "") -> Proposal:
    with transaction.atomic():
        p = _locked(user, proposal_id)
        p.reject()
        p.decision_reason = reason.strip()[:500]
        p.save()
        notify_both(
            p.freelancer, "proposal.declined", p.uuid,
            ("Your proposal was declined", p.request.title),
            ("تم رفض عرضك", p.request.title),
        )  # fmt: skip
    return p


def _first_deadline(timeline: str) -> int:
    """Days from a typed timeline like '3 weeks' or '10 days'. 0 when it cannot be read."""
    m = re.match(r"\s*(\d{1,3})\s*(day|week|month)", timeline or "", re.I)
    if not m:
        return 0
    return int(m.group(1)) * {"day": 1, "week": 7, "month": 30}[m.group(2).lower()]


def accept(user, proposal_id):
    """Accept: close the request, release the others politely, draft the contract."""
    with transaction.atomic():
        p = _locked(user, proposal_id)
        req = ClientRequest.objects.select_for_update().get(pk=p.request_id)
        if req.status in (RequestStatus.APPROVED, RequestStatus.IN_DELIVERY, RequestStatus.CLOSED):
            raise contracts.ContractRefused("This request already has a chosen proposal.")
        p.accept()
        p.save()
        req.status = RequestStatus.APPROVED
        req.save(update_fields=["status", "updated_at"])
        others = list(
            Proposal.objects.select_for_update(of=("self",))
            .filter(request=req, status__in=PROPOSAL_LIVE)
            .exclude(pk=p.pk)
            .select_related("freelancer")
        )
        for o in others:
            o.not_select()
            o.save()
            notify_both(
                o.freelancer, "proposal.not_selected", o.uuid,
                ("Another proposal was chosen", f"Thank you for applying to {req.title}."),
                ("تم اختيار عرض آخر", f"شكرًا لتقديمك على {req.title}."),
            )  # fmt: skip
        price = p.price or Decimal("0")
        contract = contracts.create_contract(
            client=req.owner_user,
            provider_user=p.freelancer,
            title=req.title,
            scope=[s for s in (req.title, (p.cover_letter or "")[:500]) if s],
            milestones=[
                {"name": req.title[:200], "amount": price, "days": _first_deadline(p.timeline)}
            ],
            currency=p.currency,
            timeline=p.timeline,
            organization=req.organization,
            proposal=p,
        )
        notify_both(
            p.freelancer, "proposal.accepted", p.uuid,
            ("Your proposal was accepted", req.title), ("تم قبول عرضك", req.title),
            contractId=str(contract.uuid),
        )  # fmt: skip
        audit.record(
            "proposal.accepted_by_client", resource_type="proposal", resource_id=str(p.uuid),
            after={"contract": str(contract.uuid), "not_selected": len(others)}, actor=user,
        )  # fmt: skip
    return p, contract


def expire_due(now=None) -> int:
    """Engine body: expire sent or shortlisted proposals past their date."""
    now = now or timezone.now()
    done = 0
    ids = list(
        Proposal.objects.filter(status__in=PROPOSAL_LIVE, expires_at__lt=now).values_list(
            "pk", flat=True
        )[:500]
    )
    for pk in ids:
        with transaction.atomic():
            p = (
                Proposal.objects.select_for_update(of=("self",))
                .select_related("request", "freelancer")
                .get(pk=pk)
            )
            if p.status not in PROPOSAL_LIVE:
                continue
            p.expire()
            p.save()
            notify_both(
                p.freelancer, "proposal.expired", p.uuid,
                ("Your proposal expired", p.request.title), ("انتهت صلاحية عرضك", p.request.title),
            )  # fmt: skip
            done += 1
    return done


# ── custom offers ────────────────────────────────────────────────────────────────
class OfferMilestone(drf.Serializer):
    name = drf.CharField(max_length=200)
    amount = drf.DecimalField(
        max_digits=14, decimal_places=2, min_value=Decimal("0.01"), max_value=Decimal("999999999")
    )
    days = drf.IntegerField(min_value=0, max_value=730, required=False, default=0)


class OfferInput(drf.Serializer):
    title = drf.CharField(max_length=200)
    scope = drf.CharField(max_length=4000)
    milestones = OfferMilestone(many=True, allow_empty=False, max_length=20)
    currency = drf.RegexField(r"^[A-Z]{3}$")
    delivery_days = drf.IntegerField(min_value=1, max_value=730)
    revisions = drf.IntegerField(min_value=0, max_value=20, default=2)


def _conversation(user, conversation_id) -> Conversation:
    try:
        c = Conversation.objects.filter(uuid=conversation_id, members=user).first()
    except (ValueError, TypeError):
        c = None
    if c is None:
        raise NotFound("Conversation not found.")
    return c


def send_offer(user, conversation_id, data: dict) -> dict:
    """Provider posts an offer card into a conversation they belong to."""
    from apps.platform import messaging
    from apps.platform import projections as pj

    from .access import provider_for

    if provider_for(user) is None and user.role != "freelancer":
        raise PermissionDenied("Only providers can send offers.")
    s = OfferInput(data=data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    c = _conversation(user, conversation_id)
    if not c.members.exclude(pk=user.pk).exists():
        raise messaging.MessageError("There is nobody to send an offer to.")
    total = sum((m["amount"] for m in d["milestones"]), Decimal("0"))
    offer = {
        "status": "open",
        "title": d["title"],
        "scope": d["scope"],
        "milestones": [
            {"name": m["name"], "amount": str(m["amount"]), "days": m["days"]}
            for m in d["milestones"]
        ],
        "total": str(total),
        "currency": d["currency"],
        "deliveryDays": d["delivery_days"],
        "revisions": d["revisions"],
        "providerId": str(user.uuid),
    }
    with transaction.atomic():
        c = Conversation.objects.select_for_update().get(pk=c.pk)
        pj._copy_json_history(c)
        seq = (c.rows.aggregate(m=Max("seq"))["m"] or 0) + 1
        m = Message.objects.create(
            conversation=c,
            sender=user,
            author=(user.get_full_name() or "").strip() or "Member",
            author_role=user.role,
            body=d["title"],
            kind="offer",
            payload={"offer": offer},
            seq=seq,
        )
        Conversation.objects.filter(pk=c.pk).update(
            last_message=d["title"][:1000], last_at=m.created_at
        )
        messaging._event("message.created", c, m)
        for other in c.members.exclude(pk=user.pk):
            notify_both(
                other, "offer.received", m.uuid,
                ("You received an offer", d["title"]), ("وصلك عرض مخصص", d["title"]),
            )  # fmt: skip
        audit.record(
            "offer.sent", resource_type="message", resource_id=str(m.uuid),
            after={"total": str(total)}, actor=user,
        )  # fmt: skip
    return pj.message(m, user)


def _offer_message(user, message_id) -> Message:
    try:
        m = (
            Message.objects.select_for_update(of=("self",))
            .select_related("conversation", "sender")
            .filter(uuid=message_id, kind="offer", conversation__members=user)
            .first()
        )
    except (ValueError, TypeError):
        m = None
    if m is None:
        raise NotFound("Offer not found.")
    if m.sender_id == user.id:
        raise PermissionDenied("You cannot decide on your own offer.")
    return m


def _open_offer(m: Message) -> dict:
    from .contracts import ContractRefused

    offer = (m.payload or {}).get("offer") or {}
    if offer.get("status") != "open":
        raise ContractRefused("This offer was already answered.")
    return offer


def accept_offer(user, message_id):
    """Client accepts: the contract is drafted and sent for signature. Funding comes after."""
    from apps.platform import messaging

    with transaction.atomic():
        m = _offer_message(user, message_id)
        offer = _open_offer(m)
        contract = contracts.create_contract(
            client=user,
            provider_user=m.sender,
            title=offer["title"],
            scope=[offer["scope"]],
            milestones=offer["milestones"],
            currency=offer["currency"],
            timeline=f"{offer['deliveryDays']} days",
            revisions=offer["revisions"],
        )
        contract = contracts.send_for_signature(contract, user)
        offer.update(status="accepted", contractId=str(contract.uuid))
        m.payload = {**m.payload, "offer": offer}
        m.save(update_fields=["payload", "updated_at"])
        messaging._event("message.updated", m.conversation, m)
        notify_both(
            m.sender, "offer.accepted", m.uuid, ("Your offer was accepted", offer["title"]),
            ("تم قبول عرضك", offer["title"]), contractId=str(contract.uuid),
        )  # fmt: skip
        audit.record(
            "offer.accepted", resource_type="message", resource_id=str(m.uuid),
            after={"contract": str(contract.uuid)}, actor=user,
        )  # fmt: skip
    return contract


def decline_offer(user, message_id) -> Message:
    from apps.platform import messaging

    with transaction.atomic():
        m = _offer_message(user, message_id)
        offer = _open_offer(m)
        offer["status"] = "declined"
        m.payload = {**m.payload, "offer": offer}
        m.save(update_fields=["payload", "updated_at"])
        messaging._event("message.updated", m.conversation, m)
        notify_both(
            m.sender, "offer.declined", m.uuid, ("Your offer was declined", offer["title"]),
            ("تم رفض عرضك", offer["title"]),
        )  # fmt: skip
    return m
