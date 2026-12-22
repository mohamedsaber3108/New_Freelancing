"""One ledger account per (code, owner): the race in get_account, and the merge migration."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor

from apps.finance import ledger
from apps.finance.models import AccountType, LedgerAccount, LedgerEntry, LedgerTransaction
from tests.factories import UserFactory
from tests.test_ledger_concurrency import _race

BEFORE = [("finance", "0015_paymentproviderconfig_mpgs")]
AFTER = [("finance", "0016_ledger_account_unique_owner_code")]


# ── the race ─────────────────────────────────────────────────────────────────
@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="needs real PostgreSQL: SQLite cannot run two writers at once",
)
@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("owned", [False, True], ids=["platform", "user"])
def test_two_simultaneous_get_account_calls_create_one_row(owned):
    user = UserFactory() if owned else None
    out = _race(
        lambda i: ledger.get_account(
            "race_acct", AccountType.LIABILITY, user=user, currency="EGP"
        ).pk,
        n=4,
    )
    assert [e for _, e in out] == [None] * 4
    assert len({pk for pk, _ in out}) == 1
    assert LedgerAccount.objects.filter(code="race_acct").count() == 1


# ── the constraints (run on SQLite and PostgreSQL) ───────────────────────────
@pytest.mark.django_db
def test_database_refuses_a_second_platform_account_and_get_account_reuses_it():
    first = ledger.get_account("escrow", AccountType.ASSET, currency="EGP")
    with pytest.raises(IntegrityError), transaction.atomic():
        LedgerAccount.objects.create(code="escrow", type=AccountType.ASSET, currency="EGP")
    assert ledger.get_account("escrow", AccountType.ASSET, currency="USD").pk == first.pk


@pytest.mark.django_db
def test_get_account_inside_an_outer_transaction_keeps_working_after_a_lost_insert():
    user = UserFactory()
    with transaction.atomic():
        a = ledger.get_account("client_funds", AccountType.LIABILITY, user=user)
        b = ledger.get_account("client_funds", AccountType.LIABILITY, user=user)
        assert a.pk == b.pk
        assert LedgerAccount.objects.count() == 1


# ── the merge migration ──────────────────────────────────────────────────────
def _old_models():
    apps = MigrationExecutor(connection).loader.project_state(BEFORE).apps
    return (
        apps.get_model("finance", "LedgerAccount"),
        apps.get_model("finance", "LedgerEntry"),
        (apps.get_model("finance", "LedgerTransaction")),
    )


def _latest():
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())


def _post(Entry, Txn, ref, rows):
    txn = Txn.objects.create(kind="generic", reference=ref)
    for account, debit, credit in rows:
        Entry.objects.create(
            transaction=txn, account=account, debit=Decimal(debit), credit=Decimal(credit)
        )


@pytest.mark.django_db(transaction=True)
def test_migration_merges_duplicate_accounts_and_keeps_every_balance():
    MigrationExecutor(connection).migrate(BEFORE)
    Account, Entry, Txn = _old_models()
    try:
        dup1 = Account.objects.create(code="escrow", type="asset", currency="EGP")
        dup2 = Account.objects.create(code="escrow", type="asset", currency="EGP")
        dup3 = Account.objects.create(code="escrow", type="asset", currency="EGP")
        other = Account.objects.create(code="client_funds", type="liability", currency="EGP")
        _post(Entry, Txn, "T1", [(dup1, "100.00", "0"), (other, "0", "100.00")])
        _post(Entry, Txn, "T2", [(dup2, "40.00", "0"), (other, "0", "40.00")])
        _post(Entry, Txn, "T3", [(other, "15.00", "0"), (dup3, "0", "15.00")])
        keep = (
            Entry.objects.count(),
            sum(e.debit for e in Entry.objects.all()),
            sum(e.credit for e in Entry.objects.all()),
        )

        MigrationExecutor(connection).migrate(AFTER)

        assert LedgerAccount.objects.filter(code="escrow").count() == 1
        survivor = LedgerAccount.objects.get(code="escrow")
        assert survivor.pk == dup1.pk  # the oldest row survives
        assert survivor.balance() == Decimal("125.00")  # 100 + 40 - 15
        assert LedgerAccount.objects.get(code="client_funds").balance() == Decimal("125.00")
        assert LedgerEntry.objects.filter(account=survivor).count() == 3
        assert (
            LedgerEntry.objects.count(),
            sum(e.debit for e in LedgerEntry.objects.all()),
            sum(e.credit for e in LedgerEntry.objects.all()),
        ) == keep
        assert LedgerTransaction.objects.count() == 3
        if connection.vendor == "postgresql":  # the append-only trigger is back on
            with pytest.raises(Exception, match="append-only"), transaction.atomic():
                connection.cursor().execute("UPDATE finance_ledger_entry SET debit = debit")
    finally:
        _latest()


@pytest.mark.django_db(transaction=True)
def test_migration_refuses_when_duplicates_differ_in_type_and_changes_nothing():
    MigrationExecutor(connection).migrate(BEFORE)
    Account, Entry, Txn = _old_models()
    try:
        a = Account.objects.create(code="odd", type="asset", currency="EGP")
        b = Account.objects.create(code="odd", type="liability", currency="EGP")
        c = Account.objects.create(code="escrow", type="asset", currency="EGP")
        _post(Entry, Txn, "T1", [(a, "10.00", "0"), (b, "0", "10.00")])
        _post(Entry, Txn, "T2", [(c, "5.00", "0"), (b, "0", "5.00")])

        with pytest.raises(Exception, match="differ in type or currency"):
            MigrationExecutor(connection).migrate(AFTER)

        # rolled back: both duplicates and all entries are still there, still unconstrained
        assert Account.objects.filter(code="odd").count() == 2
        assert Entry.objects.count() == 4
        assert Entry.objects.filter(account_id=a.pk).count() == 1
        assert Entry.objects.filter(account_id=b.pk).count() == 2
    finally:
        # the data cannot be merged, so remove it before bringing the schema forward
        if connection.vendor == "postgresql":
            with connection.cursor() as cur:
                cur.execute("ALTER TABLE finance_ledger_entry DISABLE TRIGGER USER")
        Entry.objects.all().delete()
        if connection.vendor == "postgresql":
            with connection.cursor() as cur:
                cur.execute("ALTER TABLE finance_ledger_entry ENABLE TRIGGER USER")
        Account.objects.all().delete()
        _latest()
