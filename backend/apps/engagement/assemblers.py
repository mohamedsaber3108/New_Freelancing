"""
Projection assemblers: turn Project/Milestone/... rows into the exact frontend shapes
(ProjectWorkspace, FreelancerProject, PlatformContract, ClientRequest, Dispute, Procurement,
Integration). Money on delivery records is Decimal; workspace finance uses formatted strings.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal


def _fmt(amount, currency="USD") -> str:
    symbol = {"USD": "$", "EUR": "€", "GBP": "£"}.get(currency, "")
    return f"{symbol}{Decimal(str(amount or 0)):,.0f}"


def _iso(d):
    return d.isoformat() if d else ""


# ── AI-PM projection (health explanation + predictions) ──────────────────────
def ai_pm(project) -> dict:
    if project.ai_pm:
        return project.ai_pm
    late = [
        m.name
        for m in project.milestones.all()
        if m.due and m.due < date.today() and m.acceptance != "accepted"
    ]
    blocked = [r.title for r in project.risks.all() if r.severity == "high"]
    return {
        "summary": project.summary or f"{project.name} is {project.get_health_display().lower()}.",
        "changed": [],
        "late": late,
        "blocked": blocked,
        "riskPrediction": (
            "Elevated risk of slippage" if late else "On track for current milestones"
        ),
        "recommendedActions": (
            ["Escalate late milestones", "Confirm dependencies"]
            if late
            else ["Maintain cadence", "Keep stakeholders informed"]
        ),
        "resourceIssue": "None detected",
        "deadlinePrediction": _iso(project.due_at) or "On schedule",
    }


def project_workspace(project) -> dict:
    milestones = list(project.milestones.all())
    return {
        "id": str(project.uuid),
        "name": project.name,
        "client": project.client_name,
        "provider": project.provider_name,
        "engagementType": project.engagement_type,
        "health": project.health,
        "healthExplanation": project.health_explanation,
        "progress": project.progress,
        "startedAt": _iso(project.started_at),
        "dueAt": _iso(project.due_at),
        "summary": project.summary,
        "metrics": project.metrics or [],
        "timeline": project.activity or [],
        "tasks": [
            {"name": col.name, "cards": [_card(c) for c in col.cards.all()]}
            for col in project.task_columns.all()
        ],
        "milestones": [_milestone(m) for m in milestones],
        "deliverables": [_deliverable(d) for d in project.deliverables.all()],
        "files": project.files or [],
        "messages": project.messages or [],
        "meetings": project.meetings or [],
        "approvals": project.approvals or [],
        "changeRequests": [_change_request(cr) for cr in project.change_requests.all()],
        "qa": [
            {"id": str(q.uuid), "check": q.label, "status": q.status, "detail": q.detail}
            for q in project.qa_checks.all()
        ],
        "risks": [_risk(r) for r in project.risks.all() if r.resolved_at is None],
        "dependencies": project.dependencies or [],
        "activity": project.activity or [],
        "aiPm": ai_pm(project),
        "contract": _project_contract(project),
        "finance": _project_finance(project, milestones),
        "outcome": _outcome(project),
    }


def _card(c):
    return {
        "id": str(c.uuid),
        "title": c.title,
        "assignee": c.assignee,
        "priority": c.priority,
        "due": _iso(c.due),
        "dependsOn": c.depends_on,
        "milestoneId": str(c.milestone.uuid) if c.milestone_id else None,
    }


def _milestone(m):
    return {
        "id": str(m.uuid),
        "name": m.name,
        "state": m.state,
        "due": _iso(m.due),
        "progress": m.progress,
        "amount": _fmt(m.amount, m.currency),
        "payment": m.payment,
        "acceptance": m.acceptance,
        "autoReleaseAt": m.auto_release_at.isoformat() if m.auto_release_at else None,
        "deliverables": m.deliverable_labels or [],
    }


def _deliverable(d):
    return {
        "id": str(d.uuid),
        "name": d.name,
        "milestone": (d.milestone.name if d.milestone else ""),
        "submittedAt": (d.submitted_at.isoformat() if d.submitted_at else ""),
        "status": d.status,
        "reviewer": d.reviewer,
        "note": d.note,
    }


def _change_request(cr):
    return {
        "id": str(cr.uuid),
        "title": cr.title,
        "originalScope": cr.original_scope,
        "requestedChange": cr.requested_change,
        "timelineImpact": cr.timeline_impact,
        "budgetImpact": cr.budget_impact,
        "dependencies": cr.dependencies or [],
        "status": cr.status,
        "raisedBy": cr.raised_by,
    }


def _risk(r):
    return {
        "id": str(r.uuid),
        "title": r.title,
        "severity": r.severity,
        "probability": r.probability,
        "impact": r.impact,
        "owner": r.owner,
        "mitigation": r.mitigation,
        "aiRecommendation": r.ai_recommendation,
        "source": r.source,
        "code": r.code,
    }


def _outcome(project):
    o = getattr(project, "outcome", None)
    if not o:
        return {
            "metric": "",
            "baseline": "",
            "target": "",
            "current": "",
            "measurement": "",
            "evidence": [],
            "dependencies": [],
            "confidence": 0,
            "acceptance": "not_started",
        }
    return {
        "metric": o.metric,
        "baseline": o.baseline,
        "target": o.target,
        "current": o.current,
        "measurement": o.measurement,
        "evidence": o.evidence or [],
        "dependencies": o.dependencies or [],
        "confidence": o.confidence,
        "acceptance": o.acceptance,
    }


def _project_contract(project):
    c = project.contract
    if not c:
        return {
            "id": "",
            "type": project.engagement_type,
            "signedAt": "",
            "value": _fmt(project.budget_amount, project.currency),
            "terms": [],
        }
    return {
        "id": str(c.uuid),
        "type": c.contract_type,
        "signedAt": (c.starts_at.isoformat() if c.is_signed and c.starts_at else ""),
        "value": _fmt(c.value_amount, c.currency),
        "terms": [t.get("value", "") for t in (c.terms or [])],
    }


def _project_finance(project, milestones):
    return {
        "milestones": [
            {"label": m.name, "amount": _fmt(m.amount, m.currency), "status": m.payment}
            for m in milestones
        ],
        "invoices": (
            [
                {
                    "id": str(i.uuid),
                    "amount": _fmt(i.amount, i.currency),
                    "status": i.status,
                    "due": _iso(i.due_at),
                }
                for i in project.order.invoices.all()
            ]
            if project.order
            else []
        ),
        "payments": (
            [
                {
                    "id": str(p.uuid),
                    "amount": _fmt(p.amount, p.currency),
                    "method": p.method,
                    "at": p.created_at.date().isoformat(),
                }
                for p in project.order.payment_intents.all()
            ]
            if project.order
            else []
        ),
        "fees": _fmt(project.order.platform_fee if project.order else 0, project.currency),
        "payouts": _fmt(project.paid_amount, project.currency),
        "refunds": _fmt(0, project.currency),
        "credits": _fmt(0, project.currency),
    }


# ── FreelancerProject (provider-side view) ───────────────────────────────────
def freelancer_project(project) -> dict:
    return {
        "id": str(project.uuid),
        "name": project.name,
        "client": project.client_name,
        "engagementType": project.engagement_type,
        "state": project.state,
        "progress": project.progress,
        "budget": float(project.budget_amount),
        "paid": float(project.paid_amount),
        "startedAt": _iso(project.started_at),
        "dueAt": _iso(project.due_at),
        "health": _freelancer_health(project.health),
        "milestones": [
            {
                "id": str(m.uuid),
                "name": m.name,
                "due": _iso(m.due),
                "status": m.acceptance,
                "amount": float(m.amount),
            }
            for m in project.milestones.all()
        ],
        "deliverables": [{"name": d.name, "status": d.status} for d in project.deliverables.all()],
        "risks": [r.title for r in project.risks.all() if r.resolved_at is None],
        "outcomeTargets": (
            [
                {
                    "metric": project.outcome.metric,
                    "target": project.outcome.target,
                    "current": project.outcome.current,
                }
            ]
            if getattr(project, "outcome", None)
            else []
        ),
        "activity": [
            {"at": a.get("at", ""), "text": a.get("detail", a.get("title", ""))}
            for a in (project.activity or [])
        ],
    }


def _freelancer_health(health):
    # ProjectHealth (healthy|at_risk|blocked|critical) -> Freelancer (on_track|at_risk|blocked)
    return {
        "healthy": "on_track",
        "at_risk": "at_risk",
        "blocked": "blocked",
        "critical": "blocked",
    }.get(health, "on_track")


# ── PlatformContract ─────────────────────────────────────────────────────────
def platform_contract(c) -> dict:
    return {
        "id": str(c.uuid),
        "title": c.title,
        "counterparty": c.counterparty,
        "status": c.status,
        "type": c.contract_type,
        "value": _fmt(c.value_amount, c.currency),
        "startsAt": _iso(c.starts_at),
        "endsAt": _iso(c.ends_at),
        "updatedAt": c.updated_at.date().isoformat(),
        "scope": c.scope or [],
        "milestones": c.milestones or [],
        "terms": c.terms or [],
        "signatures": c.signatures or [],
        "documents": c.documents or [],
    }


# ── ClientRequest / Dispute / Procurement / Integration ──────────────────────
def client_request(r) -> dict:
    return {
        "id": str(r.uuid),
        "reference": r.reference,
        "title": r.title,
        "problem": r.problem,
        "status": r.status,
        "budget": r.budget,
        "timeline": r.timeline,
        "createdAt": r.created_at.isoformat(),
        "owner": r.owner_name,
        "approval": r.approval
        or {"required": False, "approver": "", "status": "pending", "note": ""},
        "clarifications": r.clarifications or [],
        "recommendedRoutes": r.recommended_routes or [],
        "quotes": r.quotes or [],
        "matches": r.matches or [],
        "activity": r.activity or [],
    }


def dispute(d) -> dict:
    return {
        "id": str(d.uuid),
        "project": d.project_label,
        "reason": d.reason,
        "status": d.status,
        "openedAt": d.created_at.isoformat(),
        "amount": d.amount,
        "evidence": d.evidence or [],
        "deliverables": d.deliverables or [],
        "messages": d.messages or [],
        "timeline": d.timeline or [],
        "resolution": d.resolution,
    }


def procurement(p) -> dict:
    return {
        "request": p.request or {},
        "approvals": p.approvals or [],
        "vendors": p.vendors or [],
        "quotes": p.quotes or [],
        "recommendation": p.recommendation,
        "po": p.po or {},
        "invoice": p.invoice or {},
    }


def integration(i) -> dict:
    out = {
        "id": i.external_id or str(i.uuid),
        "name": i.name,
        "category": i.category,
        "description": i.description,
        "status": i.status,
    }
    if i.connected_at:
        out["connectedAt"] = i.connected_at.isoformat()
    if i.owner:
        out["owner"] = i.owner
    return out
