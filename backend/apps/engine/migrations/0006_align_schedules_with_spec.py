"""Align two seeded schedules with Spec 03 Req 5.2.

* progress monitor (`usam-engagement-risk-scan`): hourly, was every 3 hours.
* reconciliation (`usam-finance-reconcile-daily`): 04:00 Africa/Cairo, was 02:30.

A row is moved only while it still has the value 0004/0005 seeded, so a change made by staff in
Django admin is never overwritten. Retention stays seeded DISABLED on purpose (it deletes data);
the owner switches it on in admin.
"""

from django.db import migrations

CRON = "Africa/Cairo"

# name, old (minute, hour), new (minute, hour)
MOVES = [
    ("usam-engagement-risk-scan", ("15", "*/3"), ("15", "*")),
    ("usam-finance-reconcile-daily", ("30", "2"), ("0", "4")),
]


def _move(apps, old_idx, new_idx):
    Crontab = apps.get_model("django_celery_beat", "CrontabSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    for name, old, new in MOVES:
        src, dst = (old, new) if old_idx == 0 else (new, old)
        row = Task.objects.filter(name=name, crontab__isnull=False).first()
        if row is None:
            continue
        c = row.crontab
        if (c.minute, c.hour) != src:
            continue
        cron, _ = Crontab.objects.get_or_create(
            minute=dst[0],
            hour=dst[1],
            day_of_week="*",
            day_of_month="*",
            month_of_year="*",
            timezone=c.timezone,
        )
        row.crontab = cron
        row.save(update_fields=["crontab"])


def forwards(apps, schema_editor):
    _move(apps, 0, 1)


def backwards(apps, schema_editor):
    _move(apps, 1, 0)


class Migration(migrations.Migration):
    dependencies = [("engine", "0005_seed_engagement_schedules")]
    operations = [migrations.RunPython(forwards, backwards)]
