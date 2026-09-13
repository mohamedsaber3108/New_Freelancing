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


def analytics(user) -> dict:
    provider = _provider_for(user)
    return {
        "revenue": [],
        "winRatePct": 0,
        "conversionPct": 0,
        "averageProject": 0,
        "retentionPct": provider.repeat_hire_rate if provider else 0,
        "utilisationPct": 0,
        "responseTimeHours": 0,
        "rating": provider.rating if provider else 0,
        "outcomePerformance": [],
        "funnel": [],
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
