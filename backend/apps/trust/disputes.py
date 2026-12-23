"""
Dispute workflow (Spec 09 task 7).

Stages (Dispute.status): open/evidence = negotiation (NEGOTIATION_DAYS) -> mediation
(MEDIATION_DAYS) -> escalated (a decision waits for a second staff approval) -> resolved.

* Either party opens a dispute on a funded milestone. The milestone moves to `disputed`, which
  freezes it: it cannot be accepted, auto-released, cancelled or partly refunded until decided.
* Parties add evidence and offer splits. The other party may accept a split: that is a settlement.
* Staff with `dispute.manage` mediate and propose a decision. A decision that moves money needs a
  second staff member to approve it (maker/checker) when the milestone is at least
  DISPUTE_CHECKER_MIN_AMOUNT (default 0: always).
* Money moves only through `apps.finance.refunds.apply_dispute_decision`, which locks the
  milestone, posts the ledger entries (unique references, so a repeat cannot post twice) and asks
  the payment provider to return the refunded part. Any failure rolls the whole decision back.
* Deadlines and reminders run in the engine `disputes.run_deadlines`. A missed negotiation
  deadline moves the dispute to mediation. A missed mediation deadline is shown as overdue to
  staff; nobody is decided against automatically.
"""

from __future__ import annotations

import uuid as uuidlib
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, NotFound, PermissionDenied, ValidationError

from apps.core import audit
from apps.core.events import emit
from apps.engagement.models import Dispute, Milestone

from .models import DisputeDecision, DisputeEvidence, DisputeProposal

NEGOTIATION_DAYS = 7
MEDIATION_DAYS = 7
REASONS = ("not_delivered", "quality", "scope", "late", "unresponsive", "other")
OPEN_STATUSES = ("open", "evidence", "mediation", "escalated")
CENT = Decimal("0.01")


class DisputeRefused(APIException):
    status_code = 409
    default_code = "DISPUTE_REFUSED"


def _money(value, *, field="amount") -> Decimal:
    try:
        d = Decimal(str(value)).quantize(CENT)
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError({field: "Send a number."}) from None
    if not d.is_finite() or d < 0:
        raise ValidationError({field: "Send a number of zero or more."})
    return d


def checker_min_amount() -> Decimal:
    return Decimal(str(getattr(settings, "DISPUTE_CHECKER_MIN_AMOUNT", "0")))


# ── who is who ─────────────────────────────────────────────────────────────────
def side_of(user, dispute) -> str | None:
    project = dispute.project
    if project is None:
        return None
    if project.client_user_id and project.client_user_id == user.pk:
        return "client"
    if project.provider is not None and project.provider.owner_user_id == user.pk:
        return "provider"
    return None


def party_dispute(user, dispute_uuid) -> tuple[Dispute, str]:
    """The dispute if the user is a party; 404 otherwise, so ids cannot be probed."""
    try:
        d = (
            Dispute.objects.select_related("project", "project__provider", "milestone")
            .filter(uuid=dispute_uuid)
            .first()
        )
    except (ValueError, TypeError):
        d = None
    side = side_of(user, d) if d else None
    if d is None or side is None:
        raise NotFound("Dispute not found.")
    return d, side


def visible_disputes(user):
    from django.db.models import Q

    return Dispute.objects.filter(
        Q(project__client_user=user) | Q(project__provider__owner_user=user)
    ).select_related("project", "milestone")


def _event(d: Dispute, title: str, detail: str = "", actor=None, by: str = "") -> None:
    d.timeline = [
        *(d.timeline or []),
        {
            "id": uuidlib.uuid4().hex,
            "title": title,
            "at": timezone.now().isoformat(),
            "detail": detail[:500],
            "by": by,
        },
    ]
    d.save(update_fields=["timeline", "updated_at"])
    audit.record(
        f"dispute.{title.lower().replace(' ', '_')}",
        resource_type="dispute",
        resource_id=str(d.uuid),
        after={"detail": detail[:200]},
        actor=actor,
    )


def _notify(users, kind: str, d: Dispute, title: str, body: str) -> None:
    from apps.platform.notify import notify

    for u in users:
        if u is not None:
            notify(u, kind, str(d.uuid), {"title": title, "body": body, "category": "dispute"})


def parties(d: Dispute):
    p = d.project
    return [p.client_user, p.provider.owner_user if p.provider else None] if p else []


def disputable_milestones(user) -> list[dict]:
    from django.db.models import Q

    rows = (
        Milestone.objects.filter(
            Q(project__client_user=user) | Q(project__provider__owner_user=user),
            payment="funded",
        )
        .exclude(state="disputed")
        .select_related("project")
        .order_by("project__name", "position")[:100]
    )
    return [
        {
            "id": str(m.uuid),
            "name": m.name,
            "project": m.project.name,
            "amount": str(m.amount),
            "currency": m.currency,
        }
        for m in rows
    ]


# ── open ───────────────────────────────────────────────────────────────────────
@transaction.atomic
def open_dispute(user, milestone_uuid, reason_code: str, reason: str) -> Dispute:
    from apps.core.authz import visible_projects

    if reason_code not in REASONS:
        raise ValidationError({"reasonCode": f"Use one of {', '.join(REASONS)}."})
    reason = (reason or "").strip()
    if not reason or len(reason) > 4000:
        raise ValidationError({"reason": "Write what went wrong, up to 4000 characters."})
    try:
        ms = (
            Milestone.objects.select_for_update(of=("self",))
            .select_related("project", "project__provider")
            .filter(uuid=milestone_uuid, project__in=visible_projects(user))
            .first()
        )
    except (ValueError, TypeError):
        ms = None
    if ms is None:
        raise NotFound("Milestone not found.")
    project = ms.project
    side = (
        "client"
        if project.client_user_id == user.pk
        else "provider" if project.provider and project.provider.owner_user_id == user.pk else None
    )
    if side is None:
        raise PermissionDenied("Only the client or the provider can open a dispute.")
    if ms.payment != "funded":
        raise DisputeRefused("A dispute can be opened on a funded milestone before it is released.")
    if Dispute.objects.filter(milestone=ms).exclude(status="resolved").exists():
        raise DisputeRefused("This milestone already has an open dispute.")
    try:
        ms.dispute()
    except Exception:  # django-fsm TransitionNotAllowed
        raise DisputeRefused("This milestone cannot be disputed in its current state.") from None
    ms.auto_release_at = None
    ms.save()
    now = timezone.now()
    d = Dispute.objects.create(
        project=project,
        milestone=ms,
        opened_by=user,
        project_label=project.name,
        reason=reason,
        reason_code=reason_code,
        status="open",
        amount=f"{ms.amount} {ms.currency}",
        stage_due_at=now + timedelta(days=NEGOTIATION_DAYS),
    )
    _event(d, "Dispute opened", reason, actor=user, by=side)
    emit("dispute.opened", "dispute", str(d.uuid), {"milestone": str(ms.uuid)})
    _notify(
        [u for u in parties(d) if u and u.pk != user.pk],
        "dispute.opened",
        d,
        "A dispute was opened",
        f"A dispute was opened on {ms.name}. You have {NEGOTIATION_DAYS} days to negotiate.",
    )
    return d


# ── evidence ───────────────────────────────────────────────────────────────────
@transaction.atomic
def add_evidence(user, dispute_uuid, *, kind="text", text="", file_ref="", message_ref=""):
    d, side = party_dispute(user, dispute_uuid)
    if d.status not in OPEN_STATUSES:
        raise DisputeRefused("This dispute is closed.")
    if kind not in ("text", "file", "message"):
        raise ValidationError({"kind": "Use text, file or message."})
    text = (text or "").strip()[:4000]
    if kind == "text" and not text:
        raise ValidationError({"text": "Write your evidence."})
    if kind == "file":
        from apps.files.models import StoredFile

        try:
            ok = StoredFile.objects.filter(
                uuid=file_ref, owner=user, status="complete", scan_status="clean"
            ).exists()
        except (ValueError, TypeError, Exception):  # noqa: BLE001 - bad uuid text
            ok = False
        if not ok:
            raise ValidationError({"fileRef": "Use a file you uploaded that passed the scan."})
    if kind == "message":
        from apps.platform.models import Message

        try:
            ok = Message.objects.filter(uuid=message_ref, conversation__members=user).exists()
        except (ValueError, TypeError, Exception):  # noqa: BLE001
            ok = False
        if not ok:
            raise ValidationError({"messageRef": "Use a message from your own conversation."})
    item = DisputeEvidence.objects.create(
        dispute=d,
        submitted_by=user,
        side=side,
        kind=kind,
        text=text,
        file_ref=str(file_ref) if kind == "file" else "",
        message_ref=str(message_ref) if kind == "message" else "",
    )
    if d.status == "open":
        d.collect_evidence()
        d.save(update_fields=["status", "updated_at"])
    _event(d, "Evidence added", f"{kind} from the {side}", actor=user, by=side)
    return item


# ── proposals and settlement ───────────────────────────────────────────────────────
@transaction.atomic
def propose_split(user, dispute_uuid, amount_to_client, note="") -> DisputeProposal:
    d, side = party_dispute(user, dispute_uuid)
    if d.status not in ("open", "evidence", "mediation"):
        raise DisputeRefused("Splits can be offered during negotiation and mediation.")
    ms = d.milestone
    if ms is None:
        raise DisputeRefused("This dispute is not linked to a milestone.")
    to_client = _money(amount_to_client, field="amountToClient")
    if to_client > ms.amount:
        raise ValidationError({"amountToClient": "More than the milestone amount."})
    DisputeProposal.objects.filter(dispute=d, status="pending").update(status="superseded")
    p = DisputeProposal.objects.create(
        dispute=d,
        proposed_by=user,
        amount_to_client=to_client,
        amount_to_provider=ms.amount - to_client,  # the milestone amount is ours, not the client's
        note=(note or "")[:500],
    )
    _event(
        d,
        "Split proposed",
        f"client {p.amount_to_client}, provider {p.amount_to_provider}",
        actor=user,
        by=side,
    )
    return p


@transaction.atomic
def respond_to_split(user, proposal_uuid, accept: bool) -> DisputeProposal:
    try:
        p = (
            DisputeProposal.objects.select_for_update(of=("self",))
            .select_related(
                "dispute", "dispute__project", "dispute__project__provider", "dispute__milestone"
            )
            .filter(uuid=proposal_uuid)
            .first()
        )
    except (ValueError, TypeError):
        p = None
    side = side_of(user, p.dispute) if p else None
    if p is None or side is None:
        raise NotFound("Proposal not found.")
    d = p.dispute
    if p.proposed_by_id == user.pk:
        raise DisputeRefused("You cannot answer your own proposal.")
    if p.status != "pending" or d.status not in ("open", "evidence", "mediation"):
        raise DisputeRefused("This proposal is no longer open.")
    p.responded_at = timezone.now()
    if not accept:
        p.status = "rejected"
        p.save(update_fields=["status", "responded_at", "updated_at"])
        _event(d, "Split rejected", "", actor=user, by=side)
        return p
    p.status = "accepted"
    p.save(update_fields=["status", "responded_at", "updated_at"])
    decision = DisputeDecision.objects.create(
        dispute=d,
        source="settlement",
        refund_amount=p.amount_to_client,
        rationale="Both parties agreed to this split.",
        decided_by=p.proposed_by,
        approved_by=user,
    )
    _execute(decision)
    return p


# ── staff: mediation and decision ───────────────────────────────────────────────────
def _staff_dispute(dispute_uuid) -> Dispute:
    try:
        d = (
            Dispute.objects.select_for_update(of=("self",))
            .select_related("project", "project__provider", "milestone")
            .filter(uuid=dispute_uuid)
            .first()
        )
    except (ValueError, TypeError):
        d = None
    if d is None:
        raise NotFound("Dispute not found.")
    return d


def _no_conflict(staff, d: Dispute) -> None:
    if side_of(staff, d) is not None:
        raise PermissionDenied("You are a party to this dispute.")


@transaction.atomic
def start_mediation(staff, dispute_uuid) -> Dispute:
    d = _staff_dispute(dispute_uuid)
    _no_conflict(staff, d)
    if d.status not in ("open", "evidence"):
        raise DisputeRefused("This dispute is not in negotiation.")
    d.start_mediation()
    d.stage_due_at = timezone.now() + timedelta(days=MEDIATION_DAYS)
    d.save(update_fields=["status", "stage_due_at", "updated_at"])
    _event(d, "Mediation started", "", actor=staff, by="staff")
    _notify(
        parties(d),
        "dispute.mediation",
        d,
        "Mediation started",
        "A USAM mediator is now handling this dispute.",
    )
    return d


@transaction.atomic
def propose_decision(staff, dispute_uuid, refund_amount, rationale: str) -> DisputeDecision:
    """Maker step. With no checker needed the decision executes now."""
    d = _staff_dispute(dispute_uuid)
    _no_conflict(staff, d)
    if d.status != "mediation":
        raise DisputeRefused("Start mediation before deciding.")
    ms = d.milestone
    if ms is None:
        raise DisputeRefused("This dispute is not linked to a milestone.")
    refund = _money(refund_amount, field="refundAmount")
    if refund > ms.amount:
        raise ValidationError({"refundAmount": "More than the milestone amount."})
    rationale = (rationale or "").strip()
    if not rationale or len(rationale) > 4000:
        raise ValidationError({"rationale": "Explain the decision, up to 4000 characters."})
    DisputeProposal.objects.filter(dispute=d, status="pending").update(status="superseded")
    try:
        decision = DisputeDecision.objects.create(
            dispute=d, refund_amount=refund, rationale=rationale, decided_by=staff
        )
    except IntegrityError:
        raise DisputeRefused("A decision is already waiting.") from None
    _event(d, "Decision proposed", f"refund {refund} of {ms.amount}", actor=staff, by="staff")
    if _needs_checker(ms):
        d.escalate()
        d.save(update_fields=["status", "updated_at"])
        return decision
    _execute(decision)
    return decision


def _needs_checker(ms) -> bool:
    # DISPUTE_CHECKER_MIN_AMOUNT = 0 means every money decision needs a second person.
    return ms.amount >= checker_min_amount()


@transaction.atomic
def approve_decision(staff, dispute_uuid, approve: bool, reason: str = "") -> DisputeDecision:
    """Checker step. Must be a different staff member than the maker."""
    d = _staff_dispute(dispute_uuid)
    _no_conflict(staff, d)
    decision = d.decisions.select_for_update(of=("self",)).filter(status="pending_approval").first()
    if decision is None or d.status != "escalated":
        raise DisputeRefused("No decision is waiting for approval.")
    if decision.decided_by_id == staff.pk:
        raise PermissionDenied("A different staff member must approve this decision.")
    if not approve:
        decision.status = "rejected"
        decision.approved_by = staff
        decision.save(update_fields=["status", "approved_by", "updated_at"])
        d.reopen_mediation()
        d.save(update_fields=["status", "updated_at"])
        _event(d, "Decision rejected", reason, actor=staff, by="staff")
        return decision
    decision.approved_by = staff
    decision.save(update_fields=["approved_by", "updated_at"])
    _execute(decision)
    return decision


def _execute(decision: DisputeDecision) -> None:
    """Run the money through the ledger once, then close the dispute. Atomic: all or nothing."""
    from apps.finance import refunds

    with transaction.atomic():
        decision = DisputeDecision.objects.select_for_update(of=("self",)).get(pk=decision.pk)
        if decision.status == "executed":
            return
        d = (
            Dispute.objects.select_for_update(of=("self",))
            .select_related("milestone")
            .get(pk=decision.dispute_id)
        )
        ms = d.milestone
        refunds.apply_dispute_decision(ms, decision.refund_amount, decided_by=decision.decided_by)
        decision.status = "executed"
        decision.executed_at = timezone.now()
        decision.save(update_fields=["status", "executed_at", "updated_at"])
        d.resolve()
        d.resolution = (
            f"Refund {decision.refund_amount} to the client; "
            f"{ms.amount - decision.refund_amount} to the provider ({decision.source})."
        )[:500]
        d.stage_due_at = None
        d.save(update_fields=["status", "resolution", "stage_due_at", "updated_at"])
        _event(
            d,
            "Dispute resolved",
            d.resolution,
            actor=decision.approved_by or decision.decided_by,
            by="staff",
        )
        emit("dispute.resolved", "dispute", str(d.uuid), {"refund": str(decision.refund_amount)})
        _notify(parties(d), "dispute.resolved", d, "Dispute resolved", d.resolution)


# ── deadlines and reminders (engine) ────────────────────────────────────────────────
REMINDER_DAYS = (3, 1)


def run_deadlines(now=None) -> dict:
    now = now or timezone.now()
    moved = reminded = 0
    for d in Dispute.objects.filter(
        status__in=OPEN_STATUSES, stage_due_at__isnull=False
    ).select_related("project", "project__provider"):
        if d.status in ("open", "evidence") and d.stage_due_at <= now:
            with transaction.atomic():
                d = _staff_dispute(d.uuid)
                if d.status in ("open", "evidence"):
                    d.start_mediation()
                    d.stage_due_at = now + timedelta(days=MEDIATION_DAYS)
                    d.save(update_fields=["status", "stage_due_at", "updated_at"])
                    _event(d, "Negotiation window ended", "Moved to mediation.", by="system")
                    _notify(
                        parties(d),
                        "dispute.mediation",
                        d,
                        "Mediation started",
                        "The negotiation window ended. A USAM mediator will take over.",
                    )
                    moved += 1
            continue
        if d.status in ("open", "evidence"):
            stage = "negotiation"
        elif d.status == "mediation":
            stage = "mediation"
        else:
            continue
        due = [days for days in REMINDER_DAYS if d.stage_due_at - now <= timedelta(days=days)]
        if not due:
            continue
        days = min(due)  # only the nearest reminder; the earlier ones are marked as passed
        sent = list(d.reminders_sent or [])
        if f"{stage}:{days}d" in sent:
            continue
        what = "negotiation window" if stage == "negotiation" else "mediation stage"
        _notify(
            parties(d),
            "dispute.reminder",
            d,
            "Dispute deadline",
            f"The {what} ends in {days} day(s).",
        )
        d.reminders_sent = sent + [f"{stage}:{x}d" for x in due if f"{stage}:{x}d" not in sent]
        d.save(update_fields=["reminders_sent", "updated_at"])
        reminded += 1
    return {"moved_to_mediation": moved, "reminders": reminded}


# ── read models ─────────────────────────────────────────────────────────────────────────
def sla(d: Dispute, now=None) -> dict:
    now = now or timezone.now()
    if d.status == "resolved" or d.stage_due_at is None:
        return {"state": "closed" if d.status == "resolved" else "none", "hoursLeft": None}
    hours = (d.stage_due_at - now).total_seconds() / 3600
    state = "overdue" if hours < 0 else "due_soon" if hours <= 24 else "on_track"
    return {"state": state, "hoursLeft": round(hours, 1)}


def party_view(user, d: Dispute) -> dict:
    side = side_of(user, d)
    return {
        "id": str(d.uuid),
        "side": side,
        "status": d.status,
        "stage": {
            "open": "negotiation",
            "evidence": "negotiation",
            "mediation": "mediation",
            "escalated": "decision",
            "resolved": "closed",
        }[d.status],
        "reasonCode": d.reason_code,
        "reason": d.reason,
        "milestone": (
            {
                "id": str(d.milestone.uuid),
                "name": d.milestone.name,
                "amount": str(d.milestone.amount),
                "currency": d.milestone.currency,
            }
            if d.milestone
            else None
        ),
        "stageDueAt": d.stage_due_at.isoformat() if d.stage_due_at else None,
        "resolution": d.resolution,
        "timeline": d.timeline or [],
        "evidence": [
            {
                "id": str(e.uuid),
                "side": e.side,
                "kind": e.kind,
                "text": e.text,
                "at": e.created_at.isoformat(),
            }
            for e in d.evidence_items.all()
        ],
        "proposals": [
            {
                "id": str(p.uuid),
                "mine": p.proposed_by_id == user.pk,
                "amountToClient": str(p.amount_to_client),
                "amountToProvider": str(p.amount_to_provider),
                "note": p.note,
                "status": p.status,
            }
            for p in d.proposals.all()
        ],
    }
