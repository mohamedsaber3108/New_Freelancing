"""Idempotent marketplace catalog seed: service/solution/team categories (real reference data)."""

from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

CATEGORIES = [
    ("Web Development", "service"),
    ("Mobile Development", "service"),
    ("Design & Branding", "service"),
    ("Data & Analytics", "service"),
    ("AI & Machine Learning", "service"),
    ("Marketing & Growth", "service"),
    ("DevOps & Cloud", "service"),
    ("Product & Strategy", "service"),
    ("MVP Launch", "solution"),
    ("E-commerce Launch", "solution"),
    ("AI Support Automation", "solution"),
    ("BI Dashboard", "solution"),
    ("Lead Generation", "solution"),
    ("Legacy Modernization", "solution"),
    ("Product Squad", "team"),
    ("Growth Squad", "team"),
    ("Data Squad", "team"),
]


class Command(BaseCommand):
    help = "Seed marketplace catalog categories (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        from apps.marketplace.models import ServiceCategory

        for name, kind in CATEGORIES:
            ServiceCategory.objects.update_or_create(
                key=slugify(name), defaults={"name": name, "kind": kind}
            )
        self.stdout.write(
            self.style.SUCCESS(f"Catalog seeded: {ServiceCategory.objects.count()} categories.")
        )
