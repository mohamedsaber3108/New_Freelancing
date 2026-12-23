"""
Continuity (Spec 08 task 10): the client ends a contract, a handover pack is generated as a
document record, and a replacement shortlist comes from the Spec 04 recruiter engine.

The new provider sees the pack only after the client approves it.

Money left in escrow when a contract ends is not moved here. It is listed in the pack as
`fundsHeld` (funded milestones that are not settled) and the client is told, so the refund or
release goes through the Spec 06 and Spec 09 flows with a person's decision.

A contract with `replacement_guarantee` gets the shorter REPLACEMENT_GUARANTEE_SLA_HOURS for its
shortlist. Where that flag is set from (the service catalogue) belongs to the catalogue spec: for
now it is a field on the contract that staff set in admin.

The pack's `callDecisions` come from the recaps of the project's calls (Spec 07 task 11); its
`meetingRecaps` come from meeting notes or transcripts a member pasted or uploaded (Spec 05
meeting.recap, no video needed).
"""

from __future__ import annotations

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, PermissionDenied

from apps.core import audit
from apps.core.authz import visible_projects

from .access import is_client_side, notify_both
from .contracts import ContractRefused
from .models import ContractRecord, Dispute, HandoverPack, MilestoneState, Project

_SETTLED = (MilestoneState.RELEASED, MilestoneState.REFUNDED, MilestoneState.SPLIT)


def _client_project(user, project_id) -> Project:
    try:
        p = (
            visible_projects(user)
            .select_related("contract", "provider", "client_user")
            .filter(uuid=project_id)
            .first()
        )
    except (ValueError, TypeError):
        p = None
    if p is None:
        raise NotFound("Project not found.")
    if not is_client_side(user, p):
        raise PermissionDenied("Only the client can do this.")
    return p


def build_content(project: Project) -> dict:
    """The facts a new provider needs. Only what is already in the project: nothing invented."""
    ms = list(project.milestones.all())
    c = project.contract
    cols = list(project.task_columns.prefetch_related("cards"))
    last = max((col.position for col in cols), default=0)
    return {
        "project": {"name": project.name, "reference": project.reference},
        "scope": list(c.scope) if c else [],
        "acceptedMilestones": [
            {"name": m.name, "amount": str(m.amount), "currency": m.currency, "state": m.state}
            for m in ms
            if m.state in (MilestoneState.ACCEPTED, *_SETTLED)
        ],
        "openMilestones": [
            {"name": m.name, "state": m.state, "due": m.due.isoformat() if m.due else None}
            for m in ms
            if m.state not in (MilestoneState.ACCEPTED, *_SETTLED)
        ],
        "files": [{"name": d.name} for d in project.deliverables.all()[:200]],
        "decisions": [
            {"title": cr.title, "status": cr.status, "change": cr.requested_change}
            for cr in project.change_requests.all()[:100]
        ],
        "callDecisions": [
            {
                "date": r.ended_at.date().isoformat() if r.ended_at else None,
                "decisions": r.recap.get("decisions", []),
                "actionItems": r.recap.get("action_items", []),
            }
            for r in project.call_rooms.filter(recap_status="ready").order_by("created_at")[:50]
        ],
        "meetingRecaps": [
            {
                "date": r.created_at.date().isoformat(),
                "summary": r.recap.get("summary", ""),
                "decisions": r.recap.get("decisions", []),
                "actionItems": r.recap.get("action_items", []),
                "proposedChanges": r.recap.get("proposed_changes", []),
                "openQuestions": r.recap.get("open_questions", []),
            }
            for r in project.meeting_recaps.order_by("created_at")[:50]
        ],
        "fundsHeld": [
            {"name": m.name, "amount": str(m.amount), "currency": m.currency, "state": m.state}
            for m in ms
            if m.payment == "funded" and m.state not in _SETTLED
        ],
        "openTasks": [
            {"title": t.title, "column": col.name, "due": t.due.isoformat() if t.due else None}
            for col in cols
            for t in col.cards.all()
            if col.position != last  # the last column is "done"
        ],
    }


def pack_json(pack: HandoverPack, *, with_content=True) -> dict:
    out = {
        "id": str(pack.uuid),
        "projectId": str(pack.project.uuid),
        "createdAt": pack.created_at.isoformat(),
        "approvedAt": pack.approved_at.isoformat() if pack.approved_at else None,
        "toProviderId": str(pack.to_provider.uuid) if pack.to_provider_id else None,
        "matchRequestId": str(pack.match_request.uuid) if pack.match_request_id else None,
    }
    if with_content:
        out["content"] = pack.content
    return out


def end_contract(user, project_id, reason: str) -> tuple[ContractRecord, HandoverPack]:
    """End the contract, write the handover pack, start the replacement shortlist."""
    from apps.search import recruiter

    reason = (reason or "").strip()
    if len(reason) < 5:
        raise drf.ValidationError({"reason": "Say why the contract ends."})
    p = _client_project(user, project_id)
    if p.contract_id is None:
        raise ContractRefused("This project has no contract.")
    with transaction.atomic():
        c = ContractRecord.objects.select_for_update().get(pk=p.contract_id)
        if c.status != "active":
            raise ContractRefused("Only an active contract can be ended.")
        if Dispute.objects.filter(project=p).exclude(status="resolved").exists():
            raise ContractRefused("Settle the open dispute before ending the contract.")
        c.status = "terminated"
        c.ended_at = timezone.now()
        c.end_reason = reason[:500]
        c.save(update_fields=["status", "ended_at", "end_reason", "updated_at"])
        pack = HandoverPack.objects.create(
            project=p, from_provider=p.provider, content=build_content(p)
        )
        remaining = sum(
            (
                m.amount
                for m in p.milestones.all()
                if m.state not in (MilestoneState.ACCEPTED, *_SETTLED)
            ),
            0,
        )
        brief = {
            "goal": p.name[:200],
            "skills": [],
            "industry": "",
            "budgetMax": float(remaining) if remaining else 0,
        }
        hours = settings.REPLACEMENT_GUARANTEE_SLA_HOURS if c.replacement_guarantee else None
        mr = recruiter.create_request(user, brief, hours=hours)
        pack.match_request = mr
        pack.save(update_fields=["match_request", "updated_at"])
        recruiter.enqueue_shortlist(mr)
        audit.record(
            "contract.ended", resource_type="contract", resource_id=str(c.uuid),
            after={"handover": str(pack.uuid)}, reason=reason[:500], actor=user,
        )  # fmt: skip
        audit.record(
            "handover.generated", resource_type="handover", resource_id=str(pack.uuid), actor=user
        )
        notify_both(
            c.provider_user, "contract.ended", c.uuid, ("The client ended the contract", c.title),
            ("أنهى العميل العقد", c.title),
        )  # fmt: skip
        if pack.content["fundsHeld"]:
            notify_both(
                c.owner_user, "contract.funds_held", c.uuid,
                ("Money is still held for this project", c.title),
                ("ما زالت هناك أموال محجوزة لهذا المشروع", c.title),
            )  # fmt: skip
    return c, pack


def _pack_for_client(user, pack_id) -> HandoverPack:
    try:
        pack = (
            HandoverPack.objects.select_related("project", "to_provider")
            .filter(uuid=pack_id)
            .first()
        )
    except (ValueError, TypeError):
        pack = None
    if pack is None or not visible_projects(user).filter(pk=pack.project_id).exists():
        raise NotFound("Handover pack not found.")
    if not is_client_side(user, pack.project):
        raise PermissionDenied("Only the client can do this.")
    return pack


def invite_replacement(user, pack_id, provider_id) -> HandoverPack:
    """Pick one provider from the published shortlist. The pack stays hidden until approved."""
    from apps.talent.models import Provider

    pack = _pack_for_client(user, pack_id)
    mr = pack.match_request
    listed = {s.get("providerId") for s in (mr.shortlist if mr else [])}
    if str(provider_id) not in listed:
        raise ContractRefused("Choose a provider from the shortlist.")
    prov = Provider.objects.filter(uuid=provider_id).first()
    if prov is None:
        raise NotFound("Provider not found.")
    with transaction.atomic():
        pack.to_provider = prov
        pack.save(update_fields=["to_provider", "updated_at"])
        notify_both(
            prov.owner_user, "handover.invited", pack.uuid,
            ("You were invited to continue a project", pack.project.name),
            ("تمت دعوتك لمتابعة مشروع", pack.project.name),
        )  # fmt: skip
        audit.record(
            "handover.invited", resource_type="handover", resource_id=str(pack.uuid), actor=user
        )
    return pack


def approve_pack(user, pack_id) -> HandoverPack:
    pack = _pack_for_client(user, pack_id)
    if pack.to_provider_id is None:
        raise ContractRefused("Invite a replacement provider first.")
    with transaction.atomic():
        pack = HandoverPack.objects.select_for_update().get(pk=pack.pk)
        if pack.approved_at:
            raise ContractRefused("This pack was already approved.")
        pack.approved_at = timezone.now()
        pack.save(update_fields=["approved_at", "updated_at"])
        audit.record(
            "handover.approved", resource_type="handover", resource_id=str(pack.uuid), actor=user
        )
        notify_both(
            pack.to_provider.owner_user, "handover.approved", pack.uuid,
            ("The handover pack is ready", pack.project.name),
            ("حزمة التسليم جاهزة", pack.project.name),
        )  # fmt: skip
    return pack


def read_pack(user, pack_id) -> dict:
    """The client sees the pack at once. The invited provider sees it only once approved."""
    try:
        pack = (
            HandoverPack.objects.select_related("project", "to_provider__owner_user")
            .filter(uuid=pack_id)
            .first()
        )
    except (ValueError, TypeError):
        pack = None
    if pack is None:
        raise NotFound("Handover pack not found.")
    if visible_projects(user).filter(pk=pack.project_id).exists() and is_client_side(
        user, pack.project
    ):
        return pack_json(pack)
    if (
        pack.to_provider_id
        and pack.to_provider.owner_user_id == user.id
        and pack.approved_at is not None
    ):
        return pack_json(pack)
    raise NotFound("Handover pack not found.")
