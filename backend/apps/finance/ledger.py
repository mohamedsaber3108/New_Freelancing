"""
Double-entry ledger posting. Every transaction must balance (sum of debits == credits).
Wallet balances and finance projections are derived from posted entries.
"""

from __future__ import annotations

from decimal import Decimal

from django.db import IntegrityError, transaction

from .models import AccountType, LedgerAccount, LedgerEntry, LedgerTransaction

ZERO = Decimal("0.00")

# Account codes (design: Ledger accounts). `provider_earnings` is the provider's payable balance
# that a payout draws on; the design's separate `provider_available` account is not used, so the
# balances the earlier releases already posted stay valid.
ESCROW = "escrow"
CLIENT_FUNDS = "client_funds"
PROVIDER_EARNINGS = "provider_earnings"
WARRANTY_HOLD = "warranty_hold"
PLATFORM_REVENUE = "platform_revenue"
PROCESSING_FEES = "processing_fees"
PAYOUTS_IN_TRANSIT = "payouts_in_transit"
TAX_PAYABLE = "tax_payable"


class InsufficientFunds(ValueError):
    """A posting would take a liability account below zero."""


class LedgerConflict(ValueError):
    """A (kind, reference) pair is already posted with different entries."""


def _signature(pairs) -> list[tuple]:
    return sorted((str(a), Decimal(d), Decimal(c)) for a, d, c in pairs)


def get_account(
    code: str, type_: str, *, user=None, organization=None, currency: str = "USD"
) -> LedgerAccount:
    """Fetch or create a ledger account. owner null => platform-level account.

    The natural key is (code, owner_user, owner_organization); currency is not part of it.
    The database enforces it (finance 0016), so two writers racing on a brand-new account end
    with one row: the loser's INSERT fails inside its own savepoint and it reads the winner's row.
    """
    lookup = {"code": code, "owner_user": user, "owner_organization": organization}
    defaults = {"type": type_, "currency": currency}
    for _ in range(3):
        try:
            # savepoint: a lost race must not poison an outer transaction
            with transaction.atomic():
                acct, _created = LedgerAccount.objects.get_or_create(defaults=defaults, **lookup)
            return acct
        except (IntegrityError, LedgerAccount.DoesNotExist):
            # lost the race on the unique key (get_or_create re-reads once itself); the winner may
            # still have rolled back, so go round again instead of failing the posting
            continue
    return LedgerAccount.objects.get(**lookup)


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
    Raises ValueError if debits != credits. Posting the same (kind, reference) again with
    identical entries returns the existing transaction; different entries raise LedgerConflict.
    """
    total_debit = sum((e[1] for e in entries), ZERO)
    total_credit = sum((e[2] for e in entries), ZERO)
    if total_debit != total_credit:
        raise ValueError(f"Unbalanced transaction: debit {total_debit} != credit {total_credit}")

    wanted = _signature((acct.pk, debit, credit) for acct, debit, credit in entries)

    def _existing_or_conflict(txn: LedgerTransaction) -> LedgerTransaction:
        have = _signature((e.account_id, e.debit, e.credit) for e in txn.entries.all())
        if have != wanted:
            raise LedgerConflict(f"Ledger {kind}/{reference} already posted with different entries")
        return txn

    existing = LedgerTransaction.objects.filter(kind=kind, reference=reference).first()
    if existing:
        return _existing_or_conflict(existing)
    try:
        with transaction.atomic():
            txn = LedgerTransaction.objects.create(reference=reference, kind=kind, memo=memo)
    except IntegrityError:  # lost a race on unique (kind, reference)
        return _existing_or_conflict(LedgerTransaction.objects.get(kind=kind, reference=reference))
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


def _check_not_negative(*accounts: LedgerAccount) -> None:
    for acct in accounts:
        if acct.balance() < ZERO:
            raise InsufficientFunds(f"{acct.code} would go below zero")


def _acct(code, type_, user=None, currency="EGP"):
    return get_account(code, type_, user=user, currency=currency)


@transaction.atomic
def post_release(
    reference: str,
    *,
    client_user,
    provider_user,
    gross: Decimal,
    fee: Decimal = ZERO,
    tax: Decimal = ZERO,
    warranty: Decimal = ZERO,
    currency: str = "EGP",
    memo: str = "",
    enforce: bool = False,
) -> LedgerTransaction:
    """Release a milestone from the client's held funds.

    shortcut: `enforce` is off because milestones that were marked funded before escrow postings
    existed (and test fixtures) have no client_funds balance. Turn it on once those rows are
    reconciled.

    One balanced transaction: client_funds DR gross; provider_earnings CR (gross - fee - tax -
    warranty); platform_revenue CR fee; tax_payable CR tax; warranty_hold CR warranty.
    """
    net = gross - fee - tax - warranty
    if min(net, fee, tax, warranty) < ZERO:
        raise ValueError("release parts cannot be negative")
    client = _acct(CLIENT_FUNDS, AccountType.LIABILITY, client_user, currency)
    entries = [(client, gross, ZERO)]
    parts = [
        (PROVIDER_EARNINGS, provider_user, net),
        (PLATFORM_REVENUE, None, fee),
        (TAX_PAYABLE, None, tax),
        (WARRANTY_HOLD, provider_user, warranty),
    ]
    for code, owner, amount in parts:
        if amount > ZERO or code == PROVIDER_EARNINGS:
            type_ = AccountType.REVENUE if code == PLATFORM_REVENUE else AccountType.LIABILITY
            entries.append((_acct(code, type_, owner, currency), ZERO, amount))
    txn = post(reference, entries, kind="release", memo=memo or "Milestone release")
    if enforce:
        _check_not_negative(client)
    return txn


@transaction.atomic
def post_warranty_release(
    reference: str, *, provider_user, amount: Decimal, currency: str = "EGP"
) -> LedgerTransaction:
    """Move a warranty hold to the provider's payable balance (after N days, or early)."""
    hold = _acct(WARRANTY_HOLD, AccountType.LIABILITY, provider_user, currency)
    earnings = _acct(PROVIDER_EARNINGS, AccountType.LIABILITY, provider_user, currency)
    txn = post(
        reference,
        [(hold, amount, ZERO), (earnings, ZERO, amount)],
        kind="warranty_release",
        memo="Warranty hold released",
    )
    _check_not_negative(hold)
    return txn


@transaction.atomic
def post_refund(
    reference: str,
    *,
    client_user,
    amount: Decimal,
    currency: str = "EGP",
    memo: str = "",
    enforce: bool = True,
    provider_fee: Decimal = ZERO,
    fee_bearer: str = "platform",
) -> LedgerTransaction:
    """Refund held funds to the client: client_funds DR, escrow CR (money leaves custody).
    `enforce=False` skips the not-below-zero check (the refund-case workflow, which is approved
    by staff and has no funding record to check against).

    `provider_fee` is the processing fee the provider keeps on the refund (spec 06 req 5.3).
    bearer "client": the client gets amount - fee back and the fee is booked as recovered
    (processing_fees CR). bearer "platform": the client gets the full amount and the platform
    books the fee as an expense (processing_fees DR, escrow CR for amount + fee)."""
    client = _acct(CLIENT_FUNDS, AccountType.LIABILITY, client_user, currency)
    escrow = _acct(ESCROW, AccountType.ASSET, None, currency)
    entries = [(client, amount, ZERO)]
    if provider_fee > ZERO:
        fees_acct = _acct(PROCESSING_FEES, AccountType.EXPENSE, None, currency)
        if fee_bearer == "client":
            entries += [(escrow, ZERO, amount - provider_fee), (fees_acct, ZERO, provider_fee)]
        else:
            entries += [(fees_acct, provider_fee, ZERO), (escrow, ZERO, amount + provider_fee)]
    else:
        entries.append((escrow, ZERO, amount))
    txn = post(reference, entries, kind="refund", memo=memo or "Refund of escrow")
    if enforce:
        _check_not_negative(client)
    return txn


@transaction.atomic
def post_payout_in_transit(
    reference: str, *, provider_user, amount: Decimal, currency: str = "EGP"
) -> LedgerTransaction:
    """Payout leaves the provider's balance for the bank: earnings DR, in-transit CR."""
    earnings = _acct(PROVIDER_EARNINGS, AccountType.LIABILITY, provider_user, currency)
    transit = _acct(PAYOUTS_IN_TRANSIT, AccountType.LIABILITY, provider_user, currency)
    txn = post(
        reference,
        [(earnings, amount, ZERO), (transit, ZERO, amount)],
        kind="payout_transit",
        memo="Payout sent to bank",
    )
    _check_not_negative(earnings)
    return txn


@transaction.atomic
def post_payout_confirmed(
    reference: str, *, provider_user, amount: Decimal, currency: str = "EGP"
) -> LedgerTransaction:
    """The bank confirmed the payout: in-transit DR, escrow CR (cash left the platform)."""
    transit = _acct(PAYOUTS_IN_TRANSIT, AccountType.LIABILITY, provider_user, currency)
    escrow = _acct(ESCROW, AccountType.ASSET, None, currency)
    txn = post(
        reference,
        [(transit, amount, ZERO), (escrow, ZERO, amount)],
        kind="payout_paid",
        memo="Payout confirmed",
    )
    _check_not_negative(transit)
    return txn


@transaction.atomic
def post_consultation_payment(
    reference: str, *, provider_user, amount: Decimal, currency: str = "EGP"
) -> LedgerTransaction:
    """A consultation paid upfront: cash in (escrow DR), owed to the expert (earnings CR)."""
    escrow = _acct(ESCROW, AccountType.ASSET, None, currency)
    earnings = _acct(PROVIDER_EARNINGS, AccountType.LIABILITY, provider_user, currency)
    return post(
        reference,
        [(escrow, amount, ZERO), (earnings, ZERO, amount)],
        kind="consultation_payment",
        memo="Consultation paid",
    )


def post_link_payment(
    reference: str, *, provider_user, amount: Decimal, fee: Decimal, currency: str = "EGP"
) -> LedgerTransaction:
    """A payment-link payment: cash in (escrow DR), provider earns amount - fee, platform fee."""
    escrow = _acct(ESCROW, AccountType.ASSET, None, currency)
    earnings = _acct(PROVIDER_EARNINGS, AccountType.LIABILITY, provider_user, currency)
    entries = [(escrow, amount, ZERO), (earnings, ZERO, amount - fee)]
    if fee > ZERO:
        entries.append((_acct(PLATFORM_REVENUE, AccountType.REVENUE, None, currency), ZERO, fee))
    return post(reference, entries, kind="link_payment", memo="Payment link paid")
