"""Endpoints of Spec 08 tasks 4 and 6 to 10: milestones, workspace, tasks, timesheets,
digest and risks, continuity."""

from __future__ import annotations

from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.core import audit

from . import continuity, delivery, meeting_recaps, monitoring, timesheets, workspace
from .access import is_client_side
from .models import ChangeRequest
from .views_contracts import Base, _contract, contract_json


# ── milestones ───────────────────────────────────────────────────────────────────
def _ms_json(m, sub=None) -> dict:
    return {
        "id": str(m.uuid),
        "state": m.state,
        "revisionsUsed": m.revisions_used,
        "revisionsIncluded": m.revisions_included,
        "autoReleaseAt": m.auto_release_at.isoformat() if m.auto_release_at else None,
        "submission": delivery.submission_json(sub) if sub else None,
    }


@extend_schema(tags=["engagement"], request=delivery.SubmissionInput)
class MilestoneSubmitView(Base):
    def post(self, request, milestone_id):
        m, sub = delivery.submit(request.user, milestone_id, request.data)
        return Response(_ms_json(m, sub), status=201)


class _Comments(drf.Serializer):
    comments = drf.CharField(max_length=4000)


@extend_schema(tags=["engagement"], request=_Comments)
class MilestoneChangesView(Base):
    def post(self, request, milestone_id):
        s = _Comments(data=request.data)
        s.is_valid(raise_exception=True)
        m, cr = delivery.request_changes(request.user, milestone_id, s.validated_data["comments"])
        return Response({**_ms_json(m), "changeRequestId": str(cr.uuid) if cr else None})


class _Reason(drf.Serializer):
    reason = drf.CharField(max_length=2000)
    reasonCode = drf.CharField(max_length=40, required=False, default="other")  # noqa: N815


@extend_schema(tags=["engagement"], request=_Reason)
class MilestoneDisputeView(Base):
    def post(self, request, milestone_id):
        s = _Reason(data=request.data)
        s.is_valid(raise_exception=True)
        d = delivery.open_dispute(
            request.user,
            milestone_id,
            s.validated_data["reason"],
            s.validated_data["reasonCode"],
        )
        return Response({"disputeId": str(d.uuid), "status": d.status}, status=201)


@extend_schema(tags=["engagement"])
class MilestoneSubmissionsView(Base):
    def get(self, request, milestone_id):
        m = delivery.milestone_for(request.user, milestone_id)
        rows = [delivery.submission_json(s) for s in m.submissions.all()]
        return Response({"count": len(rows), "results": rows, **_ms_json(m)})


# ── workspace ────────────────────────────────────────────────────────────────────
@extend_schema(tags=["engagement"])
class WorkspaceView(Base):
    def get(self, request, project_id):
        p = workspace.project_for(request.user, project_id)
        return Response(workspace.workspace(request.user, p))


@extend_schema(tags=["engagement"])
class ActivityView(Base):
    def get(self, request, project_id):
        p = workspace.project_for(request.user, project_id)
        rows = workspace.activity(p)
        return Response({"count": len(rows), "results": rows})


@extend_schema(tags=["engagement"], request=workspace.TaskInput)
class TasksView(Base):
    def get(self, request, project_id):
        return Response(workspace.board(workspace.project_for(request.user, project_id)))

    def post(self, request, project_id):
        p = workspace.project_for(request.user, project_id)
        t = workspace.create_task(p, request.data)
        return Response(workspace.task_json(t), status=201)


@extend_schema(tags=["engagement"], request=workspace.TaskMove)
class TaskDetailView(Base):
    def patch(self, request, project_id, task_id):
        p = workspace.project_for(request.user, project_id)
        return Response(workspace.task_json(workspace.update_task(p, task_id, request.data)))

    def delete(self, request, project_id, task_id):
        workspace.delete_task(workspace.project_for(request.user, project_id), task_id)
        return Response(status=204)


# ── change requests ──────────────────────────────────────────────────────────────
class _ChangeInput(drf.Serializer):
    title = drf.CharField(max_length=255)
    requestedChange = drf.CharField(max_length=500)
    budgetImpact = drf.CharField(max_length=120, required=False, allow_blank=True, default="")
    timelineImpact = drf.CharField(max_length=120, required=False, allow_blank=True, default="")


class _Decide(drf.Serializer):
    decision = drf.ChoiceField(choices=["approved", "rejected"])


def _cr_json(cr) -> dict:
    return {
        "id": str(cr.uuid),
        "title": cr.title,
        "requestedChange": cr.requested_change,
        "budgetImpact": cr.budget_impact,
        "timelineImpact": cr.timeline_impact,
        "status": cr.status,
        "raisedBy": cr.raised_by,
    }


@extend_schema(tags=["engagement"], request=_ChangeInput)
class ChangeRequestsView(Base):
    def get(self, request, project_id):
        p = workspace.project_for(request.user, project_id)
        return Response({"results": [_cr_json(c) for c in p.change_requests.all()]})

    def post(self, request, project_id):
        p = workspace.project_for(request.user, project_id)
        s = _ChangeInput(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        cr = ChangeRequest.objects.create(
            project=p,
            title=d["title"],
            requested_change=d["requestedChange"],
            budget_impact=d["budgetImpact"],
            timeline_impact=d["timelineImpact"],
            raised_by=workspace.role_in(request.user, p),
        )
        audit.record(
            "change_request.created", resource_type="project", resource_id=str(p.uuid),
            actor=request.user,
        )  # fmt: skip
        return Response(_cr_json(cr), status=201)


@extend_schema(tags=["engagement"], request=_Decide)
class ChangeRequestDecideView(Base):
    def post(self, request, project_id, change_id):
        p = workspace.project_for(request.user, project_id)
        if not is_client_side(request.user, p):
            raise PermissionDenied("Only the client decides on a change request.")
        s = _Decide(data=request.data)
        s.is_valid(raise_exception=True)
        cr = p.change_requests.filter(uuid=change_id).first()
        if cr is None:
            raise NotFound("Change request not found.")
        if cr.status != "pending":
            return Response({"detail": "Already decided."}, status=409)
        cr.status = s.validated_data["decision"]
        cr.save(update_fields=["status", "updated_at"])
        audit.record(
            f"change_request.{cr.status}", resource_type="project", resource_id=str(p.uuid),
            actor=request.user,
        )  # fmt: skip
        return Response(_cr_json(cr))


# ── risks and digest ─────────────────────────────────────────────────────────────
@extend_schema(tags=["engagement"])
class RisksView(Base):
    def get(self, request, project_id):
        p = workspace.project_for(request.user, project_id)
        rows = [
            {
                "id": str(r.uuid),
                "code": r.code,
                "title": r.title,
                "severity": r.severity,
                "impact": r.impact,
                "source": r.source,
            }
            for r in p.risks.all()
            if r.resolved_at is None
        ]
        return Response({"count": len(rows), "results": rows})


@extend_schema(tags=["engagement"])
class DigestView(Base):
    def get(self, request, project_id):
        p = workspace.project_for(request.user, project_id)
        days = 1 if request.query_params.get("days") == "1" else 7
        return Response(monitoring.build_digest(p, days=days))


# ── timesheets ───────────────────────────────────────────────────────────────────
def _week(value) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise drf.ValidationError({"week": "Use a date like 2026-01-05."}) from None


@extend_schema(tags=["contracts"], request=timesheets.EntryInput)
class TimesheetsView(Base):
    def get(self, request, contract_id):
        c = timesheets.contract_for(request.user, contract_id)
        rows = timesheets.sheets(c)
        return Response({"count": len(rows), "results": rows})

    def post(self, request, contract_id):
        e = timesheets.log_time(request.user, contract_id, request.data)
        return Response(
            {"id": str(e.uuid), "date": e.date.isoformat(), "minutes": e.minutes}, status=201
        )


@extend_schema(tags=["contracts"])
class TimeEntryDetailView(Base):
    def delete(self, request, contract_id, entry_id):
        timesheets.delete_entry(request.user, contract_id, entry_id)
        return Response(status=204)


class _Week(drf.Serializer):
    week = drf.DateField()
    reason = drf.CharField(max_length=500, required=False, allow_blank=True, default="")


@extend_schema(tags=["contracts"], request=_Week)
class TimesheetActionView(Base):
    action = ""

    def post(self, request, contract_id):
        s = _Week(data=request.data)
        s.is_valid(raise_exception=True)
        week = s.validated_data["week"]
        if self.action == "submit":
            ts = timesheets.submit(request.user, contract_id, week)
        elif self.action == "approve":
            ts = timesheets.approve(request.user, contract_id, week)
        else:
            ts = timesheets.dispute(request.user, contract_id, week, s.validated_data["reason"])
        return Response(timesheets.sheet_json(ts))


class TimesheetSubmitView(TimesheetActionView):
    action = "submit"


class TimesheetApproveView(TimesheetActionView):
    action = "approve"


class TimesheetDisputeView(TimesheetActionView):
    action = "dispute"


# ── continuity ───────────────────────────────────────────────────────────────────
class _EndInput(drf.Serializer):
    reason = drf.CharField(max_length=500)


@extend_schema(tags=["engagement"], request=_EndInput)
class EndContractView(Base):
    def post(self, request, project_id):
        s = _EndInput(data=request.data)
        s.is_valid(raise_exception=True)
        c, pack = continuity.end_contract(request.user, project_id, s.validated_data["reason"])
        return Response(
            {
                "contract": contract_json(_contract(request.user, c.uuid), request.user),
                "handover": continuity.pack_json(pack, with_content=False),
            },  # fmt: skip
            status=201,
        )


class _MeetingText(drf.Serializer):
    text = drf.CharField(required=False, allow_blank=True, max_length=20000)
    kind = drf.ChoiceField(choices=["notes", "transcript"], default="notes")


@extend_schema(tags=["engagement"], request=_MeetingText)
class MeetingRecapsView(Base):
    """GET the recaps of a project. POST meeting notes or a transcript as JSON {text, kind} or a
    multipart `file` (.txt or .md, up to 200 KB). The deterministic recap comes back at once."""

    parser_classes = [JSONParser, MultiPartParser]

    def get(self, request, project_id):
        return Response({"results": meeting_recaps.listing(request.user, project_id)})

    def post(self, request, project_id):
        upload = request.FILES.get("file")
        if upload is not None:
            name = (upload.name or "").lower()
            if not name.endswith((".txt", ".md")) or upload.size > 200_000:
                raise drf.ValidationError({"file": "Upload a .txt or .md file of up to 200 KB."})
            try:
                text = upload.read().decode("utf-8")
            except UnicodeDecodeError:
                raise drf.ValidationError({"file": "The file must be UTF-8 text."}) from None
            kind = str(request.data.get("kind") or "notes")
        else:
            s = _MeetingText(data=request.data)
            s.is_valid(raise_exception=True)
            text, kind = s.validated_data.get("text", ""), s.validated_data["kind"]
        row, ai = meeting_recaps.add(request.user, project_id, text, kind)
        return Response({**meeting_recaps.shape(row), "ai": ai}, status=201)


@extend_schema(tags=["engagement"])
class HandoverView(Base):
    def get(self, request, pack_id):
        return Response(continuity.read_pack(request.user, pack_id))


class _Invite(drf.Serializer):
    providerId = drf.UUIDField()


@extend_schema(tags=["engagement"], request=_Invite)
class HandoverInviteView(Base):
    def post(self, request, pack_id):
        s = _Invite(data=request.data)
        s.is_valid(raise_exception=True)
        pack = continuity.invite_replacement(request.user, pack_id, s.validated_data["providerId"])
        return Response(continuity.pack_json(pack, with_content=False))


@extend_schema(tags=["engagement"], request=None)
class HandoverApproveView(Base):
    def post(self, request, pack_id):
        return Response(continuity.pack_json(continuity.approve_pack(request.user, pack_id)))
