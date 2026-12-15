"""Milestones of an already funded order were created 'unfunded' after the first one.

The whole order amount is held in escrow at funding, so every milestone of a funded order is
funded. Acceptance now requires `payment == funded`, so old rows must be corrected.
Reverse is a no-op (the old state was wrong, not something to restore).
"""

from django.db import migrations


def fix(apps, schema_editor):
    Milestone = apps.get_model("engagement", "Milestone")
    Milestone.objects.filter(
        payment="unfunded", acceptance__in=["pending", "in_review"], project__order__status="funded"
    ).update(payment="funded")


class Migration(migrations.Migration):
    dependencies = [("engagement", "0002_proposal")]

    operations = [migrations.RunPython(fix, migrations.RunPython.noop)]
