"""Seed the TLS expiry check (spec 13) into django-celery-beat, twice a day.

The task is a no-op until PUBLIC_DOMAIN is set. Created once by name; staff own it after that.
"""

import json

from django.db import migrations

NAME = "usam-check-tls-expiry"


def seed(apps, schema_editor):
    Interval = apps.get_model("django_celery_beat", "IntervalSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    interval, _ = Interval.objects.get_or_create(every=12, period="hours")
    Task.objects.get_or_create(
        name=NAME,
        defaults={
            "task": "usam.core.check_tls_expiry",
            "kwargs": json.dumps({}),
            "enabled": True,
            "interval": interval,
        },
    )


def unseed(apps, schema_editor):
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(name=NAME).delete()


class Migration(migrations.Migration):
    dependencies = [("engine", "0002_seed_schedules")]

    operations = [migrations.RunPython(seed, unseed)]
