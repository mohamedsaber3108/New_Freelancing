"""Merge the two 0003 branches (PR 33 funded-milestone fix, spec 03 engine runtime).

The two branches can run in either order. If the state backfill (0004) ran before the funded
fix (0003_milestones_of_funded_orders_are_funded), milestones the fix turned `funded` are still
in state `draft`. This step fills those rows with the same rule the backfill uses.
"""

from django.db import migrations


def refill_funded_drafts(apps, schema_editor):
    Milestone = apps.get_model("engagement", "Milestone")
    drafts = Milestone.objects.filter(state="draft", payment="funded", acceptance="pending")
    drafts.filter(progress__gt=0).update(state="in_progress")
    drafts.filter(progress=0).update(state="funded")


class Migration(migrations.Migration):

    dependencies = [
        ("engagement", "0003_milestones_of_funded_orders_are_funded"),
        ("engagement", "0004_milestone_state_backfill"),
    ]

    operations = [migrations.RunPython(refill_funded_drafts, migrations.RunPython.noop)]
