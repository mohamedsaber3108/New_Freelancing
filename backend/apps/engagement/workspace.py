"""
Project workspace (Spec 08 task 7): one read for both parties, the task board, and the
human-language activity log built from the audit trail.
"""

from __future__ import annotations

from django.db import transaction
from django.db.models import Max
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound

from apps.core.authz import visible_projects
from apps.core.models import AuditLog

from . import assemblers
from .models import Milestone, Project, Task, TaskColumn

DEFAULT_COLUMNS = ("To do", "In progress", "Done")
ASSIGNEES = ("", "client", "provider")
PRIORITIES = ("low", "medium", "high", "urgent")


def project_for(user, project_id) -> Project:
    """A project the user is a party to. Anyone else gets 404."""
    try:
        p = (
            visible_projects(user)
            .select_related("provider", "contract", "order", "outcome")
            .prefetch_related(
                "milestones",
                "deliverables",
                "change_requests",
                "risks",
                "qa_checks",
                "task_columns__cards__milestone",
            )
            .filter(uuid=project_id)
            .first()
        )
    except (ValueError, TypeError):
        p = None
    if p is None:
        raise NotFound("Project not found.")
    return p


def role_in(user, project) -> str:
    if project.provider_id and project.provider.owner_user_id == user.id:
        return "provider"
    return "client"


def workspace(user, project: Project) -> dict:
    data = assemblers.project_workspace(project)
    data["role"] = role_in(user, project)
    if data["role"] == "provider":
        # The client's invoices, card payments and fees are the client's: the provider sees the
        # milestone payment states and what was paid out, nothing more.
        fin = data["finance"]
        data["finance"] = {"milestones": fin["milestones"], "payouts": fin["payouts"]}
    data["milestones"] = [
        {
            **row,
            "revisionsUsed": m.revisions_used,
            "revisionsIncluded": m.revisions_included,
            "submissions": [],
        }
        for row, m in zip(data["milestones"], project.milestones.all())
    ]
    from django.conf import settings

    from apps.realtime import calls

    data["calls"] = calls.project_calls(project) if settings.CALLS_ENABLED else []
    data["money"] = {
        "currency": project.currency,
        "budget": str(project.budget_amount),
        "paid": str(project.paid_amount),
    }
    pack = project.handover_packs.first() if data["role"] == "client" else None
    data["handoverId"] = str(pack.uuid) if pack else None
    c = project.contract
    data["contractRef"] = (
        {"id": str(c.uuid), "status": c.status, "billingMode": c.billing_mode, "version": c.version}
        if c
        else None
    )
    return data


# ── task board ───────────────────────────────────────────────────────────────────
def ensure_columns(project) -> list[TaskColumn]:
    cols = list(project.task_columns.all())
    if not cols:
        cols = [
            TaskColumn.objects.create(project=project, name=n, position=i)
            for i, n in enumerate(DEFAULT_COLUMNS)
        ]
    return cols


class TaskInput(drf.Serializer):
    title = drf.CharField(max_length=255)
    columnId = drf.UUIDField(required=False)
    assignee = drf.ChoiceField(choices=ASSIGNEES, required=False, allow_blank=True)
    priority = drf.ChoiceField(choices=PRIORITIES, required=False)
    due = drf.DateField(required=False, allow_null=True)
    milestoneId = drf.UUIDField(required=False, allow_null=True)


class TaskMove(drf.Serializer):
    columnId = drf.UUIDField(required=False)
    position = drf.IntegerField(min_value=0, max_value=10000, required=False)
    title = drf.CharField(max_length=255, required=False)
    assignee = drf.ChoiceField(choices=ASSIGNEES, required=False, allow_blank=True)
    priority = drf.ChoiceField(choices=PRIORITIES, required=False)
    due = drf.DateField(required=False, allow_null=True)
    milestoneId = drf.UUIDField(required=False, allow_null=True)


def task_json(t: Task, col: TaskColumn | None = None) -> dict:
    return {
        "id": str(t.uuid),
        "title": t.title,
        "columnId": str((col or t.column).uuid),
        "assignee": t.assignee,
        "priority": t.priority,
        "due": t.due.isoformat() if t.due else None,
        "position": t.position,
        "milestoneId": str(t.milestone.uuid) if t.milestone_id else None,
    }


def board(project) -> dict:
    ensure_columns(project)
    out = []
    for col in project.task_columns.prefetch_related("cards__milestone").order_by("position"):
        out.append(
            {
                "id": str(col.uuid),
                "name": col.name,
                "cards": [task_json(t, col) for t in col.cards.all()],
            }
        )
    return {"columns": out}


def _milestone(project, milestone_id):
    if not milestone_id:
        return None
    m = Milestone.objects.filter(project=project, uuid=milestone_id).first()
    if m is None:
        raise drf.ValidationError({"milestoneId": "That milestone is not in this project."})
    return m


def _column(project, column_id, *, default=False) -> TaskColumn:
    cols = ensure_columns(project)
    if not column_id:
        if default:
            return cols[0]
        raise drf.ValidationError({"columnId": "Choose a column."})
    for c in cols:
        if c.uuid == column_id:
            return c
    raise drf.ValidationError({"columnId": "That column is not in this project."})


def create_task(project, data: dict) -> Task:
    s = TaskInput(data=data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    col = _column(project, d.get("columnId"), default=True)
    ms = _milestone(project, d.get("milestoneId"))
    with transaction.atomic():
        top = col.cards.aggregate(m=Max("position"))["m"]
        pos = 0 if top is None else top + 1
        return Task.objects.create(
            column=col,
            title=d["title"].strip(),
            assignee=d.get("assignee", ""),
            priority=d.get("priority", "medium"),
            due=d.get("due"),
            position=pos,
            milestone=ms,
        )


def update_task(project, task_id, data: dict) -> Task:
    s = TaskMove(data=data, partial=True)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    with transaction.atomic():
        t = (
            Task.objects.select_for_update(of=("self",))
            .select_related("column", "milestone")
            .filter(uuid=task_id, column__project=project)
            .first()
        )
        if t is None:
            raise NotFound("Task not found.")
        if "columnId" in d:
            t.column = _column(project, d["columnId"])
        for key, attr in (("title", "title"), ("assignee", "assignee"), ("priority", "priority"),
                          ("due", "due")):  # fmt: skip
            if key in d:
                setattr(t, attr, d[key])
        if "milestoneId" in d:
            t.milestone = _milestone(project, d["milestoneId"])
        t.save()
        if "columnId" in d or "position" in d:
            _reorder(t, d.get("position"))
        t.refresh_from_db()
    return t


def _reorder(task: Task, position: int | None) -> None:
    """Put `task` at `position` in its column and close the gaps."""
    cards = list(task.column.cards.exclude(pk=task.pk).order_by("position", "created_at"))
    at = len(cards) if position is None else min(position, len(cards))
    cards.insert(at, task)
    for i, c in enumerate(cards):
        if c.position != i:
            Task.objects.filter(pk=c.pk).update(position=i)


def delete_task(project, task_id) -> None:
    n, _ = Task.objects.filter(uuid=task_id, column__project=project).delete()
    if not n:
        raise NotFound("Task not found.")


# ── activity log ─────────────────────────────────────────────────────────────────
# audit action -> (English, Arabic). Unknown actions fall back to a readable form of the name.
_PHRASES = {
    "milestone.fund": ("Milestone funded", "تم تمويل المرحلة"),
    "milestone.start": ("Work started on a milestone", "بدأ العمل على مرحلة"),
    "milestone.submit": ("Milestone submitted", "تم تسليم المرحلة"),
    "milestone.submitted": ("Deliverables submitted", "تم تسليم المخرجات"),
    "milestone.accepted": ("Milestone accepted", "تم قبول المرحلة"),
    "milestone.accept": ("Milestone accepted", "تم قبول المرحلة"),
    "milestone.request_revision": ("Changes requested", "طُلبت تعديلات"),
    "milestone.changes_requested": ("Changes requested", "طُلبت تعديلات"),
    "milestone.resume": ("Work resumed after changes", "استؤنف العمل بعد التعديلات"),
    "milestone.release": ("Payment released", "تم صرف الدفعة"),
    "milestone.dispute": ("Milestone disputed", "تم النزاع على المرحلة"),
    "dispute.opened": ("Dispute opened", "تم فتح نزاع"),
    "qa.completed": ("Automated QA finished", "انتهى الفحص الآلي"),
    "contract.signed": ("Contract signed", "تم توقيع العقد"),
    "contract.activated": ("Contract active", "أصبح العقد ساريًا"),
    "contract.ended": ("Contract ended", "انتهى العقد"),
    "contract.version_drafted": ("New contract version drafted", "تمت صياغة نسخة جديدة من العقد"),
    "handover.generated": ("Handover pack prepared", "تم إعداد حزمة التسليم"),
    "handover.approved": ("Handover pack approved", "تم اعتماد حزمة التسليم"),
    "timesheet.approved": ("Timesheet approved", "تم اعتماد سجل الساعات"),
}
_KINDS = ("project", "milestone", "contract", "dispute", "timesheet", "handover")


def _words(action: str) -> str:
    return action.replace(".", ": ").replace("_", " ").capitalize()


def activity(project: Project, limit: int = 100) -> list[dict]:
    """Audit rows about the project, its milestones, contracts, disputes and timesheets."""
    ids = {str(project.uuid): "project"}
    ids.update({str(u): "milestone" for u in project.milestones.values_list("uuid", flat=True)})
    if project.contract_id:
        ids[str(project.contract.uuid)] = "contract"
        for u in project.contract.timesheets.values_list("uuid", flat=True):
            ids[str(u)] = "timesheet"
    for u in project.disputes.values_list("uuid", flat=True):
        ids[str(u)] = "dispute"
    for u in project.handover_packs.values_list("uuid", flat=True):
        ids[str(u)] = "handover"
    client_uuid = str(project.client_user.uuid) if project.client_user_id else ""
    provider_uuid = (
        str(project.provider.owner_user.uuid)
        if project.provider_id and project.provider.owner_user_id
        else ""
    )
    rows = AuditLog.objects.filter(resource_id__in=list(ids)).order_by("-created_at")[:limit]
    out = []
    for r in rows:
        en, ar = _PHRASES.get(r.action, (_words(r.action), _words(r.action)))
        who = (
            "client"
            if r.actor_id and r.actor_id == client_uuid
            else "provider" if r.actor_id and r.actor_id == provider_uuid else "system"
        )
        out.append(
            {
                "id": str(r.uuid),
                "at": r.created_at.isoformat(),
                "action": r.action,
                "kind": ids.get(r.resource_id, "project"),
                "actor": who,  # a role, never a name or an id
                "textEn": en,
                "textAr": ar,
            }
        )
    return out
