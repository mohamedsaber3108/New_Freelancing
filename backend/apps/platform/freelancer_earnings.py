"""
Freelancer earnings from the ledger (Spec 10 task 9, requirement 4.3).

Every figure is read from the caller's own ledger accounts and their own milestones; nothing is
estimated. One block per currency, because currencies are never added together.

* available   : balance of `provider_earnings` (released money, ready for a payout)
* held        : balance of `warranty_hold` (released, kept back until the warranty window ends)
* inTransit   : balance of `payouts_in_transit` (payout sent, bank has not confirmed)
* paidOut     : payouts the bank confirmed (debits on `payouts_in_transit`)
* inEscrow    : milestones funded by a client and not released yet (the freelancer's work, funded)
* fees        : platform fee taken on the releases and link payments that paid this freelancer
* earned      : net credited to the freelancer (after fees), warranty hold included, each
                released amount counted once
"""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import ExtractYear

from apps.finance import ledger
from apps.finance.models import LedgerAccount, LedgerEntry

ZERO = Decimal("0.00")
_OWN_CODES = (ledger.PROVIDER_EARNINGS, ledger.WARRANTY_HOLD, ledger.PAYOUTS_IN_TRANSIT)
_FEE_KINDS = ("release", "link_payment")
_ESCROW_STATES = ("funded", "in_progress", "submitted", "revision_requested")


def _num(value) -> float:
    return float(value or ZERO)


def _blank(currency: str) -> dict:
    return {
        "currency": currency,
        "available": ZERO,
        "held": ZERO,
        "inTransit": ZERO,
        "paidOut": ZERO,
        "inEscrow": ZERO,
        "fees": ZERO,
        "earned": ZERO,
    }


def _own_entries(user):
    return LedgerEntry.objects.filter(account__owner_user=user, account__code__in=_OWN_CODES)


def _fee_entries(user):
    """Platform-fee credits in the same transactions that paid this user."""
    txns = (
        _own_entries(user)
        .filter(transaction__kind__in=_FEE_KINDS, credit__gt=0)
        .values("transaction_id")
    )
    return LedgerEntry.objects.filter(
        transaction_id__in=txns, account__code=ledger.PLATFORM_REVENUE, credit__gt=0
    )


def _escrow_by_currency(user) -> dict:
    from apps.engagement.models import Milestone

    rows = (
        Milestone.objects.filter(project__provider__owner_user=user, state__in=_ESCROW_STATES)
        .values("currency")
        .annotate(total=Sum("amount"))
    )
    return {r["currency"]: r["total"] or ZERO for r in rows}


def summary(user) -> dict:
    blocks: dict[str, dict] = {}

    def block(currency):
        return blocks.setdefault(currency, _blank(currency))

    for acct in LedgerAccount.objects.filter(owner_user=user, code__in=_OWN_CODES):
        b = block(acct.currency)
        key = {
            ledger.PROVIDER_EARNINGS: "available",
            ledger.WARRANTY_HOLD: "held",
            ledger.PAYOUTS_IN_TRANSIT: "inTransit",
        }[acct.code]
        b[key] += acct.balance()
    flows = _own_entries(user).values("account__code", "account__currency", "transaction__kind")
    for r in flows.annotate(d=Sum("debit"), c=Sum("credit")):
        b = block(r["account__currency"])
        if r["account__code"] == ledger.PAYOUTS_IN_TRANSIT:
            b["paidOut"] += r["d"] or ZERO
        elif r["transaction__kind"] != "warranty_release":
            b["earned"] += r["c"] or ZERO
    for r in _fee_entries(user).values("account__currency").annotate(c=Sum("credit")):
        block(r["account__currency"])["fees"] += r["c"] or ZERO
    for currency, total in _escrow_by_currency(user).items():
        block(currency)["inEscrow"] += total

    years: dict[tuple, dict] = defaultdict(lambda: {"earned": ZERO, "fees": ZERO, "paidOut": ZERO})
    own = (
        _own_entries(user)
        .annotate(year=ExtractYear("created_at"))
        .values("year", "account__code", "account__currency", "transaction__kind")
        .annotate(d=Sum("debit"), c=Sum("credit"))
    )
    for r in own:
        y = years[(r["year"], r["account__currency"])]
        if r["account__code"] == ledger.PAYOUTS_IN_TRANSIT:
            y["paidOut"] += r["d"] or ZERO
        elif r["transaction__kind"] != "warranty_release":
            y["earned"] += r["c"] or ZERO
    fee_rows = (
        _fee_entries(user)
        .annotate(year=ExtractYear("created_at"))
        .values("year", "account__currency")
        .annotate(c=Sum("credit"))
    )
    for r in fee_rows:
        years[(r["year"], r["account__currency"])]["fees"] += r["c"] or ZERO

    return {
        "currencies": [
            {k: (_num(v) if k != "currency" else v) for k, v in b.items()}
            for _c, b in sorted(blocks.items())
        ],
        "years": [
            {
                "year": year,
                "currency": currency,
                "earned": _num(v["earned"]),
                "fees": _num(v["fees"]),
                "gross": _num(v["earned"] + v["fees"]),
                "paidOut": _num(v["paidOut"]),
            }
            for (year, currency), v in sorted(years.items(), reverse=True)
        ],
        "taxNote": "Amounts are net of platform fees. Consult a tax professional for filings.",
    }


def _safe(value: str) -> str:
    """Spreadsheet formula guard: a cell that starts with = + - or @ is read as a formula."""
    return "'" + value if value[:1] in ("=", "+", "-", "@") else value


def export_csv(user, year: int) -> str:
    """Every ledger movement on the caller's earnings accounts in `year`, oldest first."""
    rows = (
        _own_entries(user)
        .filter(created_at__year=year)
        .select_related("account", "transaction")
        .order_by("created_at", "id")
    )
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["date", "reference", "kind", "account", "currency", "credit", "debit", "memo"])
    for e in rows:
        writer.writerow(
            [
                e.created_at.date().isoformat(),
                _safe(e.transaction.reference),
                e.transaction.kind,
                e.account.code,
                e.account.currency,
                e.credit,
                e.debit,
                _safe(e.transaction.memo),
            ]
        )
    return out.getvalue()
