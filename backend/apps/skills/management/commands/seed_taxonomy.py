"""
Idempotent starter taxonomy: canonical skills (+ aliases), industries, technologies.
This is real reference data (not fake users/transactions) — the ontology the matching
engine and skill-confidence scoring build on. Extend via admin/import over time.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

# (canonical name, category, [aliases])
SKILLS = [
    ("React", "frontend", ["React.js", "ReactJS", "Frontend React"]),
    ("Next.js", "frontend", ["NextJS", "Next"]),
    ("TypeScript", "language", ["TS"]),
    ("JavaScript", "language", ["JS", "ECMAScript"]),
    ("Node.js", "backend", ["Node", "NodeJS"]),
    ("Python", "language", ["Py"]),
    ("Django", "backend", ["Django REST", "DRF"]),
    ("PostgreSQL", "database", ["Postgres", "psql"]),
    ("Machine Learning", "ai", ["ML"]),
    ("Data Engineering", "data", []),
    ("dbt", "data", []),
    ("BigQuery", "data", []),
    ("Airflow", "data", []),
    ("UX Research", "design", ["User research"]),
    ("Design Systems", "design", []),
    ("Prototyping", "design", []),
    ("Growth Marketing", "marketing", ["Growth"]),
    ("Lifecycle Marketing", "marketing", ["Lifecycle"]),
    ("DevOps", "infra", []),
    ("AWS", "cloud", ["Amazon Web Services"]),
]

INDUSTRIES = [
    ("FinTech", False),
    ("Healthcare", True),
    ("E-commerce", False),
    ("SaaS", False),
    ("Education", False),
    ("Logistics", False),
    ("Real Estate", False),
    ("Gaming", False),
]

TECHNOLOGIES = [
    ("AWS", "cloud", ["DevOps", "Node.js"]),
    ("PostgreSQL", "database", ["Python", "Django"]),
    ("React", "framework", ["React", "TypeScript"]),
    ("Django", "framework", ["Python", "Django"]),
]


class Command(BaseCommand):
    help = "Seed the starter skill / industry / technology taxonomy (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        from apps.skills.models import Industry, Skill, SkillAlias, Technology

        created_skills = 0
        for name, category, aliases in SKILLS:
            skill, made = Skill.objects.update_or_create(
                key=slugify(name), defaults={"name": name, "category": category}
            )
            created_skills += 1 if made else 0
            for alias in aliases:
                SkillAlias.objects.get_or_create(alias=alias, defaults={"skill": skill})

        for name, regulated in INDUSTRIES:
            Industry.objects.update_or_create(
                key=slugify(name), defaults={"name": name, "regulated": regulated}
            )

        for name, category, skill_names in TECHNOLOGIES:
            tech, _ = Technology.objects.update_or_create(
                key=slugify(name), defaults={"name": name, "category": category}
            )
            for sn in skill_names:
                s = Skill.objects.filter(name=sn).first()
                if s:
                    tech.skills.add(s)

        self.stdout.write(
            self.style.SUCCESS(
                f"Taxonomy seeded: {Skill.objects.count()} skills, "
                f"{Industry.objects.count()} industries, {Technology.objects.count()} technologies."
            )
        )
