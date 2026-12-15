"""Seed one deterministic, disabled AIEngineConfig per Dalel engine and the daily digest schedule.

Nothing calls a model until staff switch an engine on in Django admin (adapter, model, enabled)
and add an AIPricing row for that model. Rows are created once (get_or_create) and never
overwritten, so staff edits survive. Prices are NOT seeded: they change, staff enter them.
The schedule runs the digest batch at 07:00 Africa/Cairo; the batch does nothing while
`progress.digest` is off.
"""

import json

from django.db import migrations

ENGINES = (
    "brief.extract", "brief.clarify", "route.explain", "scope.blueprint", "match.explain",
    "proposal.draft", "contract.draft", "progress.digest", "dispute.summarise", "moderation.screen",
)
BATCH = {"match.explain", "progress.digest"}
SCHEDULE = "usam-ai-progress-digest"


def seed(apps, schema_editor):
    Config = apps.get_model("ai", "AIEngineConfig")
    for name in ENGINES:
        Config.objects.get_or_create(
            engine=name,
            defaults={"adapter": "deterministic", "enabled": False,
                      "max_output_tokens": 1500 if name in BATCH | {"proposal.draft"} else 900},
        )
    Crontab = apps.get_model("django_celery_beat", "CrontabSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    cron, _ = Crontab.objects.get_or_create(
        minute="0", hour="7", day_of_week="*", day_of_month="*", month_of_year="*",
        timezone="Africa/Cairo",
    )
    Task.objects.get_or_create(
        name=SCHEDULE,
        defaults={"task": "usam.ai.progress_digest_daily", "kwargs": json.dumps({}),
                  "enabled": True, "crontab": cron},
    )


def unseed(apps, schema_editor):
    apps.get_model("ai", "AIEngineConfig").objects.filter(engine__in=ENGINES).delete()
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(name=SCHEDULE).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("ai", "0002_gateway"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]
    operations = [migrations.RunPython(seed, unseed)]
