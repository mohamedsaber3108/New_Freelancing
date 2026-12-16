"""Seed the notification digests into django-celery-beat (Spec 07).

Daily at 08:00 Africa/Cairo for users on "daily" (and anyone flushed from "off"); Sundays at
08:00 for users on "weekly". Created once by name; staff own the rows after that.
"""

import json

from django.db import migrations

ROWS = [
    ("usam-digest-daily", {"frequency": "daily"}, "*"),
    ("usam-digest-weekly", {"frequency": "weekly"}, "0"),  # 0 = Sunday in celery crontab
]


def seed(apps, schema_editor):
    Crontab = apps.get_model("django_celery_beat", "CrontabSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    for name, kwargs, dow in ROWS:
        cron, _ = Crontab.objects.get_or_create(
            minute="0",
            hour="8",
            day_of_week=dow,
            day_of_month="*",
            month_of_year="*",
            timezone="Africa/Cairo",
        )
        Task.objects.get_or_create(
            name=name,
            defaults={
                "task": "usam.notify.send_digests",
                "kwargs": json.dumps(kwargs),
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
        ("platform_shared", "0006_realtime_messaging_notifications"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]

    operations = [migrations.RunPython(seed, unseed)]
