"""Seed ranking version v1 (the weights that were hard-coded in discovery/matching.py) as the
active RankingConfig, and two periodic jobs (all times Africa/Cairo):
- usam-match-requests: every 10 minutes, publish shortlists at their deadline.
- usam-search-metrics: 03:30 daily, CTR / shortlist / hire rates per ranking version.
Rows are created once; afterwards staff own them in admin."""

import json

from django.db import migrations

V1 = {
    "skill": 0.30,
    "industry": 0.10,
    "evidence": 0.15,
    "availability": 0.12,
    "budget": 0.13,
    "reliability": 0.12,
    "recency": 0.08,
}


def seed(apps, schema_editor):
    Config = apps.get_model("search", "RankingConfig")
    Config.objects.get_or_create(
        version="v1",
        defaults={"weights": V1, "status": "active", "notes": "Original hard-coded weights."},
    )
    Interval = apps.get_model("django_celery_beat", "IntervalSchedule")
    Crontab = apps.get_model("django_celery_beat", "CrontabSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    every, _ = Interval.objects.get_or_create(every=600, period="seconds")
    Task.objects.get_or_create(
        name="usam-match-requests",
        defaults={
            "task": "usam.search.check_match_requests",
            "kwargs": json.dumps({}),
            "enabled": True,
            "interval": every,
        },
    )
    cron, _ = Crontab.objects.get_or_create(
        minute="30",
        hour="3",
        day_of_week="*",
        day_of_month="*",
        month_of_year="*",
        timezone="Africa/Cairo",
    )
    Task.objects.get_or_create(
        name="usam-search-metrics",
        defaults={
            "task": "usam.search.nightly_metrics",
            "kwargs": json.dumps({}),
            "enabled": True,
            "crontab": cron,
        },
    )


def unseed(apps, schema_editor):
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(
        name__in=["usam-match-requests", "usam-search-metrics"]
    ).delete()
    apps.get_model("search", "RankingConfig").objects.filter(version="v1").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("search", "0003_postgres_indexes"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]
    operations = [migrations.RunPython(seed, unseed)]
