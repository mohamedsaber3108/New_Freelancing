"""T3b: account erasure keeps the ledger intact and anonymizes the user row.

Finding (see plan/QUESTIONS.md): the identity consumer clears first_name and last_name only.
email, name_ar and avatar stay on the user row. Whether to clear them is a legal decision,
so the logic is not changed here. The email test is xfail(strict) and will fail loudly
(XPASS) the day erasure starts clearing it, prompting removal of the marker."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.finance import ledger
from apps.finance.models import LedgerAccount, LedgerEntry, LedgerTransaction
from apps.legal import enforcement
from apps.legal.models import AccountDeletionRequest

pytestmark = pytest.mark.django_db


@pytest.fixture
def erased_user(django_user_model):
    return django_user_model.objects.create_user(
        email="erase-me@example.com",
        password="x",
        first_name="Erase",
        last_name="Me",
        name_ar="امحني",
    )


def _snapshot():
    return (
        sorted(LedgerAccount.objects.values_list("pk", "code", "owner_user_id")),
        sorted(LedgerTransaction.objects.values_list("pk", "reference", "kind")),
        sorted(LedgerEntry.objects.values_list("pk", "transaction_id", "account_id")),
    )


def _erase(user):
    req = AccountDeletionRequest.objects.create(user=user)
    enforcement.orchestrate_account_deletion(req)
    req.refresh_from_db()
    return req


def test_erasure_keeps_ledger_rows_and_clears_names(erased_user, django_user_model):
    ledger.fund_escrow("ref-t3b", payer_user=erased_user, amount=Decimal("75.00"))
    assert LedgerAccount.objects.filter(owner_user=erased_user).exists()
    before = _snapshot()
    entries_before = LedgerEntry.objects.count()
    assert entries_before >= 2

    req = _erase(erased_user)

    assert req.status == "completed"
    assert _snapshot() == before
    assert LedgerEntry.objects.count() == entries_before
    assert LedgerAccount.objects.filter(owner_user_id=erased_user.pk).exists()
    row = django_user_model.objects.get(pk=erased_user.pk)
    assert row.first_name == "" and row.last_name == ""


@pytest.mark.xfail(
    strict=True,
    reason="Open legal question (QUESTIONS.md): erasure does not clear email, name_ar or "
    "avatar on the user row. Do not change erasure logic without a legal decision.",
)
def test_erasure_clears_email_and_other_identifiers(erased_user, django_user_model):
    _erase(erased_user)
    row = django_user_model.objects.get(pk=erased_user.pk)
    assert row.email != "erase-me@example.com"
    assert row.name_ar == ""
