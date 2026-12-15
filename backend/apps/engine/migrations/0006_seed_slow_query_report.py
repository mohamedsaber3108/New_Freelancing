"""Seed the weekly slow-query report (spec 13 task 7). A no-op task without pg_stat_statements."""

import json

from django.db import migrations

NAME = "usam-weekly-slow-query-report"


def seed(apps, schema_editor):
    Interval = apps.get_model("django_celery_beat", "IntervalSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    interval, _ = Interval.objects.get_or_create(every=7, period="days")
    Task.objects.get_or_create(
        name=NAME,
        defaults={
            "task": "usam.core.weekly_slow_query_report",
            "kwargs": json.dumps({}),
            "enabled": True,
            "interval": interval,
        },
    )


def unseed(apps, schema_editor):
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(name=NAME).delete()


class Migration(migrations.Migration):
    dependencies = [("engine", "0005_seed_engagement_schedules")]

    operations = [migrations.RunPython(seed, unseed)]
