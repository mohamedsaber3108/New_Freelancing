"""progress.digest. Baseline: a template over the period's project events (no model)."""

from __future__ import annotations

import json
from datetime import timedelta

from ..schema import List, Obj, Str
from .base import define, no_new_numbers

SCHEMA = Obj(
    {
        "headline": Str(max_len=300),
        "done": List(Str(max_len=300), max_items=10),
        "in_progress": List(Str(max_len=300), max_items=10),
        "needs_your_action": List(Str(max_len=300), max_items=10),
        "risks": List(Str(max_len=300), max_items=10),
    }
)

# Event status -> digest section.
_SECTION = {
    "done": "done",
    "in_progress": "in_progress",
    "needs_action": "needs_your_action",
    "risk": "risks",
}


def collect_events(project, since, until) -> list[dict]:
    """Real events of one project in [since, until): milestone changes, change requests, risks."""
    from apps.engagement.models import ChangeRequest, Milestone, ProjectRisk

    events = []
    for m in Milestone.objects.filter(project=project, updated_at__gte=since, updated_at__lt=until):
        status = {
            "accepted": "done",
            "released": "done",
            "in_progress": "in_progress",
            "funded": "in_progress",
            "submitted": "needs_action",
            "revision_requested": "in_progress",
            "disputed": "risk",
        }.get(m.state)
        if status:
            events.append(
                {
                    "type": f"milestone_{m.state}",
                    "date": m.updated_at.date().isoformat(),
                    "title": m.name,
                    "status": status,
                }
            )
    for c in ChangeRequest.objects.filter(
        project=project, created_at__gte=since, created_at__lt=until
    ):
        events.append(
            {
                "type": "change_request",
                "date": c.created_at.date().isoformat(),
                "title": c.title,
                "status": "needs_action" if c.status == "pending" else "done",
            }
        )
    for r in ProjectRisk.objects.filter(
        project=project,
        created_at__gte=since,
        created_at__lt=until,
        severity__in=["medium", "high"],
    ):
        events.append(
            {
                "type": "risk",
                "date": r.created_at.date().isoformat(),
                "title": r.title,
                "status": "risk",
            }
        )
    return sorted(events, key=lambda e: (e["date"], e["title"]))


def _line(e: dict) -> str:
    return f"{e['title']} ({e['date']})"


def _baseline(payload: dict, actor) -> dict:
    sections = {v: [] for v in _SECTION.values()}
    for e in payload.get("events", []):
        sections[_SECTION.get(e.get("status"), "in_progress")].append(_line(e))
    lead = (
        sections["needs_your_action"]
        or sections["risks"]
        or sections["done"]
        or sections["in_progress"]
    )
    name = (payload.get("project") or {}).get("name", "")
    headline = (f"{name}: {lead[0]}" if lead else f"{name}: no change in this period.").strip(": ")
    return {"headline": headline, **sections}


def _message(payload, baseline) -> str:
    return (
        f"<project>{json.dumps(payload.get('project') or {}, ensure_ascii=False)}</project>\n"
        f"<period>{json.dumps(payload.get('period') or {})}</period>\n<events>\n"
        + json.dumps(payload.get("events", []), ensure_ascii=False)
        + "\n</events>"
    )


def _check(payload, baseline):
    source = _message(payload, baseline)

    def check(ai):
        no_new_numbers(
            source,
            ai["headline"],
            *ai["done"],
            *ai["in_progress"],
            *ai["needs_your_action"],
            *ai["risks"],
        )

    return check


DIGEST = define(
    name="progress.digest",
    schema=SCHEMA,
    baseline=_baseline,
    user_message=_message,
    merge=lambda payload, baseline, ai: ai,
    check=_check,
    confident=lambda payload, baseline: not payload.get("events"),
    audience="internal",
    interactive=False,
)


def period_for(now) -> dict:
    return {"from": (now - timedelta(days=1)).date().isoformat(), "to": now.date().isoformat()}
