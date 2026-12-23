"""Rules for the buying paths. Views stay thin; every number is computed here, server side."""

from __future__ import annotations

import re
import secrets
from datetime import timedelta
from decimal import ROUND_CEILING, Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.core import audit
from apps.core.events import emit
from apps.discovery.bands import _percentile

from .models import (
    BookingStatus,
    ConsultationBooking,
    ConsultationSlot,
    Estimate,
    EstimateRequestStatus,
    Metering,
    SolutionEstimateRequest,
    TeamRequest,
)

CENT = Decimal("0.01")
INVITE_COUNT = 8
MAX_DEADLINE_HOURS = 24 * 14


# ── Solution price band from estimates (req 2.3) ───────────────────────────────────────────
def invite_candidates(solution, client) -> list:
    """Providers asked to estimate: visible on the marketplace, available, rated best first.

    shortcut: this is a plain filter, not the Spec 04 recruiter shortlist (that one is keyed to
    a MatchRequest). Swap it in when a solution request carries a MatchRequest."""
    from apps.talent.models import Availability, ProfileVisibility, Provider

    qs = Provider.objects.filter(
        visibility=ProfileVisibility.MARKETPLACE,
        availability__in=[Availability.AVAILABLE, Availability.LIMITED],
    ).exclude(owner_user=client)
    return list(qs.order_by("-rating", "id")[:INVITE_COUNT])


@transaction.atomic
def open_estimate_request(client, solution, brief: str, deadline_hours: int):
    from apps.marketplace.models import ServiceStatus

    if solution.status != ServiceStatus.PUBLISHED:
        raise NotFound("Solution not found.")
    if not 1 <= deadline_hours <= MAX_DEADLINE_HOURS:
        raise ValidationError({"deadlineHours": f"Use 1 to {MAX_DEADLINE_HOURS}."})
    req = SolutionEstimateRequest.objects.create(
        solution=solution,
        client=client,
        brief=brief[:4000],
        currency=solution.currency,
        deadline=timezone.now() + timedelta(hours=deadline_hours),
    )
    req.invited.set(invite_candidates(solution, client))
    audit.record(
        "estimate.requested",
        resource_type="estimate_request",
        resource_id=str(req.uuid),
        actor=client,
    )
    emit("estimate.requested", "estimate_request", str(req.uuid), {"solution": str(solution.uuid)})
    return req


def price_from(amounts: list[Decimal]) -> tuple[Decimal, int]:
    """Median of the estimates that lie inside the interquartile range. Returns (price, used)."""
    values = sorted(float(a) for a in amounts)
    q1, q3 = _percentile(values, 0.25), _percentile(values, 0.75)
    inside = [v for v in values if q1 <= v <= q3]
    mid = _percentile(inside, 0.5)
    return Decimal(str(round(mid, 2))).quantize(CENT), len(inside)


@transaction.atomic
def close_request(req_id) -> SolutionEstimateRequest:
    req = SolutionEstimateRequest.objects.select_for_update().get(pk=req_id)
    if req.status != EstimateRequestStatus.OPEN:
        return req
    amounts = [e.amount for e in req.estimates.all()]
    req.closed_at = timezone.now()
    req.sample_size = len(amounts)
    if len(amounts) < req.min_estimates:
        # Fewer than the minimum: no price is shown. A price from one bid would be a guess.
        req.status = EstimateRequestStatus.NOT_ENOUGH
    else:
        req.price, req.used_estimates = price_from(amounts)
        req.status = EstimateRequestStatus.PRICED
    req.save()
    emit("estimate.closed", "estimate_request", str(req.uuid), {"status": req.status})
    return req


def close_if_due(req: SolutionEstimateRequest) -> SolutionEstimateRequest:
    if req.status == EstimateRequestStatus.OPEN and req.deadline <= timezone.now():
        return close_request(req.pk)
    return req


def close_due_requests() -> int:
    ids = SolutionEstimateRequest.objects.filter(
        status=EstimateRequestStatus.OPEN, deadline__lte=timezone.now()
    ).values_list("pk", flat=True)
    return sum(1 for pk in ids if close_request(pk))


@transaction.atomic
def submit_estimate(req_uuid, user, amount: Decimal, days: int, notes: str) -> Estimate:
    req = (
        SolutionEstimateRequest.objects.select_for_update()
        .filter(uuid=req_uuid, invited__owner_user=user)
        .first()
    )
    if req is None:  # not invited, or no such request: the same answer
        raise NotFound("Estimate request not found.")
    if req.status != EstimateRequestStatus.OPEN or req.deadline <= timezone.now():
        raise ValidationError({"detail": "This request is closed."})
    provider = req.invited.filter(owner_user=user).first()
    if amount <= 0 or amount >= Decimal("1e12") or days < 1 or days > 3650:
        raise ValidationError({"amount": "Enter an amount and a number of days above zero."})
    try:
        with transaction.atomic():
            est = Estimate.objects.create(
                request=req,
                provider=provider,
                amount=amount.quantize(CENT),
                currency=req.currency,  # the request's currency, never the caller's
                days=days,
                notes=notes[:1000],
            )
    except IntegrityError:
        raise ValidationError({"detail": "You already sent an estimate."}) from None
    if req.estimates.count() >= req.min_estimates:
        close_request(req.pk)
    return est


def offered_first(req: SolutionEstimateRequest) -> list:
    """Providers whose estimate is at or under the price. They get the job first."""
    if req.price is None:
        return []
    return [e.provider for e in req.estimates.select_related("provider") if e.amount <= req.price]


# ── Consultations (req 2.4) ────────────────────────────────────────────────────────────────
def _reference() -> str:
    return "CNS-" + secrets.token_hex(4).upper()


@transaction.atomic
def create_slot(user, expert, start, end) -> ConsultationSlot:
    if expert.provider.owner_user_id != user.id:
        raise NotFound("Expert not found.")
    if end <= start or start <= timezone.now() or end - start > timedelta(hours=8):
        raise ValidationError({"start": "Use a future slot of at most 8 hours."})
    clash = ConsultationSlot.objects.filter(expert=expert, start__lt=end, end__gt=start).exists()
    if clash:
        raise ValidationError({"start": "This overlaps another slot."})
    return ConsultationSlot.objects.create(expert=expert, start=start, end=end)


@transaction.atomic
def book(client, slot_uuid, type_uuid, metering: str, questions: dict) -> ConsultationBooking:
    from apps.marketplace.models import ConsultationType

    if metering not in Metering.values:
        raise ValidationError({"metering": "Use per_slot or per_minute."})
    slot = (
        ConsultationSlot.objects.select_for_update(of=("self",))
        .select_related("expert", "expert__provider")
        .filter(uuid=slot_uuid, expert__is_active=True, start__gt=timezone.now())
        .first()
    )
    ctype = (
        ConsultationType.objects.filter(uuid=type_uuid, expert_id=slot.expert_id).first()
        if slot
        else None
    )
    if slot is None or ctype is None:
        raise NotFound("Slot not found.")
    if slot.expert.provider.owner_user_id == client.id:
        raise PermissionDenied("You cannot book your own slot.")
    if hasattr(slot, "booking"):
        raise ValidationError({"detail": "This slot was just taken."})
    if (slot.end - slot.start) < timedelta(minutes=ctype.duration_minutes):
        raise ValidationError({"detail": "This slot is shorter than the session."})
    booking = ConsultationBooking.objects.create(
        reference=_reference(),
        client=client,
        expert=slot.expert,
        consultation_type=ctype,
        slot=slot,
        slot_start=slot.start,
        slot_end=slot.start + timedelta(minutes=ctype.duration_minutes),
        metering=metering,
        price=ctype.price_amount,  # server price: the request carries no amount
        currency=ctype.currency,
        questions={str(k)[:80]: str(v)[:1000] for k, v in list((questions or {}).items())[:20]},
    )
    audit.record(
        "consultation.booked",
        resource_type="consultation",
        resource_id=booking.reference,
        actor=client,
    )
    return booking


@transaction.atomic
def confirm_paid(booking_id) -> ConsultationBooking:
    """Called by finance settle_consultation_intent once the upfront payment succeeded."""
    b = ConsultationBooking.objects.select_for_update().get(pk=booking_id)
    if b.status == BookingStatus.PENDING_PAYMENT:
        b.status = BookingStatus.CONFIRMED
        b.save(update_fields=["status", "updated_at"])
    return b


def meter(booking: ConsultationBooking, actual_minutes: int) -> tuple[Decimal, Decimal]:
    """(billed, refund) from the pre-authorised price.

    per_slot: the slot price, whatever the call length. per_minute: minutes used (rounded up)
    at price / session minutes, never above the pre-authorised price; the rest is refunded."""
    if booking.metering == Metering.PER_SLOT:
        return booking.price, Decimal("0.00")
    session = booking.consultation_type.duration_minutes or 1
    rate = booking.price / Decimal(session)
    billed = min(booking.price, (rate * Decimal(actual_minutes)).quantize(CENT, ROUND_CEILING))
    return billed, (booking.price - billed).quantize(CENT)


def call_minutes(booking: ConsultationBooking) -> int:
    """Minutes measured by the consultation's call (spec 07), or 0 when no call was held.

    A call still open is ended first, so the provider finishing the booking closes it. The
    measurement is whole minutes rounded up and capped at CALL_MAX_MINUTES. Several rooms for one
    booking (a dropped call, a second try) add up."""
    from apps.realtime import calls

    total = 0
    for room in booking.call_rooms.all():
        if room.status == "open" and room.started_at is not None:
            room = calls.end_room(room, by=booking.expert.provider.owner_user)
        total += room.billable_minutes or 0
    return total


@transaction.atomic
def complete(
    user, reference: str, actual_minutes: int | None, notes: list[str]
) -> ConsultationBooking:
    """Finish a paid consultation. Per-minute billing takes the minutes the call measured; the
    typed `actual_minutes` is only the fallback for a consultation held outside the app."""
    b = (
        ConsultationBooking.objects.select_for_update(of=("self",))
        .select_related("expert", "expert__provider", "consultation_type")
        .filter(reference=reference, expert__provider__owner_user=user)
        .first()
    )
    if b is None:
        raise NotFound("Consultation not found.")
    if b.status != BookingStatus.CONFIRMED:
        raise ValidationError({"detail": "Only a paid, confirmed consultation can be completed."})
    measured = call_minutes(b)
    if measured:
        actual_minutes = measured  # the call's own clock wins over anything typed
    elif actual_minutes is None:
        raise ValidationError({"actualMinutes": "No call was held. Enter the minutes used."})
    if not 1 <= actual_minutes <= 480:
        raise ValidationError({"actualMinutes": "Use 1 to 480."})
    clean = [str(n).strip()[:500] for n in notes if str(n).strip()][:30]
    b.actual_minutes = actual_minutes
    b.minutes_source = "call" if measured else "typed"
    b.billed_amount, b.refund_amount = meter(b, actual_minutes)
    b.notes = clean
    b.status = BookingStatus.COMPLETED
    b.completed_at = timezone.now()
    b.save()
    audit.record(
        "consultation.completed",
        resource_type="consultation",
        resource_id=b.reference,
        after={"billed": str(b.billed_amount), "refund": str(b.refund_amount)},
        actor=user,
    )
    return b


@transaction.atomic
def cancel_booking(user, reference: str) -> ConsultationBooking:
    b = (
        ConsultationBooking.objects.select_for_update()
        .filter(reference=reference)
        .filter(client=user)
        .first()
    )
    if b is None:
        raise NotFound("Consultation not found.")
    if b.status not in (BookingStatus.PENDING_PAYMENT, BookingStatus.CONFIRMED):
        raise ValidationError({"detail": "This consultation can no longer be cancelled."})
    b.status = BookingStatus.CANCELLED
    b.slot = None  # frees the slot for someone else
    b.save(update_fields=["status", "slot", "updated_at"])
    return b


def availability_for(expert, limit: int = 60) -> list[dict]:
    """Free future slots grouped by day, in the shape the expert profile already uses."""
    rows = ConsultationSlot.objects.filter(
        expert=expert, start__gt=timezone.now(), booking__isnull=True
    ).order_by("start")[:limit]
    days: dict[str, dict] = {}
    for s in rows:
        key = s.start.date().isoformat()
        day = days.setdefault(
            key, {"date": key, "label": s.start.strftime("%a %d %b"), "slots": []}
        )
        day["slots"].append({"id": str(s.uuid), "time": s.start.strftime("%H:%M"), "taken": False})
    return list(days.values())


def recap(b: ConsultationBooking) -> dict:
    """The consultation recap. After someone submitted meeting text (`submit_recap_text`) it is
    the meeting.recap result for that text. Before that it is the expert's own notes only, so
    nothing is added that nobody wrote."""
    notes = list(b.notes or [])
    out = {
        "reference": b.reference,
        "summary": notes[0] if notes else "",
        "notes": notes,
        "recommendations": [],
        "nextSteps": [],
        "proceedOptions": [],
    }
    r = b.recap or {}
    if r:
        out.update(
            summary=r.get("summary", ""),
            decisions=list(r.get("decisions", [])),
            nextSteps=[a.get("item", "") for a in r.get("action_items", [])],
            actionItems=list(r.get("action_items", [])),
            proposedChanges=list(r.get("proposed_changes", [])),
            openQuestions=list(r.get("open_questions", [])),
            source="text",
        )
    return out


@transaction.atomic
def submit_recap_text(user, reference: str, text: str, kind: str = "notes") -> tuple:
    """Build the recap from meeting notes or a transcript pasted or uploaded by the client or the
    expert (no video needed). Returns (booking, ai) where `ai` is the queued refinement
    descriptor ({"status", "runId"}); the baseline recap is stored at once."""
    from django.db.models import Q

    from apps.ai.dalel import recap as recap_engine
    from apps.ai.dalel import runtime

    b = (
        ConsultationBooking.objects.select_for_update()
        .filter(reference=reference)
        .filter(Q(client=user) | Q(expert__provider__owner_user=user))
        .first()
    )
    if b is None:
        raise NotFound("Consultation not found.")
    if b.status not in (BookingStatus.CONFIRMED, BookingStatus.COMPLETED):
        raise ValidationError({"detail": "Add a recap after the consultation is paid."})
    text = (text or "").strip()
    if not text:
        raise ValidationError({"text": "Paste the meeting notes or transcript."})
    if len(text) > recap_engine.MAX_TEXT:
        raise ValidationError({"text": f"Use at most {recap_engine.MAX_TEXT} characters."})
    payload = {"text": text, "kind": "transcript" if kind == "transcript" else "notes"}
    baseline = recap_engine.RECAP.baseline(payload, user)
    b.recap = baseline
    b.save(update_fields=["recap", "updated_at"])
    ai = runtime.submit(
        "meeting.recap",
        payload,
        actor=user,
        baseline=baseline,
        subject_ref=f"consultation:{b.reference}",
    )
    audit.record(
        "consultation.recap_text", resource_type="consultation", resource_id=b.reference, actor=user
    )
    return b, ai


# ── Squad builder (req 2.5) ────────────────────────────────────────────────────────────────
_WORD = re.compile(r"[a-z0-9\u0600-\u06ff]{3,}")


def _tokens(text: str) -> set[str]:
    return set(_WORD.findall((text or "").lower()))


def _score(role_tokens: set[str], provider, skill_names: list[str]) -> float:
    if not role_tokens:
        return 0.0
    have = _tokens(" ".join([provider.title, provider.headline, *skill_names]))
    return len(role_tokens & have) / len(role_tokens)


def propose_squad(solution, budget: Decimal, currency: str) -> dict:
    """Greedy: roles with the fewest candidates first; take the best score that still fits.

    Cost of a person = their own hourly rate x 40 h x solution weeks x allocation. A provider
    with no rate, or a rate in another currency, is skipped: no price is invented or converted.

    shortcut: no availability-overlap check (providers publish a status, not a calendar). Add it
    when capacity (Spec 10) exposes free hours per week."""
    from apps.talent.models import Availability, ProfileVisibility, Provider

    weeks = solution.duration_weeks
    if weeks < 1:
        raise ValidationError({"detail": "This solution has no duration, so it cannot be priced."})
    providers = list(
        Provider.objects.filter(
            visibility=ProfileVisibility.MARKETPLACE,
            availability__in=[Availability.AVAILABLE, Availability.LIMITED],
            hourly_rate_amount__gt=0,
            currency=currency,
        ).prefetch_related("provider_skills__skill")
    )
    skills = {p.id: [ps.skill.name for ps in p.provider_skills.all()] for p in providers}
    slots = []  # one entry per person needed
    for role in solution.roles.all():
        for _ in range(role.count):
            slots.append(role)
    options = []
    for role in slots:
        rt = _tokens(role.role)
        cands = []
        for p in providers:
            s = _score(rt, p, skills[p.id])
            if s > 0:
                cost = (
                    p.hourly_rate_amount * 40 * weeks * Decimal(role.allocation_pct) / Decimal(100)
                ).quantize(CENT)
                cands.append((s, cost, p))
        options.append((role, cands))
    order = sorted(range(len(options)), key=lambda i: len(options[i][1]))
    chosen: dict[int, tuple] = {}
    used: set[int] = set()
    left = budget
    for i in order:
        fits = [c for c in options[i][1] if c[2].id not in used and c[1] <= left]
        if fits:
            best = max(fits, key=lambda c: (c[0], -c[1]))
            chosen[i] = best
            used.add(best[2].id)
            left -= best[1]
    assignments, gaps = [], []
    for i, (role, _) in enumerate(options):
        if i in chosen:
            score, cost, p = chosen[i]
            assignments.append(
                {
                    "role": role.role,
                    "providerId": str(p.uuid),
                    "name": p.name,
                    "cost": str(cost),
                    "score": round(score, 2),
                }
            )
        else:
            gaps.append(role.role)
    total = sum((Decimal(a["cost"]) for a in assignments), Decimal("0.00"))
    return {"assignments": assignments, "gaps": gaps, "total": total, "weeks": weeks}


@transaction.atomic
def create_team_request(client, solution, budget: Decimal, currency: str) -> TeamRequest:
    proposal = propose_squad(solution, budget, currency)
    req = TeamRequest.objects.create(
        client=client,
        solution=solution,
        budget=budget,
        currency=currency,
        assignments=proposal["assignments"],
        gaps=proposal["gaps"],
        total=proposal["total"],
    )
    audit.record(
        "team_request.created",
        resource_type="team_request",
        resource_id=str(req.uuid),
        actor=client,
    )
    return req


# ── One contract and one invoice for a squad (req 2.5) ─────────────────────────────────────
@transaction.atomic
def contract_for_team(client, request_uuid) -> TeamRequest:
    """Draft ONE contract for the whole squad through the Spec 08 contract service.

    The first assignment is the lead: the contract is between the client and the lead, with one
    milestone per squad member (named by role and person), so the total and the invoice are single.
    The split between members is stored on the team request and shown to every member.

    shortcut: the whole contract total is paid to the lead; paying the other members their share
    is the lead's job. Spec 08 pays one provider per contract, so splitting the payout to several
    wallets is not built here. The split record is what each member can point to."""
    from apps.engagement import contracts
    from apps.talent.models import Provider

    req = (
        TeamRequest.objects.select_for_update(of=("self",))
        .select_related("solution")
        .filter(uuid=request_uuid, client=client)
        .first()
    )
    if req is None:
        raise NotFound("Team request not found.")
    if req.contract_id:
        return req
    if req.status != "proposed":
        raise ValidationError({"detail": "This team request is not open."})
    if req.gaps:
        raise ValidationError({"detail": f"Fill these roles first: {', '.join(req.gaps)}."})
    if not req.assignments:
        raise ValidationError({"detail": "This squad has nobody assigned."})
    people = {
        str(p.uuid): p
        for p in Provider.objects.filter(
            uuid__in=[a["providerId"] for a in req.assignments]
        ).select_related("owner_user")
    }
    lead = people.get(req.assignments[0]["providerId"])
    if lead is None or lead.owner_user is None:
        raise ValidationError({"detail": "The lead of this squad has no account to contract with."})
    days = (req.solution.duration_weeks * 7) // max(len(req.assignments), 1)
    split = [
        {"role": a["role"], "providerId": a["providerId"], "name": a["name"], "amount": a["cost"]}
        for a in req.assignments
    ]
    contract = contracts.create_contract(
        client=client,
        provider_user=lead.owner_user,
        title=f"Squad: {req.solution.title}"[:255],
        scope=[f"{s['role']}: {s['name']}" for s in split],
        milestones=[
            {"name": f"{s['role']} - {s['name']}", "amount": s["amount"], "days": days}
            for s in split
        ],
        currency=req.currency,
        organization=req.organization,
    )
    req.contract, req.split, req.status = contract, split, "contracted"
    req.save(update_fields=["contract", "split", "status", "updated_at"])
    audit.record(
        "team_request.contracted", resource_type="team_request", resource_id=str(req.uuid),
        after={"contract": str(contract.uuid), "total": str(contract.value_amount)}, actor=client,
    )  # fmt: skip
    return req


def team_invoice(client, request_uuid) -> dict:
    """The single invoice of a squad: one total, one line per member (the internal split)."""
    req = (
        TeamRequest.objects.filter(uuid=request_uuid, client=client)
        .select_related("contract")
        .first()
    )
    if req is None:
        raise NotFound("Team request not found.")
    if req.contract is None:
        raise ValidationError({"detail": "Draft the squad contract first."})
    lines = [{"role": s["role"], "name": s["name"], "amount": s["amount"]} for s in req.split]
    total = sum((Decimal(line["amount"]) for line in lines), Decimal("0.00"))
    return {
        "teamRequestId": str(req.uuid),
        "contractId": str(req.contract.uuid),
        "reference": req.contract.reference,
        "currency": req.currency,
        "total": str(total),
        "lines": lines,
        "note": "One invoice for the squad. The lines show how the total is divided.",
    }
