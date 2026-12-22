"""One ledger account per (code, owner): merge duplicates, then add the unique constraints.

Why: `ledger.get_account` was get-or-create with no unique key, so two requests racing on a new
account could each create one. Postings then split between the copies and `balance()` of each
copy was wrong.

Step 1 (data, `merge_duplicate_accounts`). For every group of accounts with the same
(code, owner_user, owner_organization) and more than one row:
  * Survivor = the oldest row (created_at, then id).
  * Refuse (raise `DuplicateAccountMergeError`, migration rolls back, nothing changes) when the
    rows disagree on `type` or `currency`. Summing them would change what a balance means.
  * Before: read each row's debit total and credit total. After: re-read the survivor and
    refuse unless its totals equal the sum of the group's totals. The whole ledger's entry count,
    debit total and credit total are also compared before and after. Any difference raises.
  * Entries of the other rows are repointed to the survivor, then the empty rows are deleted.
    Entries are never created, changed in amount, or deleted. Transactions stay balanced
    because only the account pointer moves.
The ledger tables are append-only through a PostgreSQL trigger (0009). That trigger blocks the
repoint, so the migration disables it on the entry table for this step only and enables it again
before it finishes. Both happen in the migration's transaction: if anything raises, PostgreSQL
rolls back the trigger change too. It needs the table owner, which the migration user is.

If the check raises on real data, do not edit the migration. Look at the named account group
and fix the data by hand (a reversing transaction), then run migrate again.

Step 2: four conditional unique constraints, one per owner shape. A plain unique constraint over
the three columns would let two platform accounts through, because NULL values are distinct.

Take a database snapshot before running this on production (DEPLOY.md).
"""

from collections import defaultdict
from decimal import Decimal

from django.db import migrations, models
from django.db.models import Count, Sum

ZERO = Decimal("0.00")


class DuplicateAccountMergeError(RuntimeError):
    """Merging duplicate ledger accounts would change a balance; nothing was changed."""


def _totals(Entry, **flt):
    agg = Entry.objects.filter(**flt).aggregate(d=Sum("debit"), c=Sum("credit"), n=Count("id"))
    return (agg["d"] or ZERO, agg["c"] or ZERO, agg["n"])


def merge_duplicate_accounts(apps, schema_editor):
    Account = apps.get_model("finance", "LedgerAccount")
    Entry = apps.get_model("finance", "LedgerEntry")
    conn = schema_editor.connection
    pg = conn.vendor == "postgresql"

    groups = defaultdict(list)
    keys = (
        Account.objects.values("code", "owner_user_id", "owner_organization_id")
        .annotate(n=Count("id"))
        .filter(n__gt=1)
    )
    for k in keys:
        key = (k["code"], k["owner_user_id"], k["owner_organization_id"])
        groups[key] = list(
            Account.objects.filter(
                code=key[0], owner_user_id=key[1], owner_organization_id=key[2]
            ).order_by("created_at", "id")
        )
    if not groups:
        return

    ledger_before = _totals(Entry)
    plan = []  # (key, survivor, others, expected debit, expected credit)
    for key, rows in groups.items():
        if len({r.type for r in rows}) > 1 or len({r.currency for r in rows}) > 1:
            raise DuplicateAccountMergeError(
                f"Ledger accounts {key} differ in type or currency "
                f"({sorted({(r.type, r.currency) for r in rows})}); merging would change the "
                "balance. Nothing was changed. Fix these accounts by hand, then migrate again."
            )
        debit = credit = ZERO
        for r in rows:
            d, c, _n = _totals(Entry, account_id=r.pk)
            debit, credit = debit + d, credit + c
        plan.append((key, rows[0], rows[1:], debit, credit))

    trigger = "finance_ledger_entry_append_only"
    if pg:
        schema_editor.execute(f"ALTER TABLE finance_ledger_entry DISABLE TRIGGER {trigger}")
    for key, survivor, others, debit, credit in plan:
        # _base_manager: a plain manager, also when called with the live models (the app-level
        # append-only queryset would refuse the repoint)
        Entry._base_manager.filter(account_id__in=[o.pk for o in others]).update(
            account_id=survivor.pk
        )
        after_d, after_c, _n = _totals(Entry, account_id=survivor.pk)
        if (after_d, after_c) != (debit, credit):
            raise DuplicateAccountMergeError(
                f"Merging ledger accounts {key} would change the balance: expected "
                f"debit {debit} / credit {credit}, got debit {after_d} / credit {after_c}. "
                "Nothing was changed."
            )
    if pg:
        # run the deferred foreign key checks now: ALTER TABLE refuses to run with them pending
        schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        schema_editor.execute(f"ALTER TABLE finance_ledger_entry ENABLE TRIGGER {trigger}")
    for _key, _survivor, others, _d, _c in plan:
        Account.objects.filter(pk__in=[o.pk for o in others]).delete()
    if pg:
        schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE")

    ledger_after = _totals(Entry)
    if ledger_after != ledger_before:
        raise DuplicateAccountMergeError(
            f"Ledger totals changed during the merge: before {ledger_before}, after "
            f"{ledger_after}. Nothing was changed."
        )


def _uniq(fields, name, owner_user_null, owner_org_null):
    return models.UniqueConstraint(
        fields=fields,
        condition=models.Q(
            owner_user__isnull=owner_user_null, owner_organization__isnull=owner_org_null
        ),
        name=name,
    )


class Migration(migrations.Migration):
    dependencies = [("finance", "0015_paymentproviderconfig_mpgs")]

    operations = [
        migrations.RunPython(merge_duplicate_accounts, migrations.RunPython.noop),
        migrations.AddConstraint(
            "ledgeraccount", _uniq(["code"], "uniq_ledger_acct_platform", True, True)
        ),
        migrations.AddConstraint(
            "ledgeraccount", _uniq(["code", "owner_user"], "uniq_ledger_acct_user", False, True)
        ),
        migrations.AddConstraint(
            "ledgeraccount",
            _uniq(["code", "owner_organization"], "uniq_ledger_acct_org", True, False),
        ),
        migrations.AddConstraint(
            "ledgeraccount",
            _uniq(
                ["code", "owner_user", "owner_organization"],
                "uniq_ledger_acct_user_org",
                False,
                False,
            ),
        ),
    ]
