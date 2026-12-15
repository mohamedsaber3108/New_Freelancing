"""Seed three lifecycle rules (all OFF) and the hourly scan schedule.

Rules start disabled: nothing is produced until staff enable a rule. The beat row is a no-op while
every rule is off. Created once by key or name; staff own them after that.
"""

import json
import uuid

from django.db import migrations

TASK_NAME = "usam-growth-lifecycle-scan"

RULES = [
    {
        "key": "finish-profile",
        "trigger": "profile_incomplete",
        "delay_hours": 48,
        "subject_en": "Your account setup is not finished",
        "subject_ar": "لم يكتمل إعداد حسابك",
        "body_en": "You can pick up your setup where you left off.",
        "body_ar": "يمكنك متابعة الإعداد من حيث توقفت.",
    },
    {
        "key": "continue-request",
        "trigger": "intake_abandoned",
        "delay_hours": 24,
        "subject_en": "Your request is saved as a draft",
        "subject_ar": "طلبك محفوظ كمسودة",
        "body_en": "You started a request and did not send it. You can continue it any time.",
        "body_ar": "بدأت طلباً ولم ترسله. يمكنك متابعته في أي وقت.",
    },
    {
        "key": "fund-contract",
        "trigger": "contract_unfunded",
        "delay_hours": 48,
        "subject_en": "Your contract is signed and not funded yet",
        "subject_ar": "عقدك موقّع ولم يُموَّل بعد",
        "body_en": "No milestone on this contract is funded. Funding a milestone is the next step.",
        "body_ar": "لم يتم تمويل أي مرحلة في هذا العقد. الخطوة التالية هي تمويل مرحلة.",
    },
]


def seed(apps, schema_editor):
    Rule = apps.get_model("growth", "LifecycleRule")
    for row in RULES:
        Rule.objects.get_or_create(
            key=row["key"],
            defaults={
                **row,
                "uuid": uuid.uuid4(),
                "channel": "in_app",
                "content_source": "template",
                "enabled": False,
            },
        )
    Interval = apps.get_model("django_celery_beat", "IntervalSchedule")
    Task = apps.get_model("django_celery_beat", "PeriodicTask")
    interval, _ = Interval.objects.get_or_create(every=1, period="hours")
    Task.objects.get_or_create(
        name=TASK_NAME,
        defaults={
            "task": "usam.growth.lifecycle_scan",
            "kwargs": json.dumps({}),
            "enabled": True,
            "interval": interval,
        },
    )


def unseed(apps, schema_editor):
    apps.get_model("growth", "LifecycleRule").objects.filter(
        key__in=[r["key"] for r in RULES], messages__isnull=True
    ).delete()
    apps.get_model("django_celery_beat", "PeriodicTask").objects.filter(name=TASK_NAME).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("growth", "0001_initial"),
        ("django_celery_beat", "0019_alter_periodictasks_options"),
    ]
    operations = [migrations.RunPython(seed, unseed)]
