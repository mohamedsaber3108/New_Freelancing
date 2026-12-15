"""Seed the periodic jobs of the contracts and workspace spec (Spec 08). Created once by name;
staff own them afterwards. Times are Africa/Cairo."""

import json

from django.db import migrations

CRON = "Africa/Cairo"

# name, task, schedule. schedule = ("every", seconds) or a crontab dict.
SCHEDULES = [
    (
        "usam-engagement-expire-proposals",
        "usam.core.expire_proposals",
        {"minute": "10", "hour": "*/6", "day_of_week": "*"},
    ),
    (
        "usam-engagement-auto-approve-timesheets",
        "usam.core.auto_approve_timesheets",
        {"minute": "40", "hour": "*/6", "day_of_week": "*"},
    ),
    (
        "usam-engagement-risk-scan",
        "usam.core.risk_scan",
        {"minute": "15", "hour": "*/3", "day_of_week": "*"},
    ),
    (
        "usam-engagement-progress-digest",
        "usam.core.progress_digest",
        {"minute": "0", "hour": "8", "day_of_week": "*"},
    ),
]


def seed(apps, schema_editor):
    Crontab = apps.get_model("django_celery_beat", "CrontabSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    for name, task, schedule in SCHEDULES:
        cron, _ = Crontab.objects.get_or_create(
            day_of_month="*", month_of_year="*", timezone=CRON, **schedule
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
        name__in=[s[0] for s in SCHEDULES]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("engine", "0004_seed_payment_schedules"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]
    operations = [migrations.RunPython(seed, unseed)]
