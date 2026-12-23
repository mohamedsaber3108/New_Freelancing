"""
Deterministic builders for the engagement journey tail:
- interview_kit(candidate, brief) -> InterviewKit
- proposal_draft(candidate, brief, blueprint) -> ProposalDraft (engagement-side)
- freelancer_proposal(...) -> ProposalDoc (freelancer-side)

All shapes match the frontend types exactly. Deterministic now; AI-refined later.
"""

from __future__ import annotations

import uuid as uuidlib
from datetime import date, timedelta


def interview_kit(candidate: dict, brief: dict) -> dict:
    skills = brief.get("skills") or []
    name = candidate.get("name", "Candidate")
    questions = [
        {
            "id": uuidlib.uuid4().hex,
            "question": (
                "Walk me through a project where you delivered "
                f"{brief.get('goal', 'a similar outcome')[:80]}."
            ),
            "intent": "Evidence of relevant delivery",
            "signal": "Depth of hands-on experience",
        },
        {
            "id": uuidlib.uuid4().hex,
            "question": "How would you approach the first two weeks of this engagement?",
            "intent": "Planning and prioritization",
            "signal": "Structured delivery thinking",
        },
        {
            "id": uuidlib.uuid4().hex,
            "question": "What are the biggest risks you'd expect, and how would you mitigate them?",
            "intent": "Risk awareness",
            "signal": "Proactive risk management",
        },
    ]
    for skill in skills[:2]:
        questions.append(
            {
                "id": uuidlib.uuid4().hex,
                "question": (
                    f"How have you used {skill} in production, and what " "tradeoffs did you face?"
                ),
                "intent": f"Depth in {skill}",
                "signal": f"Practical {skill} expertise",
            }
        )
    return {
        "candidateId": candidate.get("id", ""),
        "candidateName": name,
        "questions": questions,
        "scorecard": [
            {"id": "expertise", "criterion": "Technical expertise", "weight": 35},
            {"id": "delivery", "criterion": "Delivery & communication", "weight": 25},
            {"id": "fit", "criterion": "Problem fit", "weight": 25},
            {"id": "risk", "criterion": "Risk management", "weight": 15},
        ],
        "suggestedEvidence": [
            "Portfolio pieces relevant to the goal",
            "References from similar engagements",
            "A short work sample or walkthrough",
        ],
    }


def proposal_draft(candidate: dict, brief: dict, blueprint: dict) -> dict:
    name = candidate.get("name", "Candidate")
    scope = (blueprint or {}).get("scope") or ["Deliver the agreed goal"]
    deliverables = (blueprint or {}).get("deliverables") or ["Agreed deliverables"]
    bp_milestones = (blueprint or {}).get("milestones") or []
    price = float(
        (blueprint or {}).get("budget", {}).get("high")
        or candidate.get("indicativePrice")
        or brief.get("budgetMax")
        or 0
    )
    weeks = (blueprint or {}).get("weeks") or 8

    timeline = [
        {"phase": m.get("name", "Phase"), "weeks": int(m.get("weeks", 2))} for m in bp_milestones
    ] or [{"phase": "Delivery", "weeks": int(weeks)}]

    return {
        "id": uuidlib.uuid4().hex,
        "candidateId": candidate.get("id", ""),
        "candidateName": name,
        "scope": scope,
        "approach": [
            "Discovery and detailed planning",
            "Iterative delivery with milestone reviews",
            "QA, handover and knowledge transfer",
        ],
        "timeline": timeline,
        "price": price,
        "currency": brief.get("currency") or "USD",
        "assumptions": ["Timely stakeholder feedback", "Access to required systems and assets"],
        "exclusions": ["Ongoing maintenance beyond the engagement", "Third-party license costs"],
        "risks": [r.get("risk", "") for r in ((blueprint or {}).get("risks") or [])][:3]
        or ["Scope changes during delivery"],
        "deliverables": deliverables,
        "validUntil": (date.today() + timedelta(days=14)).isoformat(),
    }


def freelancer_proposal(opportunity_id: str, tone: str, provider=None) -> dict:
    """Generate a freelancer-side ProposalDoc (proposal document for an opportunity)."""
    return {
        "id": uuidlib.uuid4().hex,
        "opportunityId": opportunity_id or "",
        "opportunityTitle": "New opportunity",
        "client": "Prospective client",
        "status": "draft",
        "value": 0,
        "currency": "USD",
        "sentAt": None,
        "scope": ["Deliver the requested outcome to agreed acceptance criteria"],
        "approach": ["Discovery", "Iterative delivery", "QA and handover"],
        "timeline": [{"phase": "Delivery", "duration": "4 weeks", "output": "Completed work"}],
        "price": [{"line": "Engagement", "amount": 0}],
        "evidence": [],
        "caseStudies": [],
        "terms": ["Milestone-based payments held in escrow"],
        "aiNotes": [f"Drafted with a {tone or 'professional'} tone. Personalize before sending."],
    }


def create_project_from_order(
    order,
    *,
    provider_name: str,
    engagement: str,
    user=None,
    project_reference: str = "",
    funded: bool = True,
):
    """
    Spawn a delivery Project (+ Milestones) from a funded finance Order.
    Called synchronously from the funding step so hire->fund->project->milestone works
    end to end. Idempotent per order.
    """
    from datetime import date, timedelta
    from decimal import Decimal

    from .models import Milestone, Project, ProjectOutcome

    existing = Project.objects.filter(order=order).first()
    if existing:
        return existing

    project = Project.objects.create(
        client_user=user if (user and getattr(user, "is_authenticated", False)) else None,
        order=order,
        reference=project_reference or f"PRJ-{order.uuid.hex[:8].upper()}",
        name=engagement,
        client_name=(user.email if user and getattr(user, "is_authenticated", False) else "Client"),
        provider_name=provider_name,
        engagement_type=getattr(order, "engagement", "project") or "project",
        state="kickoff",
        health="healthy",
        health_explanation="Kickoff scheduled; all milestones on track.",
        progress=0,
        summary=f"Delivery of {engagement}.",
        currency=order.currency,
        budget_amount=order.total,
        paid_amount=Decimal("0"),
        started_at=date.today(),
        due_at=date.today() + timedelta(weeks=8),
    )
    for i, m in enumerate(order.milestones or []):
        due_str = m.get("due")
        Milestone.objects.create(
            project=project,
            name=m.get("name", f"Milestone {i + 1}"),
            amount=Decimal(str(m.get("amount", 0))),
            currency=order.currency,
            due=due_str or None,
            # A fully funded order holds every milestone in escrow. In per-milestone mode each
            # milestone starts unfunded and is funded by its own payment.
            payment="funded" if funded else "unfunded",
            acceptance="pending",
            position=i,
        )
    ProjectOutcome.objects.create(project=project, acceptance="not_started")
    from .contracts import link_project

    link_project(project, order)  # Spec 08: tie the project to its signed contract and provider
    return project
