"""Concurrent writers on real PostgreSQL (finance gaps, item 3).

The DB constraint `uniq_ledger_kind_ref` and the milestone row lock must leave exactly one set of
ledger lines when two requests arrive at the same moment."""

from __future__ import annotations

import threading
from decimal import Decimal

import pytest
from django.db import connection

from apps.finance import ledger
from apps.finance.models import LedgerEntry, LedgerTransaction
from apps.trust import engines as trust_engines
from tests.factories import UserFactory
from tests.integration.test_p0_acceptance_and_access import _project

pytestmark = [
    pytest.mark.skipif(
        connection.vendor != "postgresql",
        reason="needs real PostgreSQL: SQLite cannot run two writers at once",
    ),
    pytest.mark.django_db(transaction=True),
]


def _accounts_exist(client):
    """Create the accounts first. `get_account` is get-or-create with no unique key on
    LedgerAccount, so two writers racing on a brand-new account can each create one. That is a
    separate gap from (kind, reference); these tests isolate the constraint."""
    from apps.finance.models import AccountType

    ledger.get_account("escrow", AccountType.ASSET, currency="EGP")
    ledger.get_account("client_funds", AccountType.LIABILITY, user=client, currency="EGP")


def _race(fn, n=2):
    """Run `fn(i)` in n threads released together. Returns [(result, error)] in thread order."""
    barrier = threading.Barrier(n, timeout=30)
    out = [None] * n

    def run(i):
        try:
            barrier.wait()
            out[i] = (fn(i), None)
        except Exception as exc:  # noqa: BLE001 - the test inspects every outcome
            out[i] = (None, exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=run, args=(i,)) for i in range(n)]
    [t.start() for t in threads]
    [t.join(60) for t in threads]
    assert all(o is not None for o in out), "a thread did not finish"
    return out


def test_two_simultaneous_accepts_of_one_milestone_post_one_set_of_lines():
    from apps.engagement.models import Milestone

    client = UserFactory()
    _, _, milestone = _project(client, slug="dbl")
    out = _race(
        lambda i: trust_engines.accept_milestone(Milestone.objects.get(pk=milestone.pk), user=client)
    )
    assert [e for _, e in out] == [None, None]  # the second caller gets the first acceptance
    assert out[0][0].pk == out[1][0].pk
    releases = LedgerTransaction.objects.filter(kind="release")
    assert releases.count() == 1
    entries = LedgerEntry.objects.filter(transaction=releases.get())
    assert sum(e.debit for e in entries) == sum(e.credit for e in entries) == Decimal("5000.00")
    assert entries.count() >= 2


def test_two_simultaneous_posts_with_the_same_reference_leave_one_transaction():
    client = UserFactory()
    _accounts_exist(client)
    out = _race(
        lambda i: ledger.fund_escrow(
            "RACE-1", payer_user=client, amount=Decimal("10.00"), currency="EGP"
        )
    )
    assert [e for _, e in out] == [None, None]  # same entries: the loser gets the winner's row
    assert out[0][0].pk == out[1][0].pk
    assert LedgerTransaction.objects.filter(kind="escrow", reference="RACE-1").count() == 1
    assert LedgerEntry.objects.filter(transaction=out[0][0]).count() == 2


def test_two_simultaneous_posts_with_different_amounts_one_wins_one_conflicts():
    client = UserFactory()
    _accounts_exist(client)
    amounts = [Decimal("10.00"), Decimal("20.00")]
    out = _race(
        lambda i: ledger.fund_escrow("RACE-2", payer_user=client, amount=amounts[i], currency="EGP")
    )
    errors = [e for _, e in out if e is not None]
    assert len(errors) == 1 and isinstance(errors[0], ledger.LedgerConflict)
    assert LedgerTransaction.objects.filter(kind="escrow", reference="RACE-2").count() == 1
