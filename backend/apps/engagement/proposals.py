"""
Proposals (slice 1): a freelancer drafts, edits, sends and withdraws a proposal on a client
request; the client sees only proposals sent to their own requests.

Permissions are enforced here, server side. A proposal that is not yours answers 404 (no
existence leak). No money moves: price is a typed offer only, payments stay stubbed.
"""

from __future__ import annotations

import re
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from apps.core import audit
from apps.core.events import emit

from . import decisions
from .models import PROPOSAL_LIVE, ClientRequest, Proposal, ProposalStatus, RequestStatus
from .views import _list, _org_ids

# Requests that are open to offers. Drafts are private to the client; later states are closed.
OPEN_REQUEST_STATUSES = (RequestStatus.IN_DISCOVERY, RequestStatus.MATCHING, RequestStatus.QUOTED)
MIN_SEND_LETTER = 20
CLIENT_VISIBLE = (
    ProposalStatus.SENT,
    ProposalStatus.SHORTLISTED,
    ProposalStatus.ACCEPTED,
    ProposalStatus.REJECTED,
    ProposalStatus.NOT_SELECTED,
    ProposalStatus.EXPIRED,
)
_CURRENCY = re.compile(r"^[A-Z]{3}$")


def _require_freelancer(user):
    from apps.talent.models import Provider

    if user.role == "freelancer" or Provider.objects.filter(owner_user=user).exists():
        return
    raise PermissionDenied("Only freelancers can write proposals.")


class ProposalInput(drf.Serializer):
    coverLetter = drf.CharField(max_length=8000, allow_blank=True, required=False)
    price = drf.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal("0.01"),
        max_value=Decimal("999999999"),
        allow_null=True,
        required=False,
    )
    currency = drf.CharField(max_length=3, allow_blank=True, required=False)
    timeline = drf.CharField(max_length=120, allow_blank=True, required=False)

    def validate_currency(self, value):
        value = value.strip().upper()
        if value and not _CURRENCY.match(value):
            raise drf.ValidationError("Use a 3-letter currency code, for example USD.")
        return value


class ProposalCreateInput(ProposalInput):
    requestId = drf.UUIDField()


_FIELDS = {
    "coverLetter": "cover_letter",
    "price": "price",
    "currency": "currency",
    "timeline": "timeline",
}


def _apply(proposal, data):
    for key, attr in _FIELDS.items():
        if key in data:
            value = data[key]
            setattr(proposal, attr, value.strip() if isinstance(value, str) else value)
    # A price with no currency is never saved: currency is explicit, not guessed.
    if proposal.price is not None and not proposal.currency:
        raise ValidationError({"currency": "Choose a currency for the price."})


def _doc(p: Proposal) -> dict:
    """Shape used by the freelancer proposals page (ProposalDoc), plus real fields."""
    price = float(p.price) if p.price is not None else 0
    return {
        "id": str(p.uuid),
        "opportunityId": str(p.request.uuid),
        "opportunityTitle": p.request.title,
        "client": p.request.owner_name,
        "status": p.status,
        "value": price,
        "currency": p.currency,
        "sentAt": p.sent_at.isoformat() if p.sent_at else None,
        "scope": [],
        "approach": [p.cover_letter] if p.cover_letter else [],
        "timeline": (
            [{"phase": "Delivery", "duration": p.timeline, "output": ""}] if p.timeline else []
        ),
        "price": [{"line": "Total", "amount": price}] if p.price is not None else [],
        "evidence": [],
        "caseStudies": [],
        "terms": [],
        "aiNotes": [],
        "coverLetter": p.cover_letter,
        "timelineText": p.timeline,
        "priceAmount": str(p.price) if p.price is not None else None,
    }


def _client_doc(p: Proposal) -> dict:
    name = f"{p.freelancer.first_name} {p.freelancer.last_name}".strip()
    return {
        "id": str(p.uuid),
        "requestId": str(p.request.uuid),
        "requestTitle": p.request.title,
        "freelancerName": name,
        "coverLetter": p.cover_letter,
        "price": str(p.price) if p.price is not None else None,
        "currency": p.currency,
        "timeline": p.timeline,
        "status": p.status,
        "sentAt": p.sent_at.isoformat() if p.sent_at else None,
        "expiresAt": p.expires_at.isoformat() if p.expires_at else None,
        "decisionReason": p.decision_reason,
    }


def _mine(user):
    return Proposal.objects.filter(freelancer=user).select_related("request")


class _WriteThrottle(ScopedRateThrottle):
    """Applies the proposal_write limit to writes only; reads are not scoped."""

    def allow_request(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        view.throttle_scope = "proposal_write"
        return super().allow_request(request, view)


class _ProposalBase(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle, _WriteThrottle]


@extend_schema(
    tags=["freelancer"],
    request=ProposalCreateInput,
    responses={200: OpenApiResponse(description="Own proposals"), 201: OpenApiResponse()},
)
class FreelancerProposalsView(_ProposalBase):
    def get(self, request):
        return Response(_list([_doc(p) for p in _mine(request.user)[:200]]))

    def post(self, request):
        _require_freelancer(request.user)
        s = ProposalCreateInput(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data
        req = ClientRequest.objects.filter(uuid=data["requestId"]).first()
        if not req or req.status not in OPEN_REQUEST_STATUSES:
            raise NotFound("Request not found.")
        if req.owner_user_id == request.user.id:
            raise ValidationError({"requestId": "You cannot send a proposal to your own request."})
        p = Proposal(freelancer=request.user, request=req)
        _apply(p, data)
        try:
            with transaction.atomic():
                p.save()
        except IntegrityError:
            raise ValidationError({"requestId": "You already have a live proposal for this."})
        return Response(_doc(p), status=201)


@extend_schema(tags=["freelancer"], request=ProposalInput)
class FreelancerProposalDetailView(_ProposalBase):
    def _get(self, request, proposal_id):
        p = _mine(request.user).filter(uuid=proposal_id).first()
        if not p:
            raise NotFound("Proposal not found.")
        return p

    def get(self, request, proposal_id):
        return Response(_doc(self._get(request, proposal_id)))

    def patch(self, request, proposal_id):
        s = ProposalInput(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        with transaction.atomic():
            p = _mine(request.user).select_for_update(of=("self",)).filter(uuid=proposal_id).first()
            if not p:
                raise NotFound("Proposal not found.")
            if p.status != ProposalStatus.DRAFT:
                return Response({"detail": "Only a draft can be edited."}, status=409)
            _apply(p, s.validated_data)
            p.save()
        return Response(_doc(p))


@extend_schema(tags=["freelancer"], request=None)
class FreelancerProposalSendView(_ProposalBase):
    def post(self, request, proposal_id):
        with transaction.atomic():
            p = _mine(request.user).select_for_update(of=("self",)).filter(uuid=proposal_id).first()
            if not p:
                raise NotFound("Proposal not found.")
            if p.status != ProposalStatus.DRAFT:
                return Response({"detail": "This proposal was already sent."}, status=409)
            if p.request.status not in OPEN_REQUEST_STATUSES:
                return Response({"detail": "This request no longer accepts proposals."}, status=409)
            missing = {}
            if len(p.cover_letter) < MIN_SEND_LETTER:
                missing["coverLetter"] = f"Write at least {MIN_SEND_LETTER} characters."
            if p.price is None:
                missing["price"] = "Type your price before sending."
            if not p.currency:
                missing["currency"] = "Choose a currency."
            if missing:
                raise ValidationError(missing)
            # Spec 10: free monthly limit (off unless the owner sets a number).
            from apps.platform.freelancer_entitlements import check_can_send

            check_can_send(request.user)
            p.status = ProposalStatus.SENT
            p.sent_at = timezone.now()
            p.expires_at = decisions.expiry_from(p.sent_at)
            p.save()
            audit.record(
                "proposal.sent",
                resource_type="proposal",
                resource_id=str(p.uuid),
                after={"request": str(p.request.uuid), "price": str(p.price), "cur": p.currency},
                ip=request.META.get("REMOTE_ADDR"),
            )
            emit(
                "proposal.sent",
                "proposal",
                str(p.uuid),
                {"requestId": str(p.request.uuid), "freelancerId": request.user.id},
            )
        return Response(_doc(p))


@extend_schema(tags=["freelancer"], request=None)
class FreelancerProposalWithdrawView(_ProposalBase):
    def post(self, request, proposal_id):
        with transaction.atomic():
            p = _mine(request.user).select_for_update(of=("self",)).filter(uuid=proposal_id).first()
            if not p:
                raise NotFound("Proposal not found.")
            if p.status not in (ProposalStatus.DRAFT, *PROPOSAL_LIVE):
                return Response({"detail": "This proposal can no longer be withdrawn."}, status=409)
            was_sent = p.status != ProposalStatus.DRAFT
            p.status = ProposalStatus.WITHDRAWN
            p.withdrawn_at = timezone.now()
            p.save()
            if was_sent:
                audit.record(
                    "proposal.withdrawn",
                    resource_type="proposal",
                    resource_id=str(p.uuid),
                    ip=request.META.get("REMOTE_ADDR"),
                )
        return Response(_doc(p))


@extend_schema(
    tags=["org"],
    responses={200: inline_serializer("ClientProposalList", {"results": drf.ListField()})},
)
class OrgProposalsView(_ProposalBase):
    """Proposals sent to requests the caller owns (directly or through an organization)."""

    def get(self, request):
        qs = (
            Proposal.objects.filter(status__in=CLIENT_VISIBLE)
            .filter(
                Q(request__owner_user=request.user)
                | Q(request__organization_id__in=_org_ids(request.user))
            )
            .select_related("request", "freelancer")
            .distinct()
            .order_by("-sent_at")[:200]
        )
        return Response(_list([_client_doc(p) for p in qs]))
