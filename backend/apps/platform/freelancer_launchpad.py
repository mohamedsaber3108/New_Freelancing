"""
Junior Launchpad (Spec 10 task 11): the guided first steps for a provider with no history.

Everything is read from the provider's own data. `mentor` is the optional peer review of the
first proposal (freelancer_mentor.py). The platform has no mentor roster, no supervised-work
records and no application step yet, so those parts are empty and the page shows an honest empty
state; nothing is invented to fill them.

`stage` says where the provider is: profile (profile strength under 60), first_proposal (no
proposal sent yet), first_project (nothing delivered yet) or established (delivered at least
one). `isNew` is true until the first delivered project.
"""

from __future__ import annotations

from . import freelancer_mentor, freelancer_profile

# Starter Quick Services. Ids only: the page owns the English and Arabic text. No prices.
QUICK_SERVICE_TEMPLATES = (
    "landing_page",
    "logo_basic",
    "translation_ar_en",
    "social_posts",
    "data_entry",
)


def state(user) -> dict:
    from apps.engagement.models import Proposal
    from apps.talent.models import Provider

    strength = freelancer_profile.strength(user)
    provider = Provider.objects.filter(owner_user=user).order_by("created_at").first()
    sent = Proposal.objects.filter(freelancer=user, sent_at__isnull=False).count()
    accepted = Proposal.objects.filter(freelancer=user, status="accepted").count()
    delivered = provider.completed_projects if provider else 0
    reviews = provider.review_count if provider else 0
    portfolio = list(provider.portfolio.values_list("title", flat=True)[:12]) if provider else []

    if delivered:
        stage = "established"
    elif strength["score"] < 60:
        stage = "profile"
    elif not sent:
        stage = "first_proposal"
    else:
        stage = "first_project"

    return {
        "applicationStatus": "not_started",
        "stage": stage,
        "isNew": delivered == 0,
        "mentor": freelancer_mentor.state(user),
        "learningModules": [],
        "supervisedWork": [],
        "steps": [
            {"id": i["id"], "done": i["done"], "href": i["href"]}
            for i in strength["items"]
            if not i["done"] or delivered == 0
        ],
        "profileScore": strength["score"],
        "progression": [
            {"level": "first_proposal", "requirement": "Send your first proposal", "met": sent > 0},
            {"level": "first_win", "requirement": "Have a proposal accepted", "met": accepted > 0},
            {"level": "first_delivery", "requirement": "Deliver a project", "met": delivered > 0},
            {"level": "first_review", "requirement": "Receive a client review", "met": reviews > 0},
        ],
        "portfolioEvidence": portfolio,
        "quickServiceTemplates": list(QUICK_SERVICE_TEMPLATES),
    }
