"""Seed the default periodic jobs into django-celery-beat (replaces CELERY_BEAT_SCHEDULE).

All cron times are Africa/Cairo. Rows are created once (get_or_create by name); after that staff
own them in Django admin and this migration never overwrites their edits.

Not seeded because the engine does not exist yet: auto-release check, progress monitor,
digests, reconciliation (see the PR body).

`usam-privacy-retention` is seeded DISABLED. It was never scheduled before and it deletes data,
so the owner switches it on in admin when ready.
"""

import json

from django.db import migrations

CRON = "Africa/Cairo"

# name, task, kwargs, schedule, enabled. schedule = ("every", seconds) or a crontab dict.
SCHEDULES = [
    ("usam-outbox-sweeper", "usam.core.publish_outbox", {"min_age_s": 30}, ("every", 10), True),
    (
        "usam-billing-cycle",
        "usam.billing.run_billing_cycle",
        {},
        {"minute": "0", "hour": "2", "day_of_week": "*"},
        True,
    ),
    (
        "usam-process-payouts",
        "usam.billing.process_payouts",
        {},
        {"minute": "0", "hour": "4", "day_of_week": "1"},
        True,
    ),
    (
        "usam-reputation-recompute",
        "usam.engine.recompute_reputation",
        {},
        {"minute": "0", "hour": "3", "day_of_week": "*"},
        True,
    ),
    (
        "usam-privacy-retention",
        "usam.privacy.run_retention",
        {},
        {"minute": "30", "hour": "4", "day_of_week": "*"},
        False,
    ),
]


def seed(apps, schema_editor):
    Interval = apps.get_model("django_celery_beat", "IntervalSchedule")
    Crontab = apps.get_model("django_celery_beat", "CrontabSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    for name, task, kwargs, schedule, enabled in SCHEDULES:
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
            defaults={"task": task, "kwargs": json.dumps(kwargs), "enabled": enabled, **link},
        )


def unseed(apps, schema_editor):
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(
        name__in=[s[0] for s in SCHEDULES]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("engine", "0001_engine_runtime"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]
    operations = [migrations.RunPython(seed, unseed)]
