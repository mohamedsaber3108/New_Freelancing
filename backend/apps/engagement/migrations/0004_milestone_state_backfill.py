"""Fill Milestone.state from the legacy payment + acceptance fields.

Four set-based UPDATEs, applied in priority order (a later rule never overwrites an earlier
one because each only touches rows still in the default `draft`). The legacy fields are not
changed. Reverse is a no-op: the old fields still hold the truth.
"""

from django.db import migrations
from django.db.models import Q


def backfill(apps, schema_editor):
    Milestone = apps.get_model("engagement", "Milestone")
    draft = Milestone.objects.filter(state="draft")
    draft.filter(payment="released").update(state="released")
    draft = Milestone.objects.filter(state="draft")
    draft.filter(acceptance="accepted").update(state="accepted")
    draft = Milestone.objects.filter(state="draft")
    draft.filter(acceptance="in_review").update(state="submitted")
    draft = Milestone.objects.filter(state="draft", payment="funded")
    draft.filter(progress__gt=0).update(state="in_progress")
    draft.filter(Q(progress=0)).update(state="funded")


class Migration(migrations.Migration):
    dependencies = [("engagement", "0003_engine_runtime")]
    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
