"""Make the ledger append-only in PostgreSQL, and seed the fee schedule row.

The trigger: UPDATE and DELETE on the ledger tables raise an error. The app layer
(finance.models._ImmutableMixin) blocks the same operations first. The trigger is the backstop for
raw SQL and other code paths. It is skipped on SQLite (tests). It was written without a
PostgreSQL server on the build host, so run the migration once on a staging copy before deploy.

The fee row copies the values that were already the code defaults (platform 10%, processing 2.9%,
rush 15%, tax 0%). The owner edits them in admin. This does not change any price.
"""

from django.db import migrations

TABLES = ("finance_ledger_transaction", "finance_ledger_entry")


def add_triggers(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(
        "CREATE OR REPLACE FUNCTION finance_ledger_block_change() RETURNS trigger AS $$ "
        "BEGIN RAISE EXCEPTION 'ledger rows are append-only (%)', TG_OP; END; "
        "$$ LANGUAGE plpgsql"
    )
    for table in TABLES:
        schema_editor.execute(f"DROP TRIGGER IF EXISTS {table}_append_only ON {table}")
        schema_editor.execute(
            f"CREATE TRIGGER {table}_append_only BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION finance_ledger_block_change()"
        )


def drop_triggers(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    for table in TABLES:
        schema_editor.execute(f"DROP TRIGGER IF EXISTS {table}_append_only ON {table}")
    schema_editor.execute("DROP FUNCTION IF EXISTS finance_ledger_block_change()")


def seed_fee_schedule(apps, schema_editor):
    FeeSchedule = apps.get_model("finance", "FeeSchedule")
    if FeeSchedule.objects.exists():
        return
    FeeSchedule.objects.create(
        name="default",
        note="Values copied from the earlier code defaults. Owner may change them (open question Q6).",
    )


class Migration(migrations.Migration):
    dependencies = [("finance", "0008_invoicesequence_paymentlink_and_more")]
    operations = [
        migrations.RunPython(add_triggers, drop_triggers),
        migrations.RunPython(seed_fee_schedule, migrations.RunPython.noop),
    ]
