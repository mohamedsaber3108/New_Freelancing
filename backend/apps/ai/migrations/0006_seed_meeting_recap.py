"""Seed a disabled, deterministic AIEngineConfig for meeting.recap (Spec 05 task 6.8). Nothing
calls a model until staff switch it on in Django admin. Created once; staff edits survive."""

from django.db import migrations


def seed(apps, schema_editor):
    apps.get_model("ai", "AIEngineConfig").objects.get_or_create(
        engine="meeting.recap",
        defaults={"adapter": "deterministic", "enabled": False, "max_output_tokens": 900},
    )


def unseed(apps, schema_editor):
    apps.get_model("ai", "AIEngineConfig").objects.filter(engine="meeting.recap").delete()


class Migration(migrations.Migration):
    dependencies = [("ai", "0005_aijob_batch_id")]
    operations = [migrations.RunPython(seed, unseed)]
