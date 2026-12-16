"""
Finance presentation projections: FinanceOverview + FinanceRow lists + Earnings.

The ledger/models hold Decimal money; these projections format it into the display strings
the frontend expects (FinanceOverview/FinanceRow use pre-formatted "$..." strings and date
strings). Ownership-filtered by the requesting user.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from django.db import models

from . import ledger
from .models import Credit, Invoice, Order, PaymentIntent, Payout, Refund, Wallet, base_currency

ZERO = Decimal("0.00")


def _fmt(amount, currency="USD") -> str:
    symbol = {"USD": "$", "EUR": "€", "GBP": "£"}.get(currency, "")
    return f"{symbol}{Decimal(str(amount or 0)):,.0f}"


def _wallet_for(user) -> Wallet | None:
    if not (user and user.is_authenticated):
        return None
    return Wallet.objects.filter(owner_user=user).first()


def _ledger(code: str, user) -> Decimal:
    if not (user and user.is_authenticated):
        return ZERO
    return ledger.account_balance(code, user=user)


def finance_overview(user) -> dict:
    """Balances come from the ledger (the source of truth), not from the Wallet table, which
    nothing keeps in step with it.

    pending    = funds this user has in escrow as a client (client_funds)
    balance    = earnings ready to pay out (provider_earnings)
    in transit = payouts sent to the bank and not yet confirmed
    """
    currency = base_currency()
    escrow_held = _ledger(ledger.CLIENT_FUNDS, user)
    available = _ledger(ledger.PROVIDER_EARNINGS, user)
    warranty = _ledger(ledger.WARRANTY_HOLD, user)
    in_transit = _ledger(ledger.PAYOUTS_IN_TRANSIT, user)
    wallet = _wallet_for(user)
    credits = wallet.credits_amount if wallet else ZERO

    paid = sum((i.amount for i in _invoice_qs(user).filter(status="paid")), ZERO)
    fees = sum((o.platform_fee for o in _order_qs(user)), ZERO)
    next_payout = Payout.objects.filter(status="scheduled").order_by("created_at").first()

    return {
        "balance": _fmt(available, currency),
        "pending": _fmt(escrow_held, currency),
        "paid": _fmt(paid, currency),
        "fees": _fmt(fees, currency),
        "credits": _fmt(credits, currency),
        "nextPayout": next_payout.created_at.date().isoformat() if next_payout else "—",
        "currency": currency,
        "breakdown": [
            {
                "label": "Available balance",
                "value": _fmt(available, currency),
                "hint": "Ready to pay out",
            },
            {
                "label": "In escrow",
                "value": _fmt(escrow_held, currency),
                "hint": "Held until you accept each milestone",
            },
            {
                "label": "Warranty hold",
                "value": _fmt(warranty, currency),
                "hint": "Released after the warranty window",
            },
            {
                "label": "In transit",
                "value": _fmt(in_transit, currency),
                "hint": "Sent to the bank, not yet confirmed",
            },
            {
                "label": "Platform fees",
                "value": _fmt(fees, currency),
                "hint": "Service fees to date",
            },
            {
                "label": "Credits",
                "value": _fmt(credits, currency),
                "hint": "Applied to future invoices",
            },
        ],
    }


def _invoice_qs(user):
    qs = Invoice.objects.all()
    return qs.filter(order__user=user) if (user and user.is_authenticated) else qs.none()


def _order_qs(user):
    qs = Order.objects.all()
    return qs.filter(user=user) if (user and user.is_authenticated) else qs.none()


def finance_rows(kind: str, user) -> list[dict]:
    if kind == "invoices":
        return [_invoice_row(i) for i in _invoice_qs(user)]
    if kind == "payments":
        pis = (
            PaymentIntent.objects.filter(user=user)
            if (user and user.is_authenticated)
            else PaymentIntent.objects.none()
        )
        return [_payment_row(p) for p in pis]
    if kind == "payouts":
        return [_payout_row(p) for p in Payout.objects.all()]
    if kind == "refunds":
        return [_refund_row(r) for r in Refund.objects.all()]
    if kind == "credits":
        cs = (
            Credit.objects.filter(user=user)
            if (user and user.is_authenticated)
            else Credit.objects.none()
        )
        return [_credit_row(c) for c in cs]
    if kind == "history":
        rows = (
            [_invoice_row(i) for i in _invoice_qs(user)]
            + [_payout_row(p) for p in Payout.objects.all()]
            + [_refund_row(r) for r in Refund.objects.all()]
        )
        return sorted(rows, key=lambda r: r["date"], reverse=True)
    return []


def _invoice_row(i: Invoice) -> dict:
    return {
        "id": str(i.uuid),
        "reference": i.number,
        "counterparty": i.client,
        "description": i.project,
        "amount": _fmt(i.amount, i.currency),
        "status": i.status,
        "date": (i.issued_at or date.today()).isoformat(),
    }


def _payment_row(p: PaymentIntent) -> dict:
    return {
        "id": str(p.uuid),
        "reference": p.reference,
        "counterparty": p.method,
        "description": "Payment",
        "amount": _fmt(p.amount, p.currency),
        "status": p.status,
        "date": p.created_at.date().isoformat(),
        "method": p.method,
    }


def _payout_row(p: Payout) -> dict:
    return {
        "id": str(p.uuid),
        "reference": p.reference,
        "counterparty": p.provider_name,
        "description": "Payout",
        "amount": _fmt(p.amount, p.currency),
        "status": p.status,
        "date": p.created_at.date().isoformat(),
        "method": p.method,
    }


def _refund_row(r: Refund) -> dict:
    return {
        "id": str(r.uuid),
        "reference": r.reference,
        "counterparty": r.counterparty,
        "description": r.reason,
        "amount": _fmt(r.amount, r.currency),
        "status": r.status,
        "date": r.created_at.date().isoformat(),
    }


def _credit_row(c: Credit) -> dict:
    return {
        "id": str(c.uuid),
        "reference": c.reference,
        "counterparty": "USAM",
        "description": c.description,
        "amount": _fmt(c.amount, c.currency),
        "status": c.status,
        "date": c.created_at.date().isoformat(),
    }


# ── freelancer OS ─────────────────────────────────────────────────────────────
def earnings(user) -> dict:
    invoices = list(_invoice_qs(user))
    paid = sum((i.amount for i in invoices if i.status == "paid"), ZERO)
    pending = sum((i.amount for i in invoices if i.status in ("sent", "draft")), ZERO)
    fees = sum((o.platform_fee for o in _order_qs(user)), ZERO)
    revenue = paid + pending

    return {
        "totals": {
            "revenue": float(revenue),
            "pending": float(pending),
            "available": float(paid),
            "paid": float(paid),
            "fees": float(fees),
        },
        "currency": "USD",
        "byMonth": [],
        "payouts": [
            {
                "id": str(p.uuid),
                "at": p.created_at.date().isoformat(),
                "amount": float(p.amount),
                "method": p.method,
                "status": p.status,
            }
            # Payout rows carry no owner (only a provider name), so they cannot be scoped to this
            # user. Listing them leaked other users' payouts. Show none here; the freelancer
            # earnings page reads the user's own ledger instead.
            for p in Payout.objects.none()
        ],
        "invoices": [_invoice_full(i) for i in invoices],
        "taxNote": "Amounts are net of platform fees. Consult a tax professional for filings.",
    }


def _invoice_full(i: Invoice) -> dict:
    return {
        "id": str(i.uuid),
        "number": i.number,
        "client": i.client,
        "project": i.project,
        "amount": float(i.amount),
        "currency": i.currency,
        "issuedAt": (i.issued_at or date.today()).isoformat(),
        "dueAt": (i.due_at or date.today()).isoformat(),
        "status": i.status,
    }


invoice_full = _invoice_full


def freelancer_invoices(user) -> list[dict]:
    """Invoices on the freelancer's orders, plus those they wrote for off-platform clients."""
    if not (user and user.is_authenticated):
        return []
    mine = Invoice.objects.filter(
        models.Q(order__user=user) | models.Q(kind="payment_link", recipient_user=user)
    )
    return [_invoice_full(i) for i in mine]
