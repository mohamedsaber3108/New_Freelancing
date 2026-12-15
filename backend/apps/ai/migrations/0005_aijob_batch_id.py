"""AIJob.batch_id (digest through the provider batch API) and the poller schedule."""

from django.db import migrations, models

SCHEDULE = "usam-ai-progress-digest-poll"


def seed(apps, schema_editor):
    Crontab = apps.get_model("django_celery_beat", "CrontabSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    cron, _ = Crontab.objects.get_or_create(
        minute="*/10", hour="*", day_of_week="*", day_of_month="*", month_of_year="*",
        timezone="Africa/Cairo",
    )
    Task.objects.get_or_create(
        name=SCHEDULE,
        defaults={"task": "usam.ai.progress_digest_poll", "kwargs": "{}",
                  "enabled": True, "crontab": cron},
    )


def unseed(apps, schema_editor):
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(name=SCHEDULE).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("ai", "0004_seed_vetting_engine"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]
    operations = [
        migrations.AddField(
            model_name="aijob",
            name="batch_id",
            field=models.CharField(blank=True, db_index=True, default="", max_length=120),
        ),
        migrations.RunPython(seed, unseed),
    ]
