"""
Milestone delivery (Spec 08 task 6): submit with deliverables, automated QA, request changes
(counts against the included revisions), open a dispute.

Accepting is not here: it is `apps.trust.engines.accept_milestone` through the existing
`engagement/milestone-accept` endpoint, which is once-only and releases escrow.

QA never blocks anything. It runs on every submission and both sides see the result.
"""

from __future__ import annotations

import ipaddress
from urllib.parse import urlparse

from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, PermissionDenied

from apps.core import audit
from apps.core.authz import can_accept_milestone, visible_projects

from . import milestones as steps
from .access import notify_both
from .models import (
    ChangeRequest,
    Deliverable,
    Dispute,
    Milestone,
    MilestoneState,
    MilestoneSubmission,
)

MAX_FILES = 20
MAX_LINKS = 10
MAX_CHECKLIST = 30


class SubmissionInput(drf.Serializer):
    files = drf.ListField(child=drf.UUIDField(), max_length=MAX_FILES, required=False, default=list)
    links = drf.ListField(
        child=drf.URLField(max_length=500),
        max_length=MAX_LINKS,
        required=False,
        default=list,
    )
    notes = drf.CharField(max_length=4000, allow_blank=True, required=False, default="")
    checklist = drf.ListField(
        child=drf.DictField(), max_length=MAX_CHECKLIST, required=False, default=list
    )

    def validate_links(self, value):
        if any(not v.lower().startswith("https://") for v in value):
            raise drf.ValidationError("Use https links.")
        return value

    def validate_checklist(self, value):
        out = []
        for item in value:
            text = str(item.get("text", "")).strip()[:300]
            if not text:
                raise drf.ValidationError("Each checklist item needs text.")
            out.append({"text": text, "done": bool(item.get("done"))})
        return out


def milestone_for(user, milestone_id) -> Milestone:
    """The milestone, when the user sees its project. Anyone else gets 404."""
    try:
        m = (
            Milestone.objects.filter(project__in=visible_projects(user), uuid=milestone_id)
            .select_related("project", "project__provider")
            .first()
        )
    except (ValueError, TypeError):
        m = None
    if m is None:
        raise NotFound("Milestone not found.")
    return m


def _private_host(host: str) -> bool:
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host in ("localhost",) or host.endswith((".local", ".internal"))
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved


def qa_rules(milestone, files: list, links: list, checklist: list) -> dict:
    """Rules per category. Deterministic, no network: link checks look at the address only.

    shortcut: "links reachable" is a check of the address (https, public host), not a request,
    because a request from the web process to a user-given address is an SSRF risk. A background
    checker with an egress allow-list can do the real request later.
    """
    checks = []
    checks.append(
        {
            "rule": "files_present",
            "status": "passed" if files or links else "failed",
            "detail": f"{len(files)} file(s), {len(links)} link(s)",
        }
    )
    bad = [u for u in links if _private_host(urlparse(u).hostname or "")]
    checks.append(
        {
            "rule": "links_valid",
            "status": "failed" if bad else "passed",
            "detail": f"{len(bad)} link(s) point to a private address" if bad else "Addresses ok",
        }
    )
    if checklist:
        open_items = [c["text"] for c in checklist if not c["done"]]
        checks.append(
            {
                "rule": "checklist_complete",
                "status": "failed" if open_items else "passed",
                "detail": f"{len(open_items)} item(s) open",
            }
        )
    else:
        checks.append(
            {"rule": "checklist_complete", "status": "failed", "detail": "No checklist sent"}
        )
    passed = sum(1 for c in checks if c["status"] == "passed")
    return {
        "status": "passed" if passed == len(checks) else "failed",
        "score": round(passed / len(checks) * 100, 1),
        "checks": checks,
        "blocking": False,  # QA is advice: it never stops the client from accepting
    }


def _files(user, project, ids) -> list[dict]:
    from apps.files.models import FileScope, ScanStatus, StoredFile, UploadStatus

    if not ids:
        return []
    rows = list(
        StoredFile.objects.filter(
            uuid__in=[str(i) for i in ids],
            owner=user,
            scope=FileScope.DELIVERABLE,
            context_id=str(project.uuid),
            status=UploadStatus.READY,
        ).exclude(scan_status=ScanStatus.BLOCKED)
    )
    if len(rows) != len({str(i) for i in ids}):
        raise drf.ValidationError({"files": "One of the files cannot be attached."})
    return [{"id": str(f.uuid), "name": f.original_name} for f in rows]


def submission_json(s: MilestoneSubmission) -> dict:
    return {
        "id": str(s.uuid),
        "number": s.number,
        "files": s.files,
        "links": s.links,
        "notes": s.notes,
        "checklist": s.checklist,
        "qa": s.qa,
        "reviewComments": s.review_comments,
        "submittedAt": s.created_at.isoformat(),
    }


def submit(user, milestone_id, data: dict) -> tuple[Milestone, MilestoneSubmission]:
    from apps.trust import engines as trust

    m = milestone_for(user, milestone_id)
    if not steps.can_deliver(user, m.project):
        raise PermissionDenied("Only the provider can submit this milestone.")
    s = SubmissionInput(data=data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    with transaction.atomic():
        files = _files(user, m.project, d["files"])
        ms = steps.submit_milestone(m, user)  # funded check, FSM, auto-release timer
        n = (ms.submissions.aggregate(n=Max("number"))["n"] or 0) + 1
        qa = qa_rules(ms, files, d["links"], d["checklist"])
        sub = MilestoneSubmission.objects.create(
            milestone=ms,
            number=n,
            submitted_by=user,
            files=files,
            links=d["links"],
            notes=d["notes"],
            checklist=d["checklist"],
            qa=qa,
        )
        for f in files:
            Deliverable.objects.create(
                project=ms.project, milestone=ms, name=f["name"][:255], submitted_at=timezone.now()
            )
        for link in d["links"]:
            Deliverable.objects.create(
                project=ms.project, milestone=ms, name=link[:255], submitted_at=timezone.now()
            )
        trust.run_qa(ms)  # the existing record of QA, shown in the trust views
        audit.record(
            "milestone.submitted", resource_type="milestone", resource_id=str(ms.uuid),
            after={"submission": n, "qa": qa["status"]}, actor=user,
        )  # fmt: skip
        client = ms.project.client_user
        notify_both(
            client, "milestone.submitted", ms.uuid,
            ("A milestone is ready for review", ms.name), ("مرحلة جاهزة للمراجعة", ms.name),
            projectId=str(ms.project.uuid),
        )  # fmt: skip
    return ms, sub


def request_changes(user, milestone_id, comments: str) -> tuple[Milestone, ChangeRequest | None]:
    """Client sends the work back. Each request uses one included revision; past the included
    number it also opens a change request, so scope and price are talked about, not assumed."""
    comments = (comments or "").strip()
    if not comments:
        raise drf.ValidationError({"comments": "Say what should change."})
    m = milestone_for(user, milestone_id)
    if not can_accept_milestone(user, m.project):
        raise PermissionDenied("Only the client can ask for changes.")
    with transaction.atomic():
        ms = steps.request_changes(m, user)
        sub = ms.submissions.first()
        if sub is not None:
            sub.review_comments = comments[:4000]
            sub.save(update_fields=["review_comments", "updated_at"])
        cr = None
        if ms.revisions_used > ms.revisions_included:
            cr = ChangeRequest.objects.create(
                project=ms.project,
                title=f"Extra revision: {ms.name}"[:255],
                requested_change=comments[:500],
                raised_by="client",
            )
        audit.record(
            "milestone.changes_requested", resource_type="milestone", resource_id=str(ms.uuid),
            after={"used": ms.revisions_used, "included": ms.revisions_included}, actor=user,
        )  # fmt: skip
        provider_user = ms.project.provider.owner_user if ms.project.provider_id else None
        notify_both(
            provider_user, "milestone.changes_requested", ms.uuid,
            ("Changes requested", ms.name), ("طُلبت تعديلات", ms.name),
            projectId=str(ms.project.uuid),
        )  # fmt: skip
    return ms, cr


def open_dispute(user, milestone_id, reason: str, reason_code: str = "other") -> Dispute:
    """Open a dispute on a milestone: the Dispute row, and the milestone goes to `disputed`
    (escrow stays held; the auto-release engine skips projects with an open dispute).

    A funded milestone goes through the Spec 09 function (`trust.disputes.open_dispute`): it sets
    the negotiation deadline and the reason code the Dispute Desk reads. A milestone that is not
    funded keeps the plain record below, because Spec 09 refuses to dispute money that is not held.
    """
    reason = (reason or "").strip()
    if len(reason) < 10:
        raise drf.ValidationError({"reason": "Write at least 10 characters."})
    m = milestone_for(user, milestone_id)
    is_provider = steps.can_deliver(user, m.project)
    if not (is_provider or can_accept_milestone(user, m.project)):
        raise PermissionDenied("Only a party to this project can open a dispute.")
    if m.payment == "funded":
        from apps.trust import disputes as trust_disputes

        return trust_disputes.open_dispute(user, m.uuid, reason_code, reason)
    with transaction.atomic():
        ms = steps._lock(m)
        if ms.state == MilestoneState.DISPUTED:
            raise steps.MilestoneStepRefused("This milestone is already in dispute.")
        ms.dispute()  # FSM: refused (409) from states where money has settled
        ms.auto_release_at = None
        ms.save()
        d = Dispute.objects.create(
            project=ms.project,
            opened_by=user,
            project_label=ms.project.name,
            reason=reason[:2000],
            status="open",
            timeline=[
                {"id": "opened", "title": "Dispute opened", "at": timezone.now().isoformat(),
                 "detail": f"Milestone: {ms.name}"}  # fmt: skip
            ],
        )
        audit.record(
            "dispute.opened", resource_type="dispute", resource_id=str(d.uuid),
            after={"milestone": str(ms.uuid)}, actor=user,
        )  # fmt: skip
        other = (
            ms.project.provider.owner_user
            if (not is_provider and ms.project.provider_id)
            else ms.project.client_user
        )
        notify_both(
            other, "dispute.opened", d.uuid, ("A dispute was opened", ms.name),
            ("تم فتح نزاع", ms.name), projectId=str(ms.project.uuid),
        )  # fmt: skip
    return d
