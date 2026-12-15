"""
Risk monitor and progress digest (Spec 08 task 9).

Risk flags are `ProjectRisk` rows with source "monitor". Three rules:
  milestone_due_soon   a milestone is due within 48 hours and was not submitted
  provider_silent      no provider activity for 5 days on a project with open work
  many_revisions       more than 2 requests for changes on one milestone

A flag is created once per (project, rule, milestone), notifies the client once, and is marked
resolved when the condition clears. The digest uses the Spec 05 `progress.digest` baseline
(deterministic bullet list from real events). It never calls a model here; when Spec 05's
engine is live it writes its own AI digest through its own batch.
"""

from __future__ import annotations

from datetime import timedelta

from django.db.models import Max
from django.utils import timezone

from apps.ai.dalel.digest import DIGEST, collect_events

from .access import notify_both
from .models import MilestoneState, MilestoneSubmission, Project, ProjectRisk, Task, TimeEntry

DUE_SOON = timedelta(hours=48)
SILENT_AFTER = timedelta(days=5)
MAX_REVISIONS = 2
_WORKING = (MilestoneState.FUNDED, MilestoneState.IN_PROGRESS, MilestoneState.REVISION_REQUESTED)
_TEXT = {
    "milestone_due_soon": (
        ("A milestone is due soon", "Due within 48 hours and not submitted yet: "),
        ("مرحلة تقترب من موعدها", "موعدها خلال 48 ساعة ولم تُسلَّم بعد: "),
        "medium",
    ),
    "provider_silent": (
        ("No provider activity", "No activity from the provider for 5 days on "),
        ("لا نشاط من مقدم الخدمة", "لا يوجد نشاط من مقدم الخدمة منذ 5 أيام في "),
        "medium",
    ),
    "many_revisions": (
        ("Many change requests", "More than 2 requests for changes on "),
        ("طلبات تعديل كثيرة", "أكثر من طلبين للتعديل على "),
        "high",
    ),
}


def _last_provider_activity(project):
    cands = [
        MilestoneSubmission.objects.filter(milestone__project=project).aggregate(
            m=Max("created_at")
        )["m"],
        Task.objects.filter(column__project=project).aggregate(m=Max("updated_at"))["m"],
        project.contract_id
        and TimeEntry.objects.filter(contract_id=project.contract_id).aggregate(
            m=Max("created_at")
        )["m"],
        project.created_at,
    ]
    return max(c for c in cands if c)


def _conditions(project, now) -> dict[str, str]:
    """{code: subject name} of the rules that hold now. The code includes the milestone."""
    out = {}
    today = now.date()
    working = [m for m in project.milestones.all() if m.state in _WORKING]
    for m in working:
        if (
            m.due
            and today <= m.due <= (now + DUE_SOON).date()
            and m.state != MilestoneState.SUBMITTED
        ):
            out[f"milestone_due_soon:{m.uuid}"] = m.name
    if working and now - _last_provider_activity(project) >= SILENT_AFTER:
        out["provider_silent"] = project.name
    for m in project.milestones.all():
        if m.revisions_used > MAX_REVISIONS and m.state not in (
            MilestoneState.RELEASED,
            MilestoneState.REFUNDED,
            MilestoneState.SPLIT,
        ):
            out[f"many_revisions:{m.uuid}"] = m.name
    return out


def scan_project(project, now=None) -> dict:
    now = now or timezone.now()
    live = _conditions(project, now)
    existing = {r.code: r for r in project.risks.filter(source="monitor", resolved_at__isnull=True)}
    created = resolved = 0
    for code, subject in live.items():
        if code in existing:
            continue
        rule = code.split(":")[0]
        en, ar, severity = _TEXT[rule]
        ProjectRisk.objects.create(
            project=project,
            title=f"{en[0]}: {subject}"[:255],
            severity=severity,
            impact=en[1] + subject,
            owner="provider",
            source="monitor",
            code=code,
        )
        created += 1
        notify_both(
            project.client_user, f"risk.{rule}", f"{project.uuid}:{code}",
            (en[0], en[1] + subject), (ar[0], ar[1] + subject), projectId=str(project.uuid),
        )  # fmt: skip
    for code, risk in existing.items():
        if code not in live:
            risk.resolved_at = now
            risk.save(update_fields=["resolved_at", "updated_at"])
            resolved += 1
    return {"created": created, "resolved": resolved}


def scan_all(now=None) -> dict:
    now = now or timezone.now()
    total = {"projects": 0, "created": 0, "resolved": 0}
    qs = (
        Project.objects.exclude(state="accepted")
        .prefetch_related("milestones")
        .order_by("-updated_at")[:1000]
    )
    for p in qs:
        r = scan_project(p, now)
        total["projects"] += 1
        total["created"] += r["created"]
        total["resolved"] += r["resolved"]
    return total


# ── digest ───────────────────────────────────────────────────────────────────────
def build_digest(project, now=None, days: int = 7) -> dict:
    """The deterministic digest of the last `days` days: headline and four bullet lists."""
    now = now or timezone.now()
    since = now - timedelta(days=days)
    events = collect_events(project, since, now)
    payload = {
        "project": {"id": str(project.uuid), "name": project.name},
        "period": {"from": since.date().isoformat(), "to": now.date().isoformat()},
        "events": events,
    }
    return {**DIGEST.baseline(payload, None), "period": payload["period"], "events": len(events)}


def _period_days(user, now) -> int:
    """Days the digest covers today for this user, or 0 when none is due (off, or not Sunday)."""
    from apps.platform.models import NotificationPreference

    pref = NotificationPreference.objects.filter(user=user).values_list("digest", flat=True).first()
    pref = pref or "daily"
    if pref == "off":
        return 0
    if pref == "daily":
        return 1
    return 7 if now.weekday() == 6 else 0  # weekly digests go out on Sunday


def send_digests(now=None) -> dict:
    """Engine body: one digest per active project to its client, by their preference."""
    from apps.ai.models import AIJob

    now = now or timezone.now()
    sent = 0
    for project in (
        Project.objects.exclude(state="accepted")
        .filter(client_user__isnull=False)
        .select_related("client_user")
        .order_by("-updated_at")[:500]
    ):
        days = _period_days(project.client_user, now)
        if not days:
            continue
        ref = f"{project.uuid}:{now.date().isoformat()}"
        if AIJob.objects.filter(engine="progress.digest", subject_ref=ref).exists():
            continue  # Spec 05's own daily digest already covered today
        d = build_digest(project, now, days=days)
        if not d["events"]:
            continue
        bullets = [x for k in ("needs_your_action", "risks", "done", "in_progress") for x in d[k]]
        body = d["headline"] + "\n" + "\n".join(f"- {b}" for b in bullets[:8])
        n = notify_both(
            project.client_user, "project.digest", ref,
            (f"Progress: {project.name}", body),
            (f"تقدم المشروع: {project.name}", d["headline"]),
            projectId=str(project.uuid),
        )  # fmt: skip
        sent += bool(n)
    return {"sent": sent}
