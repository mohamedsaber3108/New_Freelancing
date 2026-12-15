"""Hourly beat rows for buying.close_estimates and discovery.purge_anonymous."""

import json

from django.db import migrations

TASKS = {
    "usam-buying-close-estimates": "usam.buying.close_estimates",
    "usam-discovery-purge-anonymous": "usam.discovery.purge_anonymous",
}


def seed(apps, schema_editor):
    Interval = apps.get_model("django_celery_beat", "IntervalSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    interval, _ = Interval.objects.get_or_create(every=1, period="hours")
    for name, task in TASKS.items():
        Task.objects.get_or_create(
            name=name,
            defaults={"task": task, "kwargs": json.dumps({}), "enabled": True, "interval": interval},
        )


def unseed(apps, schema_editor):
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(name__in=TASKS).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("buying", "0001_initial"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]
    operations = [migrations.RunPython(seed, unseed)]
