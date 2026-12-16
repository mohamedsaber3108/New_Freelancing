"""Seed a disabled, deterministic AIEngineConfig for vetting.score (Spec 09). Nothing calls a
model until staff switch it on in Django admin. Created once; staff edits survive."""

from django.db import migrations


def seed(apps, schema_editor):
    apps.get_model("ai", "AIEngineConfig").objects.get_or_create(
        engine="vetting.score",
        defaults={"adapter": "deterministic", "enabled": False, "max_output_tokens": 900},
    )


def unseed(apps, schema_editor):
    apps.get_model("ai", "AIEngineConfig").objects.filter(engine="vetting.score").delete()


class Migration(migrations.Migration):
    dependencies = [("ai", "0003_seed_engines")]
    operations = [migrations.RunPython(seed, unseed)]
