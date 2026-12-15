"""Seed two periodic jobs for the freelancer growth OS (Spec 10), Africa/Cairo.

- usam-pricing-stats: 03:00 daily, price quartiles per skill cluster.
- usam-alerts-digest: 08:30 daily, saved-search digest (sends nothing unless alerts are on).
Rows are created once; staff own them afterwards.
"""

import json

from django.db import migrations

ROWS = [
    ("usam-pricing-stats", "usam.freelancer.pricing_stats", "3", "0"),
    ("usam-alerts-digest", "usam.freelancer.alerts_digest", "8", "30"),
]


def seed(apps, schema_editor):
    Crontab = apps.get_model("django_celery_beat", "CrontabSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    for name, task, hour, minute in ROWS:
        cron, _ = Crontab.objects.get_or_create(
            minute=minute,
            hour=hour,
            day_of_week="*",
            day_of_month="*",
            month_of_year="*",
            timezone="Africa/Cairo",
        )
        Task.objects.get_or_create(
            name=name,
            defaults={
                "task": task,
                "kwargs": json.dumps({}),
                "enabled": True,
                "crontab": cron,
            },
        )


def unseed(apps, schema_editor):
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(
        name__in=[r[0] for r in ROWS]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("platform_shared", "0008_freelancer_growth"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]

    operations = [migrations.RunPython(seed, unseed)]
