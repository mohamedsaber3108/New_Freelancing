"""Buying-path API. Everything here needs a login; every lookup is scoped to the caller."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers as drf
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import services
from .models import (
    ConsultationBooking,
    ConsultationSlot,
    EstimateRequestStatus,
    SolutionEstimateRequest,
)

OK = {200: OpenApiResponse(description="ok")}


def _solution(uuid):
    from apps.marketplace.models import ServiceStatus, Solution

    s = Solution.objects.filter(uuid=uuid, status=ServiceStatus.PUBLISHED).first()
    if s is None:
        raise NotFound("Solution not found.")
    return s


def _amount(raw, field="amount") -> Decimal:
    try:
        d = Decimal(str(raw))
    except (InvalidOperation, ValueError):
        raise ValidationError({field: "Enter a number."}) from None
    if not d.is_finite() or d <= 0 or d >= Decimal("1e12"):
        raise ValidationError({field: "Enter an amount above zero."})
    return d


# ── Estimates ───────────────────────────────────────────────────────────────────────────────
def _request_json(req: SolutionEstimateRequest, *, client_view: bool) -> dict:
    out = {
        "id": str(req.uuid),
        "solutionId": str(req.solution.uuid),
        "status": req.status,
        "deadline": req.deadline.isoformat(),
        "minEstimates": req.min_estimates,
        "brief": req.brief,
    }
    if client_view:
        out["invited"] = req.invited.count()
        out["received"] = req.estimates.count()
        if req.status == EstimateRequestStatus.PRICED:
            out["price"] = {
                "amount": str(req.price),
                "currency": req.currency,
                "sampleSize": req.sample_size,
                "usedEstimates": req.used_estimates,
                "basis": "Median of the estimates inside the interquartile range",
            }
            out["offeredFirst"] = [p.name for p in services.offered_first(req)]
        elif req.status == EstimateRequestStatus.NOT_ENOUGH:
            out["message"] = "Not enough estimates arrived, so no price is shown."
    return out


class _OpenIn(drf.Serializer):
    brief = drf.CharField(max_length=4000, allow_blank=True, default="")
    deadlineHours = drf.IntegerField(default=72)


@extend_schema(tags=["buying"], request=_OpenIn, responses=OK)
class SolutionEstimateRequestsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, solution_uuid):
        s = _OpenIn(data=request.data)
        s.is_valid(raise_exception=True)
        req = services.open_estimate_request(
            request.user,
            _solution(solution_uuid),
            s.validated_data["brief"],
            s.validated_data["deadlineHours"],
        )
        return Response(_request_json(req, client_view=True), status=status.HTTP_201_CREATED)


@extend_schema(tags=["buying"], responses=OK)
class EstimateRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, request_uuid):
        req = (
            SolutionEstimateRequest.objects.filter(uuid=request_uuid, client=request.user)
            .select_related("solution")
            .first()
        )
        if req is None:
            raise NotFound("Estimate request not found.")
        req = services.close_if_due(req)
        return Response(_request_json(req, client_view=True))


@extend_schema(tags=["buying"], responses=OK)
class InvitedEstimateRequestsView(APIView):
    """Requests this provider was asked to estimate. Other providers' amounts are never shown."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = (
            SolutionEstimateRequest.objects.filter(
                invited__owner_user=request.user, status=EstimateRequestStatus.OPEN
            )
            .select_related("solution")
            .distinct()[:50]
        )
        return Response({"results": [_request_json(r, client_view=False) for r in rows]})


class _EstimateIn(drf.Serializer):
    amount = drf.CharField()
    days = drf.IntegerField(min_value=1, max_value=3650)
    notes = drf.CharField(max_length=1000, allow_blank=True, default="")


@extend_schema(tags=["buying"], request=_EstimateIn, responses=OK)
class SubmitEstimateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, request_uuid):
        s = _EstimateIn(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        est = services.submit_estimate(
            request_uuid, request.user, _amount(d["amount"]), d["days"], d["notes"]
        )
        return Response(
            {"id": str(est.uuid), "amount": str(est.amount), "currency": est.currency},
            status=status.HTTP_201_CREATED,
        )


# ── Consultations ───────────────────────────────────────────────────────────────────────────
def _booking_json(b: ConsultationBooking) -> dict:
    return {
        "reference": b.reference,
        "expertName": b.expert.name,
        "consultationType": b.consultation_type.label,
        "durationMinutes": b.consultation_type.duration_minutes,
        "price": {"amount": str(b.price), "currency": b.currency},
        "date": b.slot_start.date().isoformat(),
        "time": b.slot_start.strftime("%H:%M"),
        "timezone": b.expert.timezone,
        "status": b.status,
        "metering": b.metering,
        "paymentRequired": b.status == "pending_payment",
        "billed": str(b.billed_amount) if b.billed_amount is not None else None,
        # The call room is opened through /calls/rooms (consultationRef) when calls are on.
        "meetingUrl": "",
        "minutesUsed": b.actual_minutes,
        "minutesSource": b.minutes_source or None,
        "joinInstructions": "",
        "agenda": [],
        "refund": str(b.refund_amount) if b.refund_amount is not None else None,
    }


@extend_schema(tags=["buying"], responses=OK)
class ExpertSlotsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, expert_uuid):
        from apps.marketplace.models import Expert

        expert = Expert.objects.filter(uuid=expert_uuid, is_active=True).first()
        if expert is None:
            raise NotFound("Expert not found.")
        rows = ConsultationSlot.objects.filter(
            expert=expert, start__gt=timezone.now(), booking__isnull=True
        )[:100]
        return Response(
            {
                "results": [
                    {"id": str(s.uuid), "start": s.start.isoformat(), "end": s.end.isoformat()}
                    for s in rows
                ]
            }
        )


@extend_schema(tags=["buying"], responses=OK)
class MyConsultationsView(APIView):
    """Bookings the caller made (`asClient`) and bookings on the caller's own expert profiles
    (`asExpert`, with the expert ids to publish slots for)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.marketplace.models import Expert

        base = ConsultationBooking.objects.select_related("expert", "consultation_type")
        mine = base.filter(client=request.user)[:50]
        run = base.filter(expert__provider__owner_user=request.user)[:50]
        experts = Expert.objects.filter(provider__owner_user=request.user, is_active=True)
        return Response(
            {
                "asClient": [_booking_json(b) for b in mine],
                "asExpert": [_booking_json(b) for b in run],
                "experts": [{"id": str(e.uuid), "name": e.name} for e in experts],
            }
        )


class _SlotIn(drf.Serializer):
    expertId = drf.UUIDField()
    start = drf.DateTimeField()
    end = drf.DateTimeField()


@extend_schema(tags=["buying"], request=_SlotIn, responses=OK)
class CreateSlotView(APIView):
    """The expert publishes a slot. Only the owner of the expert's provider profile can."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        from apps.marketplace.models import Expert

        s = _SlotIn(data=request.data)
        s.is_valid(raise_exception=True)
        expert = (
            Expert.objects.filter(uuid=s.validated_data["expertId"])
            .select_related("provider")
            .first()
        )
        if expert is None:
            raise NotFound("Expert not found.")
        slot = services.create_slot(
            request.user, expert, s.validated_data["start"], s.validated_data["end"]
        )
        return Response({"id": str(slot.uuid)}, status=status.HTTP_201_CREATED)


class _BookIn(drf.Serializer):
    slotId = drf.UUIDField()
    consultationTypeId = drf.UUIDField()
    metering = drf.CharField(default="per_slot")
    answers = drf.DictField(child=drf.CharField(allow_blank=True), default=dict)


@extend_schema(tags=["buying"], request=_BookIn, responses=OK)
class BookConsultationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        s = _BookIn(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        b = services.book(
            request.user, d["slotId"], d["consultationTypeId"], d["metering"], d["answers"]
        )
        return Response(_booking_json(b), status=status.HTTP_201_CREATED)


def _visible_booking(user, reference):
    from django.db.models import Q

    b = (
        ConsultationBooking.objects.filter(reference=reference)
        .filter(Q(client=user) | Q(expert__provider__owner_user=user))
        .select_related("expert", "consultation_type")
        .first()
    )
    if b is None:
        raise NotFound("Consultation not found.")
    return b


@extend_schema(tags=["buying"], responses=OK)
class ConsultationView(APIView):
    """The recap. Text from the expert's notes only."""

    permission_classes = [IsAuthenticated]

    def get(self, request, reference):
        return Response(services.recap(_visible_booking(request.user, reference)))


_RECAP_FILE_MAX = 200_000  # bytes of an uploaded notes or transcript file


class _RecapTextIn(drf.Serializer):
    text = drf.CharField(required=False, allow_blank=True, max_length=20000)
    kind = drf.ChoiceField(choices=["notes", "transcript"], default="notes")


@extend_schema(tags=["buying"], request=_RecapTextIn, responses=OK)
class ConsultationRecapTextView(APIView):
    """Build the recap from text: JSON {text, kind} or a multipart `file` (.txt, .md). The
    client or the expert. The deterministic recap comes back at once; `ai.runId` is polled at
    GET /ai/runs/{id} when the meeting.recap engine is on."""

    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser]

    def post(self, request, reference):
        upload = request.FILES.get("file")
        if upload is not None:
            name = (upload.name or "").lower()
            if not name.endswith((".txt", ".md")) or upload.size > _RECAP_FILE_MAX:
                raise ValidationError({"file": "Upload a .txt or .md file of up to 200 KB."})
            try:
                text = upload.read().decode("utf-8")
            except UnicodeDecodeError:
                raise ValidationError({"file": "The file must be UTF-8 text."}) from None
            kind = str(request.data.get("kind") or "notes")
        else:
            s = _RecapTextIn(data=request.data)
            s.is_valid(raise_exception=True)
            text, kind = s.validated_data.get("text", ""), s.validated_data["kind"]
        b, ai = services.submit_recap_text(request.user, reference, text, kind)
        return Response({**services.recap(b), "ai": ai}, status=status.HTTP_201_CREATED)


class _CompleteIn(drf.Serializer):
    actualMinutes = drf.IntegerField(min_value=1, max_value=480, required=False, allow_null=True)
    notes = drf.ListField(
        child=drf.CharField(max_length=500, allow_blank=True), max_length=30, default=list
    )


@extend_schema(tags=["buying"], request=_CompleteIn, responses=OK)
class CompleteConsultationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, reference):
        s = _CompleteIn(data=request.data)
        s.is_valid(raise_exception=True)
        b = services.complete(
            request.user,
            reference,
            s.validated_data.get("actualMinutes"),
            s.validated_data["notes"],
        )
        return Response(_booking_json(b))


@extend_schema(tags=["buying"], request=None, responses=OK)
class PayConsultationView(APIView):
    """Pay the booking's server-side price upfront. The body carries no amount (only an
    optional billing phone). The client only."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    def post(self, request, reference):
        from apps.finance import funding

        b = ConsultationBooking.objects.filter(reference=reference, client=request.user).first()
        if b is None:
            raise NotFound("Consultation not found.")
        intent = funding.pay_consultation(
            b, request.user, funding.billing_from(request.user, request.data)
        )
        b.refresh_from_db()
        return Response(
            {**_booking_json(b), "payment": {"intentId": str(intent.uuid), "status": intent.status}}
        )


@extend_schema(tags=["buying"], request=None, responses=OK)
class CancelConsultationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, reference):
        return Response(_booking_json(services.cancel_booking(request.user, reference)))


# ── Squads ──────────────────────────────────────────────────────────────────────────────────
class _SquadIn(drf.Serializer):
    solutionId = drf.UUIDField()
    budget = drf.CharField()
    currency = drf.RegexField(r"^[A-Z]{3}$", default="USD")


def _squad_json(proposal: dict) -> dict:
    return {
        "assignments": proposal["assignments"],
        "gaps": proposal["gaps"],
        "total": str(proposal["total"]),
        "weeks": proposal.get("weeks"),
    }


@extend_schema(tags=["buying"], request=_SquadIn, responses=OK)
class SquadProposalView(APIView):
    """Preview a squad. Nothing is stored."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        s = _SquadIn(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        proposal = services.propose_squad(
            _solution(d["solutionId"]), _amount(d["budget"], "budget"), d["currency"]
        )
        return Response(_squad_json(proposal))


@extend_schema(tags=["buying"], request=_SquadIn, responses=OK)
class TeamRequestsView(APIView):
    """Save the squad as one team request (one request, one assignment per role)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        s = _SquadIn(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        req = services.create_team_request(
            request.user, _solution(d["solutionId"]), _amount(d["budget"], "budget"), d["currency"]
        )
        return Response(
            {
                "id": str(req.uuid),
                "status": req.status,
                **_squad_json(
                    {"assignments": req.assignments, "gaps": req.gaps, "total": req.total}
                ),
                "contract": None,  # draft it with POST team-requests/<id>/contract
            },
            status=status.HTTP_201_CREATED,
        )

    def get(self, request):
        from .models import TeamRequest

        rows = TeamRequest.objects.filter(client=request.user).select_related("contract")[:50]
        return Response(
            {
                "results": [
                    {
                        "id": str(r.uuid),
                        "status": r.status,
                        "total": str(r.total),
                        "currency": r.currency,
                        "gaps": r.gaps,
                        "assignments": r.assignments,
                        "contractId": str(r.contract.uuid) if r.contract_id else None,
                    }
                    for r in rows
                ]
            }
        )


@extend_schema(tags=["buying"], request=None, responses=OK)
class TeamContractView(APIView):
    """Draft one contract for the squad. Idempotent: a second call returns the same contract."""

    permission_classes = [IsAuthenticated]

    def post(self, request, request_uuid):
        req = services.contract_for_team(request.user, request_uuid)
        return Response(
            {
                "id": str(req.uuid),
                "status": req.status,
                "contractId": str(req.contract.uuid),
                "reference": req.contract.reference,
                "total": str(req.contract.value_amount),
                "split": req.split,
            },
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["buying"], responses=OK)
class TeamInvoiceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, request_uuid):
        return Response(services.team_invoice(request.user, request_uuid))
