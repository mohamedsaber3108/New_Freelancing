"""
Platform-fee invoices, printable HTML, monthly statements and the tax-authority hook.

PDF: no PDF library is installed (checked the venv: no reportlab, weasyprint, xhtml2pdf or
fpdf), and a new dependency is not part of this change. `render_invoice_html` returns a
standalone, print-styled page in Arabic or English. A user prints it to PDF in the browser.
`TaxInvoiceProvider` is the seam for the Egyptian Tax Authority e-invoice submission. The only
implementation is a no-op: nothing is sent to any authority until an accountant confirms scope.
"""

from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal
from html import escape

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Invoice, InvoiceSequence

ENTITY = "usam"


# ── Numbering ────────────────────────────────────────────────────────────────
@transaction.atomic
def next_number(entity: str = ENTITY, year: int | None = None) -> tuple[int, str]:
    """Take the next gap-free number for an issuing entity. The counter row is locked."""
    year = year or timezone.now().year
    try:
        with transaction.atomic():
            InvoiceSequence.objects.get_or_create(entity=entity, year=year)
    except IntegrityError:  # another request created it first
        pass
    row = InvoiceSequence.objects.select_for_update().get(entity=entity, year=year)
    row.last_number += 1
    row.save(update_fields=["last_number", "updated_at"])
    return row.last_number, f"{entity.upper()}-{year}-{row.last_number:06d}"


# ── Issue ────────────────────────────────────────────────────────────────────
@transaction.atomic
def issue_fee_invoice(
    *, milestone, client_user, fee: Decimal, tax: Decimal, currency: str
) -> Invoice | None:
    """Platform-fee invoice to the client for one released milestone. Once per milestone."""
    if fee <= 0:
        return None
    existing = Invoice.objects.filter(
        kind="platform_fee", milestone_uuid=milestone.uuid, recipient_user=client_user
    ).first()
    if existing:
        return existing
    seq, number = next_number()
    return Invoice.objects.create(
        number=number,
        sequence=seq,
        entity=ENTITY,
        kind="platform_fee",
        order=milestone.project.order,
        recipient_user=client_user,
        milestone_uuid=milestone.uuid,
        client=getattr(client_user, "email", "") or "",
        project=milestone.project.name,
        amount=fee + tax,
        currency=currency,
        issued_at=date.today(),
        due_at=date.today(),
        status="paid",
        lines=[
            {"key": "platform_fee", "amount": str(fee)},
            {"key": "tax", "amount": str(tax)},
        ],
    )


@transaction.atomic
def issue_offplatform_invoice(owner, link, *, client_name: str, due_at: date | None) -> Invoice:
    """An invoice from a freelancer to a client outside the platform, paid through `link`.

    Numbers run per freelancer (`FL<id>-<year>-<seq>`), gap-free, so they are the freelancer's own
    series and not the platform's. The owner holds the invoice (`recipient_user`) so the existing
    HTML and PDF endpoints serve it. Marked paid when the link is paid (funding.settle_link_intent).
    """
    entity = f"FL{owner.uuid.hex[:12]}"
    seq, number = next_number(entity)
    who = f"{client_name} <{link.client_email}>" if link.client_email else client_name
    return Invoice.objects.create(
        number=number,
        sequence=seq,
        entity=entity,
        kind="payment_link",
        recipient_user=owner,
        payment_link=link,
        client=who[:200],
        project=link.title,
        amount=link.amount,
        currency=link.currency,
        issued_at=date.today(),
        due_at=due_at,
        status="sent",
        lines=[{"key": "service", "amount": str(link.amount)}],
    )


# ── Printable view ───────────────────────────────────────────────────────────
_TEXT = {
    "en": {
        "title": "Tax invoice",
        "number": "Invoice no.",
        "date": "Date",
        "client": "Billed to",
        "project": "Project",
        "platform_fee": "Platform fee",
        "service": "Service",
        "tax": "Tax",
        "total": "Total",
        "status": "Status",
        "print": "Print or save as PDF",
    },
    "ar": {
        "title": "فاتورة ضريبية",
        "number": "رقم الفاتورة",
        "date": "التاريخ",
        "client": "الفاتورة إلى",
        "project": "المشروع",
        "platform_fee": "رسوم المنصة",
        "service": "الخدمة",
        "tax": "الضريبة",
        "total": "الإجمالي",
        "status": "الحالة",
        "print": "اطبع أو احفظ كملف PDF",
    },
}


def render_invoice_html(invoice: Invoice, lang: str = "en") -> str:
    """A standalone page. Every dynamic value is escaped."""
    lang = lang if lang in _TEXT else "en"
    t = _TEXT[lang]
    direction = "rtl" if lang == "ar" else "ltr"
    rows = "".join(
        f"<tr><td>{escape(t.get(line.get('key', ''), line.get('key', '')))}</td>"
        f"<td class='n'>{escape(str(line.get('amount', '')))} {escape(invoice.currency)}</td></tr>"
        for line in (invoice.lines or [])
    )
    return (
        f"<!doctype html><html lang='{lang}' dir='{direction}'><head><meta charset='utf-8'>"
        f"<title>{escape(invoice.number)}</title><style>"
        "body{font-family:system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem}"
        "table{width:100%;border-collapse:collapse}td,th{padding:.5rem;"
        "border-bottom:1px solid #ccc;"
        "text-align:start}.n{font-variant-numeric:tabular-nums}"
        "@media print{.noprint{display:none}}</style></head><body>"
        f"<h1>{t['title']}</h1>"
        f"<p>{t['number']}: <b>{escape(invoice.number)}</b><br>"
        f"{t['date']}: {escape(str(invoice.issued_at or ''))}<br>"
        f"{t['client']}: {escape(invoice.client)}<br>"
        f"{t['project']}: {escape(invoice.project)}<br>"
        f"{t['status']}: {escape(invoice.status)}</p>"
        f"<table>{rows}<tr><th>{t['total']}</th>"
        f"<th class='n'>{escape(str(invoice.amount))} {escape(invoice.currency)}</th></tr></table>"
        f"<p class='noprint'><button onclick='window.print()'>{t['print']}</button></p>"
        "</body></html>"
    )


def invoice_pdf(invoice: Invoice, lang: str = "en") -> bytes:
    """The invoice as a PDF (spec 06 req 7.1), in Arabic (right to left) or English."""
    from apps.core.pdf import render_pdf

    lang = lang if lang in _TEXT else "en"
    t = _TEXT[lang]
    lines = [
        f"{t['number']}: {invoice.number}",
        f"{t['date']}: {invoice.issued_at or ''}",
        f"{t['client']}: {invoice.client}",
        f"{t['project']}: {invoice.project}",
        f"{t['status']}: {invoice.status}",
        "",
    ]
    for line in invoice.lines or []:
        label = t.get(line.get("key", ""), line.get("key", ""))
        lines.append(f"{label}: {line.get('amount', '')} {invoice.currency}")
    lines.append(f"{t['total']}: {invoice.amount} {invoice.currency}")
    return render_pdf(t["title"], lines, rtl=lang == "ar")


# ── Statements ───────────────────────────────────────────────────────────────
_STATEMENT_TITLE = {"en": "Monthly statement", "ar": "كشف حساب شهري"}


def statement_pdf(user, year: int, month: int, lang: str = "en") -> bytes:
    """Monthly statement as a PDF: the same invoices the CSV lists."""
    from apps.core.pdf import render_pdf

    lang = lang if lang in _STATEMENT_TITLE else "en"
    rows = Invoice.objects.filter(
        recipient_user=user, issued_at__year=year, issued_at__month=month
    ).order_by("issued_at", "sequence")
    lines = [f"{year}-{month:02d}", ""]
    total = Decimal("0.00")
    currency = ""
    for inv in rows:
        lines.append(f"{inv.number}  {inv.issued_at}  {inv.amount} {inv.currency}  {inv.status}")
        total += inv.amount
        currency = inv.currency
    lines.append("")
    lines.append(f"{_TEXT[lang]['total']}: {total} {currency}".strip())
    return render_pdf(_STATEMENT_TITLE[lang], lines, rtl=lang == "ar")


def statement_csv(user, year: int, month: int) -> str:
    """Monthly statement for a client: the invoices issued to them in that month."""
    rows = Invoice.objects.filter(
        recipient_user=user, issued_at__year=year, issued_at__month=month
    ).order_by("issued_at", "sequence")
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["number", "date", "project", "kind", "amount", "currency", "status"])
    for inv in rows:
        # Spreadsheet formula guard: these strings come from users.
        safe = lambda v: "'" + v if v[:1] in ("=", "+", "-", "@") else v  # noqa: E731
        writer.writerow(
            [
                inv.number,
                inv.issued_at,
                safe(inv.project),
                inv.kind,
                inv.amount,
                inv.currency,
                inv.status,
            ]
        )
    return out.getvalue()


# ── Tax authority hook ───────────────────────────────────────────────────────
class TaxInvoiceProvider:
    """Seam for e-invoice submission to the Egyptian Tax Authority."""

    name = "none"

    def submit(self, invoice: Invoice) -> dict:  # pragma: no cover - interface
        raise NotImplementedError


class NoopTaxInvoiceProvider(TaxInvoiceProvider):
    """Does nothing and says so. Replace after the accountant confirms scope."""

    def submit(self, invoice: Invoice) -> dict:
        return {"submitted": False, "reason": "no tax invoice provider is configured"}


def get_tax_provider() -> TaxInvoiceProvider:
    return NoopTaxInvoiceProvider()
