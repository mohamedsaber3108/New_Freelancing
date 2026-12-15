"""Seed the payment and escrow periodic jobs (spec 06). Same rules as 0002: created once by name,
staff own them afterwards. Times are Africa/Cairo."""

import json

from django.db import migrations

CRON = "Africa/Cairo"

# name, task, schedule. schedule = ("every", seconds) or a crontab dict.
SCHEDULES = [
    ("usam-finance-poll-stuck-intents", "usam.finance.poll_stuck_intents", ("every", 600)),
    (
        "usam-escrow-auto-release",
        "usam.finance.auto_release_scan",
        {"minute": "5", "hour": "*", "day_of_week": "*"},
    ),
    (
        "usam-escrow-release-warranties",
        "usam.finance.release_warranties",
        {"minute": "20", "hour": "3", "day_of_week": "*"},
    ),
    (
        "usam-finance-reconcile-daily",
        "usam.finance.reconcile_daily",
        {"minute": "30", "hour": "2", "day_of_week": "*"},
    ),
]


def seed(apps, schema_editor):
    Interval = apps.get_model("django_celery_beat", "IntervalSchedule")
    Crontab = apps.get_model("django_celery_beat", "CrontabSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    for name, task, schedule in SCHEDULES:
        if isinstance(schedule, tuple):
            interval, _ = Interval.objects.get_or_create(every=schedule[1], period="seconds")
            link = {"interval": interval}
        else:
            cron, _ = Crontab.objects.get_or_create(
                day_of_month="*", month_of_year="*", timezone=CRON, **schedule
            )
            link = {"crontab": cron}
        Task.objects.get_or_create(
            name=name,
            defaults={"task": task, "kwargs": json.dumps({}), "enabled": True, **link},
        )


def unseed(apps, schema_editor):
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(
        name__in=[s[0] for s in SCHEDULES]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("engine", "0003_seed_tls_check")]
    operations = [migrations.RunPython(seed, unseed)]
