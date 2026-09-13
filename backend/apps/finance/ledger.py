"""
Double-entry ledger posting. Every transaction must balance (sum of debits == credits).
Wallet balances and finance projections are derived from posted entries.
"""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction

from .models import AccountType, LedgerAccount, LedgerEntry, LedgerTransaction

ZERO = Decimal("0.00")


def get_account(
    code: str, type_: str, *, user=None, organization=None, currency: str = "USD"
) -> LedgerAccount:
    """Fetch or create a ledger account. owner null => platform-level account."""
    lookup = {"code": code, "owner_user": user, "owner_organization": organization}
    acct = LedgerAccount.objects.filter(**lookup).first()
    if acct:
        return acct
    return LedgerAccount.objects.create(type=type_, currency=currency, **lookup)


@transaction.atomic
def post(
    reference: str,
    entries: list[tuple[LedgerAccount, Decimal, Decimal]],
    *,
    kind: str = "generic",
    memo: str = "",
) -> LedgerTransaction:
    """
    Post a balanced transaction. `entries` is a list of (account, debit, credit).
    Raises ValueError if debits != credits.
    """
    total_debit = sum((e[1] for e in entries), ZERO)
    total_credit = sum((e[2] for e in entries), ZERO)
    if total_debit != total_credit:
        raise ValueError(f"Unbalanced transaction: debit {total_debit} != credit {total_credit}")

    txn = LedgerTransaction.objects.create(reference=reference, kind=kind, memo=memo)
    LedgerEntry.objects.bulk_create(
        [
            LedgerEntry(transaction=txn, account=acct, debit=debit, credit=credit)
            for acct, debit, credit in entries
        ]
    )
    return txn


@transaction.atomic
def fund_escrow(
    reference: str, *, payer_user, amount: Decimal, currency: str = "USD", memo: str = ""
) -> LedgerTransaction:
    """
    Client funds escrow: debit escrow (asset held by platform), credit the client's payable.
    Models money entering the platform's custody pending milestone release.
    """
    escrow = get_account("escrow", AccountType.ASSET, currency=currency)
    client_liab = get_account(
        "client_funds", AccountType.LIABILITY, user=payer_user, currency=currency
    )
    return post(
        reference,
        [(escrow, amount, ZERO), (client_liab, ZERO, amount)],
        kind="escrow",
        memo=memo or "Escrow funding",
    )


def account_balance(code: str, *, user=None, organization=None) -> Decimal:
    acct = LedgerAccount.objects.filter(
        code=code, owner_user=user, owner_organization=organization
    ).first()
    return acct.balance() if acct else ZERO
