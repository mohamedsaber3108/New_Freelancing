"""
Freelancer growth/CRM projections — exact frontend shapes. Compute from real data where it
exists (Provider, Projects, Leads, Clients), with empty-but-valid defaults otherwise.
"""

from __future__ import annotations

from .models import ClientRecord, Lead


def _provider_for(user):
    from apps.talent.models import Provider

    return Provider.objects.filter(owner_user=user).first()


def _provider_projects(user):
    from apps.engagement.models import Project

    return Project.objects.filter(provider__owner_user=user)


def overview(user) -> dict:
    provider = _provider_for(user)
    projects = list(_provider_projects(user))
    active = [p for p in projects if p.state != "accepted"]
    return {
        "headline": (
            f"Welcome back, {provider.name}" if provider else "Welcome to your freelancer OS"
        ),
        "metrics": [
            {
                "id": "active",
                "label": "Active projects",
                "value": str(len(active)),
                "tone": "neutral",
            },
            {
                "id": "rating",
                "label": "Rating",
                "value": str(provider.rating if provider else 0),
                "tone": "success",
            },
            {
                "id": "completed",
                "label": "Delivered",
                "value": str(provider.completed_projects if provider else 0),
                "tone": "neutral",
            },
        ],
        "revenue": [],
        "activeProjects": [
            {
                "id": str(p.uuid),
                "name": p.name,
                "client": p.client_name,
                "progress": p.progress,
                "state": p.state,
            }
            for p in active[:6]
        ],
        "deadlines": [],
        "utilisationPct": 0,
        "capacityHours": {"committed": 0, "available": 40},
        "winRatePct": 0,
        "repeatClientsPct": provider.repeat_hire_rate if provider else 0,
        "availability": (provider.availability if provider else "available"),
        "reputationScore": int(provider.success_rate) if provider and provider.success_rate else 0,
        "recommendations": [],
    }


def opportunities(user) -> list[dict]:
    """Open opportunities for the provider — sourced from visible client requests / open work."""
    from apps.engagement.models import ClientRequest, RequestStatus

    reqs = ClientRequest.objects.filter(status__in=[RequestStatus.MATCHING, RequestStatus.QUOTED])[
        :20
    ]
    out = []
    for r in reqs:
        out.append(
            {
                "id": str(r.uuid),
                "title": r.title,
                "summary": r.problem[:200],
                "engagementType": "project",
                "matchScore": 70,
                "whyMatched": [],
                "budget": {"min": 0, "max": 0, "currency": "USD", "model": "fixed"},
                "timeline": r.timeline,
                "startsAt": "",
                "client": {
                    "name": r.owner_name,
                    "type": "client",
                    "country": "",
                    "verified": False,
                    "hires": 0,
                    "rating": 0,
                },
                "clientRisk": "low",
                "clientRiskReasons": [],
                "similarPastWork": [],
                "availabilityFit": {"fits": True, "note": "", "hoursPerWeek": 20},
                "status": "new",
                "postedAt": r.created_at.isoformat(),
                "skills": [],
            }
        )
    return out


def opportunity_action(user, opp_id, action) -> dict:
    status = {"accept": "accepted", "save": "saved", "ignore": "ignored"}.get(action, "new")
    return {
        "id": opp_id,
        "title": "",
        "summary": "",
        "engagementType": "project",
        "matchScore": 0,
        "whyMatched": [],
        "budget": {"min": 0, "max": 0, "currency": "USD", "model": "fixed"},
        "timeline": "",
        "startsAt": "",
        "client": {
            "name": "",
            "type": "client",
            "country": "",
            "verified": False,
            "hires": 0,
            "rating": 0,
        },
        "clientRisk": "low",
        "clientRiskReasons": [],
        "similarPastWork": [],
        "availabilityFit": {"fits": True, "note": "", "hoursPerWeek": 20},
        "status": status,
        "postedAt": "",
        "skills": [],
    }


def leads(user) -> list[dict]:
    return [
        {
            "id": str(lead.uuid),
            "name": lead.name,
            "company": lead.company,
            "source": lead.source,
            "stage": lead.stage,
            "value": float(lead.value),
            "nextStep": lead.next_step,
            "nextStepAt": (lead.next_step_at.isoformat() if lead.next_step_at else ""),
            "notes": lead.notes or [],
        }
        for lead in Lead.objects.filter(owner_user=user)
    ]


def clients(user) -> list[dict]:
    return [
        {
            "id": str(c.uuid),
            "name": c.name,
            "company": c.company,
            "since": (c.since.isoformat() if c.since else ""),
            "projects": c.projects,
            "lifetimeValue": float(c.lifetime_value),
            "lastEngagement": c.last_engagement,
            "satisfaction": c.satisfaction,
            "risk": c.risk,
            "paymentStatus": c.payment_status,
            "notes": c.notes or [],
        }
        for c in ClientRecord.objects.filter(owner_user=user)
    ]


def _pct(part: int, whole: int):
    return round(100 * part / whole) if whole else None


def analytics(user) -> dict:
    """Real numbers from the freelancer's own proposals and projects.

    A value is None when there is nothing to measure (no proposals, no projects). The page shows
    "No data yet" for None. A zero is only returned when zero is the real count.
    """
    from datetime import date

    from django.db.models import Count, Q

    from apps.engagement.models import Proposal, ProposalStatus

    provider = _provider_for(user)

    counts = Proposal.objects.filter(freelancer=user, sent_at__isnull=False).aggregate(
        sent=Count("id"),
        accepted=Count("id", filter=Q(status=ProposalStatus.ACCEPTED)),
        rejected=Count("id", filter=Q(status=ProposalStatus.REJECTED)),
    )
    sent, accepted, rejected = counts["sent"], counts["accepted"], counts["rejected"]

    projects = list(_provider_projects(user)) if provider else []
    currency = provider.currency if provider else ""
    same_currency = [p for p in projects if p.currency == currency]

    average = None
    if same_currency:
        average = round(sum(float(p.budget_amount) for p in same_currency) / len(same_currency), 2)

    # Paid amount per month, last 6 months, in the provider's own currency only.
    today = date.today()
    months = []
    y, m = today.year, today.month
    for _ in range(6):
        months.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    months.reverse()
    totals = {key: 0.0 for key in months}
    for p in same_currency:
        if p.started_at and (p.started_at.year, p.started_at.month) in totals:
            totals[(p.started_at.year, p.started_at.month)] += float(p.paid_amount or 0)
    revenue = (
        [{"month": f"{y}-{m:02d}", "value": round(v, 2)} for (y, m), v in totals.items()]
        if any(v > 0 for v in totals.values())
        else []
    )

    funnel = (
        [
            {"stage": "Proposals sent", "count": sent},
            {"stage": "Accepted", "count": accepted},
            {"stage": "Projects started", "count": len(projects)},
        ]
        if sent or projects
        else []
    )

    return {
        "revenue": revenue,
        "currency": currency or None,
        "winRatePct": _pct(accepted, accepted + rejected),
        "conversionPct": _pct(accepted, sent),
        "averageProject": average,
        "retentionPct": (
            provider.repeat_hire_rate if provider and provider.repeat_hire_rate else None
        ),
        "utilisationPct": None,
        "responseTimeHours": None,
        "rating": (provider.rating if provider and provider.rating else None),
        "outcomePerformance": [],
        "funnel": funnel,
    }


def growth(user) -> dict:
    provider = _provider_for(user)
    return {
        "position": {
            "rank": "Emerging",
            "percentile": 0,
            "category": (provider.title if provider else "Freelancer"),
        },
        "skillGaps": [],
        "marketDemand": [],
        "recommendedSkills": [],
        "recommendedServices": [],
        "recommendedIndustries": [],
        "incomeOpportunities": [],
    }


def learning(user) -> dict:
    return {"roadmap": [], "assessments": [], "resources": [], "progressPct": 0}


def launchpad(user) -> dict:
    return {
        "applicationStatus": "not_started",
        "stage": "",
        "mentor": None,
        "learningModules": [],
        "supervisedWork": [],
        "progression": [],
        "portfolioEvidence": [],
    }


def settings(user) -> dict:
    provider = _provider_for(user)
    return {
        "profile": {
            "displayName": (provider.name if provider else user.get_full_name()),
            "headline": (provider.headline if provider else ""),
            "timezone": "UTC",
            "languages": [],
        },
        "rates": {
            "hourly": float(provider.hourly_rate_amount or 0) if provider else 0,
            "minimumProject": 0,
            "currency": (provider.currency if provider else "USD"),
        },
        "notifications": {
            "newMatches": True,
            "proposalUpdates": True,
            "payments": True,
            "weeklyDigest": True,
        },
        "privacy": {"publicProfile": True, "showEarnings": False, "searchable": True},
        "payouts": {"method": "bank", "schedule": "weekly", "account": ""},
    }


def agent_reply(user, prompt) -> dict:
    """Delegate to the AI layer (deterministic by default), returning the AgentMessage shape."""
    from apps.ai import engines as ai_engines

    msg = ai_engines.reply(user, prompt, surface="freelancer_agent")
    return {
        "id": msg["id"],
        "role": msg["role"],
        "content": msg["content"],
        "at": msg["at"],
        "actions": [],
    }
