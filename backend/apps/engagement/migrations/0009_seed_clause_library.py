"""Seed the placeholder clause library (Spec 08). Every clause is LEGAL_REVIEW_REQUIRED."""

from django.db import migrations

from apps.engagement.clause_seed import seed as seed_library


def seed(apps, schema_editor):
    seed_library(apps.get_model("engagement", "ContractTemplate"), apps.get_model("engagement", "Clause"))


def unseed(apps, schema_editor):
    apps.get_model("engagement", "ContractTemplate").objects.filter(code="SERVICES").delete()


class Migration(migrations.Migration):
    dependencies = [("engagement", "0008_spec08_contracts_workspace")]
    operations = [migrations.RunPython(seed, unseed)]
