"""Meeting recaps of a project from pasted or uploaded text (Spec 05 meeting.recap). Works on
text only: notes or a transcript. Any party of the project may add one and read them. The text is
not stored, only the recap; the handover pack carries the recaps to the next provider."""

from __future__ import annotations

from rest_framework.exceptions import NotFound, ValidationError

from apps.core import audit
from apps.core.authz import visible_projects

from .models import ProjectMeetingRecap


def _project(user, project_id):
    try:
        p = visible_projects(user).filter(uuid=project_id).first()
    except (ValueError, TypeError):
        p = None
    if p is None:
        raise NotFound("Project not found.")
    return p


def shape(r: ProjectMeetingRecap) -> dict:
    x = r.recap or {}
    return {
        "id": str(r.uuid),
        "date": r.created_at.date().isoformat(),
        "kind": r.kind,
        "summary": x.get("summary", ""),
        "decisions": x.get("decisions", []),
        "actionItems": x.get("action_items", []),
        "proposedChanges": x.get("proposed_changes", []),
        "openQuestions": x.get("open_questions", []),
    }


def add(user, project_id, text: str, kind: str = "notes") -> tuple[ProjectMeetingRecap, dict]:
    """Store the deterministic recap now; queue the model refinement when the engine is on."""
    from apps.ai.dalel import recap as engine
    from apps.ai.dalel import runtime

    project = _project(user, project_id)
    text = (text or "").strip()
    if not text:
        raise ValidationError({"text": "Paste the meeting notes or transcript."})
    if len(text) > engine.MAX_TEXT:
        raise ValidationError({"text": f"Use at most {engine.MAX_TEXT} characters."})
    kind = "transcript" if kind == "transcript" else "notes"
    payload = {"text": text, "kind": kind}
    baseline = engine.RECAP.baseline(payload, user)
    row = ProjectMeetingRecap.objects.create(
        project=project, author=user, kind=kind, recap=baseline
    )
    ai = runtime.submit(
        "meeting.recap", payload, actor=user, baseline=baseline, subject_ref=f"project:{row.uuid}"
    )
    audit.record(
        "project.meeting_recap", resource_type="project", resource_id=str(project.uuid), actor=user
    )
    return row, ai


def listing(user, project_id) -> list[dict]:
    return [shape(r) for r in _project(user, project_id).meeting_recaps.all()[:100]]
