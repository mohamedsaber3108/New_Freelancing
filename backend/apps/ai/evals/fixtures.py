"""A small fixed skill ontology so the brief evals do not depend on what is in the database."""

from __future__ import annotations

SKILLS = (
    "Logo Design",
    "Branding",
    "Graphic Design",
    "Web Development",
    "E-commerce",
    "Digital Marketing",
    "Social Media Marketing",
    "Content Writing",
    "Mobile Development",
    "SEO",
    "Python",
    "React",
    "WordPress",
    "Shopify",
    "Data Analysis",
    "Video Editing",
    "Translation",
    "Django",
    "UI Design",
    "Flutter",
    "Figma",
)
INDUSTRIES = ("Healthcare", "Retail", "Education", "Real Estate", "Fintech", "Restaurants")


def seed_ontology() -> None:
    from django.utils.text import slugify

    from apps.skills.models import Industry, Skill

    for name in SKILLS:
        Skill.objects.get_or_create(key=slugify(name), defaults={"name": name})
    for name in INDUSTRIES:
        Industry.objects.get_or_create(key=slugify(name), defaults={"name": name})


def eval_freelancer():
    """A throw-away freelancer (Python, Django, React; 20 USD/hour) for proposal.draft cases."""
    from django.contrib.auth import get_user_model

    from apps.skills.models import Skill
    from apps.talent.models import Provider, ProviderSkill

    seed_ontology()
    user, _ = get_user_model().objects.get_or_create(
        email="eval-freelancer@eval.invalid",
        defaults={"first_name": "Eval", "last_name": "Freelancer"},
    )
    provider, _ = Provider.objects.get_or_create(
        slug="eval-freelancer",
        defaults={
            "owner_user": user,
            "provider_type": "freelancer",
            "name": "Eval Freelancer",
            "hourly_rate_amount": 20,
            "currency": "USD",
            "completed_projects": 4,
        },
    )
    for name in ("Python", "Django", "React"):
        ProviderSkill.objects.get_or_create(provider=provider, skill=Skill.objects.get(name=name))
    return user
