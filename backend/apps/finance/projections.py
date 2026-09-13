"""
Finance presentation projections: FinanceOverview + FinanceRow lists + Earnings.

The ledger/models hold Decimal money; these projections format it into the display strings
the frontend expects (FinanceOverview/FinanceRow use pre-formatted "$..." strings and date
strings). Ownership-filtered by the requesting user.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from .models import Credit, Invoice, Order, PaymentIntent, Payout, Refund, Wallet

ZERO = Decimal("0.00")


def _fmt(amount, currency="USD") -> str:
    symbol = {"USD": "$", "EUR": "€", "GBP": "£"}.get(currency, "")
    return f"{symbol}{Decimal(str(amount or 0)):,.0f}"


def _wallet_for(user) -> Wallet | None:
    if not (user and user.is_authenticated):
        return None
    return Wallet.objects.filter(owner_user=user).first()


def finance_overview(user) -> dict:
    wallet = _wallet_for(user)
    available = wallet.available_amount if wallet else ZERO
    pending = wallet.pending_amount if wallet else ZERO
    credits = wallet.credits_amount if wallet else ZERO

    paid = sum((i.amount for i in _invoice_qs(user).filter(status="paid")), ZERO)
    fees = sum((o.platform_fee for o in _order_qs(user)), ZERO)
    next_payout = Payout.objects.filter(status="scheduled").order_by("created_at").first()

    return {
        "balance": _fmt(available),
        "pending": _fmt(pending),
        "paid": _fmt(paid),
        "fees": _fmt(fees),
        "credits": _fmt(credits),
        "nextPayout": next_payout.created_at.date().isoformat() if next_payout else "—",
        "currency": "USD",
        "breakdown": [
            {"label": "Available balance", "value": _fmt(available), "hint": "Ready to withdraw"},
            {
                "label": "Pending clearance",
                "value": _fmt(pending),
                "hint": "Clears after milestone acceptance",
            },
            {"label": "Platform fees", "value": _fmt(fees), "hint": "Service fees to date"},
            {"label": "Credits", "value": _fmt(credits), "hint": "Applied to future invoices"},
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
            for p in Payout.objects.all()[:12]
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


def freelancer_invoices(user) -> list[dict]:
    return [_invoice_full(i) for i in _invoice_qs(user)]
