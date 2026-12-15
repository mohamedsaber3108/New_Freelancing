"""Record duplicate (kind, reference) ledger transactions before the unique constraint (0006).

Nothing is deleted or changed. Each extra row becomes an open ReconciliationMismatch so a human
can investigate. If duplicates exist, 0006 will fail until they are resolved by hand.
"""

from django.db import migrations
from django.db.models import Count


def record_duplicates(apps, schema_editor):
    Txn = apps.get_model("finance", "LedgerTransaction")
    Run = apps.get_model("finance", "ReconciliationRun")
    Mismatch = apps.get_model("finance", "ReconciliationMismatch")
    groups = (
        Txn.objects.values("kind", "reference").annotate(n=Count("id")).filter(n__gt=1).iterator()
    )
    run = None
    for group in groups:
        if run is None:
            run = Run.objects.create(
                provider="ledger",
                status="completed",
                note="Duplicate (kind, reference) ledger rows found before unique constraint",
            )
        rows = list(
            Txn.objects.filter(kind=group["kind"], reference=group["reference"]).order_by(
                "created_at", "id"
            )
        )
        for extra in rows[1:]:
            Mismatch.objects.create(
                run=run,
                mismatch_type="duplicate_internal",
                payment_reference=group["reference"][:64],
                detail=f"kind={group['kind']} keep={rows[0].uuid} duplicate={extra.uuid}"[:255],
            )
    if run is not None:
        run.mismatches_found = Mismatch.objects.filter(run=run).count()
        run.save(update_fields=["mismatches_found"])


class Migration(migrations.Migration):
    dependencies = [("finance", "0004_payoutdestination_payoutdestinationchange")]

    operations = [migrations.RunPython(record_duplicates, migrations.RunPython.noop)]
