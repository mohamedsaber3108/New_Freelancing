"""Fill the search index with fake documents for load tests (Spec 04 task 12).

    manage.py seed_search_load --providers 10000 --services 30000 [--measure 200]
    manage.py seed_search_load --wipe

Rows are SearchDocuments flagged `is_seed=True` with no source entity, so the real catalogue is
never touched. Refused under production settings. `--measure N` then runs N timed first-page
searches (talent and services) and prints p50 / p95 in ms. The 600 ms target is for PostgreSQL on
the production host size; SQLite numbers only show the code path runs.
"""

import random
import statistics
import time
import uuid

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from apps.search.models import SearchDocument
from apps.search.text import normalize_text

SKILLS = [
    "WordPress",
    "React",
    "Django",
    "Python",
    "SEO",
    "Figma",
    "Logo design",
    "Copywriting",
    "Flutter",
    "Node.js",
    "Data analysis",
    "Video editing",
    "Translation",
    "Accounting",
    "Arabic content",
    "Shopify",
    "Photoshop",
    "Excel",
    "Marketing",
    "DevOps",
]
FIRST = ["Ali", "Sara", "Omar", "Nour", "Hana", "Youssef", "Mona", "Karim", "Laila", "Tarek"]
LAST = ["Hassan", "Mahmoud", "Ibrahim", "Saleh", "Farouk", "Nasser", "Adel", "Zaki", "Fahmy"]
AVAILABILITY = ["available", "limited", "booked", "unavailable"]
BATCH = 1000


def _doc(rng, kind, i):
    skills = rng.sample(SKILLS, rng.randint(2, 5))
    name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
    title = name if kind == "provider" else f"{rng.choice(skills)} service {i}"
    rating = round(rng.uniform(3.0, 5.0), 1)
    price = rng.randint(10, 200)
    availability = rng.choice(AVAILABILITY)
    features = {
        "skills": skills,
        "industries": [],
        "verified": rng.randint(0, 4),
        "completed_projects": rng.randint(0, 80),
        "availability": availability,
        "price": float(price),
        "success_rate": rng.randint(60, 100),
        "rating": rating,
        "review_count": rng.randint(0, 60),
        "response_time": "",
    }
    uid = uuid.uuid4()
    card = {
        "id": str(uid),
        "kind": "talent" if kind == "provider" else "service",
        "title": title,
        "subtitle": f"{skills[0]} specialist",
        "providerName": name,
        "initials": "".join(p[0] for p in name.split()),
        "rating": rating,
        "reviewCount": features["review_count"],
        "price": {"amount": float(price), "currency": "USD"},
        "priceSuffix": "/hr" if kind == "provider" else "",
        "matchScore": 0.0,
        "matchReasons": [],
        "facets": {
            "skills": skills,
            "industries": [],
            "languages": ["Arabic", "English"],
            "country": "Egypt",
        },
        "compare": {"risk": ""},
    }
    return SearchDocument(
        kind=kind,
        entity_uuid=uid,
        is_visible=True,
        is_seed=True,
        title=title,
        body=f"{skills[0]} specialist",
        norm_text=normalize_text(title, *skills),
        skills=[s.lower() for s in skills],
        price_min=price,
        price_max=price,
        currency="USD",
        rating=rating,
        reviews_count=features["review_count"],
        availability=availability,
        languages=["arabic", "english"],
        location="Cairo, Egypt",
        features=features,
        card=card,
        content_hash="seed",
    )


class Command(BaseCommand):
    help = "Create fake search documents (is_seed=True) for load tests. Not for production."

    def add_arguments(self, parser):
        parser.add_argument("--providers", type=int, default=0)
        parser.add_argument("--services", type=int, default=0)
        parser.add_argument("--seed", type=int, default=7)
        parser.add_argument("--wipe", action="store_true", help="delete all is_seed documents")
        parser.add_argument("--measure", type=int, default=0, help="run N timed searches")

    def handle(self, *args, **o):
        if str(settings.SETTINGS_MODULE).endswith("production"):
            raise CommandError("seed_search_load must not run with production settings")
        if o["wipe"]:
            n = SearchDocument.objects.filter(is_seed=True).delete()[0]
            self.stdout.write(f"deleted {n} seed documents")
        rng = random.Random(o["seed"])
        for kind, count in (("provider", o["providers"]), ("service", o["services"])):
            made = 0
            while made < count:
                chunk = [_doc(rng, kind, made + j) for j in range(min(BATCH, count - made))]
                SearchDocument.objects.bulk_create(chunk, batch_size=BATCH)
                made += len(chunk)
            if count:
                self.stdout.write(f"created {made} {kind} documents")
        if connection.vendor == "postgresql" and (o["providers"] or o["services"]):
            with connection.cursor() as cur:
                cur.execute(
                    "UPDATE search_document SET tsv = to_tsvector('simple', norm_text) "
                    "WHERE is_seed AND tsv IS NULL"
                )
                cur.execute("ANALYZE search_document")
        if o["measure"]:
            self._measure(o["measure"], rng)

    def _measure(self, n, rng):
        from apps.discovery import search as engine

        for mode in ("talent", "services"):
            times = []
            for _ in range(n):
                q = rng.choice(SKILLS).lower()
                raw = engine.parse_filters({"mode": mode, "query": q, "pageSize": 20})
                t0 = time.perf_counter()
                engine.search(raw)
                times.append((time.perf_counter() - t0) * 1000)
            times.sort()
            p95 = times[min(len(times) - 1, int(len(times) * 0.95))]
            self.stdout.write(
                f"{mode}: n={n} p50={statistics.median(times):.0f}ms p95={p95:.0f}ms "
                f"(target < 600ms on PostgreSQL, production host size)"
            )
