"""Seed the Spec 09 periodic jobs (django-celery-beat). Rows are created once; staff own them
after that. All cron times are Africa/Cairo.

`usam-fraud-scan` is seeded DISABLED: its thresholds are starting values that have not been
checked against real traffic, and a score at the hold level stops a user's payouts. The owner
switches it on in Django admin after reading the first signals.
"""

import json

from django.db import migrations

CRON = "Africa/Cairo"

# name, task, schedule (crontab dict), enabled
SCHEDULES = [
    ("usam-reviews-reveal", "usam.engine.reviews_reveal", {"minute": "15", "hour": "*", "day_of_week": "*", "day_of_month": "*"}, True),
    ("usam-dispute-deadlines", "usam.engine.dispute_deadlines", {"minute": "5", "hour": "*", "day_of_week": "*", "day_of_month": "*"}, True),
    ("usam-evaluate-levels", "usam.engine.evaluate_levels", {"minute": "30", "hour": "3", "day_of_week": "*", "day_of_month": "1"}, True),
    ("usam-fraud-scan", "usam.engine.fraud_scan", {"minute": "30", "hour": "2", "day_of_week": "*", "day_of_month": "*"}, False),
]  # fmt: skip


def seed(apps, schema_editor):
    Crontab = apps.get_model("django_celery_beat", "CrontabSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    for name, task, schedule, enabled in SCHEDULES:
        cron, _ = Crontab.objects.get_or_create(month_of_year="*", timezone=CRON, **schedule)
        Task.objects.get_or_create(
            name=name,
            defaults={"task": task, "kwargs": json.dumps({}), "enabled": enabled, "crontab": cron},
        )


def unseed(apps, schema_editor):
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(
        name__in=[s[0] for s in SCHEDULES]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("trust", "0003_spec09_trust_disputes"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]
    operations = [migrations.RunPython(seed, unseed)]
