"""Spec 06 gap closing: provider config selection, FX records, refund fee, settlement report,
PDF invoices and statements, and a wider randomized ledger property test."""

from __future__ import annotations

import random
import re
import zlib
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.core import pdf as pdfmod
from apps.finance import fx, gateways, invoices, ledger, paymob, reconciliation, refunds
from apps.finance.funding import CurrencyNotSupported
from apps.finance.models import (
    Conversion,
    ExchangeRate,
    Invoice,
    LedgerEntry,
    LedgerTransaction,
    PaymentIntent,
    PaymentProviderConfig,
    ReconciliationMismatch,
    RefundPolicy,
    RefundPolicyVersion,
)
from tests.factories import UserFactory
from tests.payments_helpers import auth, make_project, make_provider

pytestmark = pytest.mark.django_db


def _font_missing() -> bool:
    try:
        pdfmod._font_path()
        return False
    except pdfmod.PdfUnavailable:
        return True


# ── Task 2: selection by PaymentProviderConfig ──────────────────────────────
def test_gateway_follows_the_setting_when_no_provider_row_exists(settings):
    settings.PAYMENT_GATEWAY = "mock"
    assert gateways.get_gateway(currency="EGP").name == "mock"


def test_a_configured_provider_row_wins_for_its_currencies_only(settings):
    settings.PAYMENT_GATEWAY = "mock"
    PaymentProviderConfig.objects.create(
        provider="paymob",
        is_active=True,
        status="configured",
        credentials_present=True,
        supported_currencies=["EGP"],
    )
    assert gateways.get_gateway(currency="EGP").name == "paymob"
    assert gateways.get_gateway(currency="usd").name == "mock"
    assert gateways.get_gateway("mock", currency="EGP").name == "mock"  # explicit name wins


@pytest.mark.parametrize(
    "flags",
    [
        {"is_active": False},
        {"status": "suspended"},
        {"credentials_present": False},
    ],
)
def test_a_provider_row_that_is_off_or_without_credentials_is_ignored(settings, flags):
    settings.PAYMENT_GATEWAY = "mock"
    row = dict(
        provider="paymob",
        is_active=True,
        status="configured",
        credentials_present=True,
        supported_currencies=["EGP"],
    )
    row.update(flags)
    PaymentProviderConfig.objects.create(**row)
    assert gateways.get_gateway(currency="EGP").name == "mock"


# ── Req 1.4: currency and FX ────────────────────────────────────────────────
def test_paymob_refuses_a_currency_the_account_is_not_enabled_for(settings):
    settings.PAYMOB_CURRENCIES = ["EGP"]
    settings.PAYMOB_SECRET_KEY = "sk_test_fake"
    intent = PaymentIntent.objects.create(amount=Decimal("10"), currency="USD", reference="PAY-U")
    with pytest.raises(paymob.PaymobCurrencyNotEnabled):
        paymob.PaymobGateway().create_intention(intent, {"phone_number": "01000000000"})
    assert issubclass(CurrencyNotSupported, Exception)


def test_usd_is_allowed_once_the_owner_enables_it(settings, monkeypatch):
    settings.PAYMOB_CURRENCIES = ["EGP", "USD"]
    settings.PAYMOB_SECRET_KEY = "sk_test_fake"
    settings.PAYMOB_INTEGRATION_IDS = "card:1"
    sent = {}

    def fake(method, url, **kw):
        sent.update(kw["json"])

        class R:
            status_code = 200

            def json(self):
                return {"id": 1, "client_secret": "cs"}

        return R()

    monkeypatch.setattr(paymob.httpx, "request", fake)
    intent = PaymentIntent.objects.create(amount=Decimal("10"), currency="USD", reference="PAY-U2")
    paymob.PaymobGateway().create_intention(intent, {"phone_number": "01000000000"})
    assert sent["currency"] == "USD"


def test_a_usd_payment_records_both_amounts_and_the_rate_once():
    ExchangeRate.objects.create(base_currency_code="USD", quote_currency_code="EGP", rate="50.5")
    intent = PaymentIntent.objects.create(
        amount=Decimal("10.00"), currency="USD", reference="PAY-FX", status="succeeded"
    )
    first = fx.record_for_intent(intent)
    again = fx.record_for_intent(intent)
    assert first.pk == again.pk and Conversion.objects.count() == 1
    assert (first.source_amount, first.destination_amount) == (Decimal("10.00"), Decimal("505.00"))
    assert first.quote.provider_reference == "PAY-FX" and first.rate == Decimal("50.5")


def test_no_stored_rate_means_no_conversion_and_no_invented_rate():
    intent = PaymentIntent.objects.create(amount=Decimal("5"), currency="USD", reference="PAY-N")
    assert fx.record_for_intent(intent) is None and Conversion.objects.count() == 0


def test_an_egp_payment_needs_no_conversion():
    intent = PaymentIntent.objects.create(amount=Decimal("5"), currency="EGP", reference="PAY-E")
    assert fx.record_for_intent(intent) is None


# ── Req 5.3: provider fee on refunds ────────────────────────────────────────
def _fee_policy(pct="2.5", bearer="client"):
    policy = RefundPolicy.objects.create(code="ms-test", engagement_type="milestone")
    return RefundPolicyVersion.objects.create(
        policy=policy,
        semantic_version="1.0.0",
        status="published",
        published_at=timezone.now(),
        rules={"provider_fee": {"pct": pct, "bearer": bearer}},
    )


def _entries(txn):
    return {(e.account.code, e.debit, e.credit) for e in txn.entries.all()}


def test_a_refund_with_no_fee_rule_returns_everything_as_before():
    client = UserFactory()
    _, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    refunds.cancel_before_start(ms[0], client)
    txn = LedgerTransaction.objects.get(kind="refund")
    assert not any(code == "processing_fees" for code, _, _ in _entries(txn))


def test_client_bears_the_refund_fee_and_it_is_booked():
    _fee_policy("2.5", "client")
    client = UserFactory()
    _, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    refunds.cancel_before_start(ms[0], client)
    txn = LedgerTransaction.objects.get(kind="refund")
    assert _entries(txn) == {
        ("client_funds", Decimal("100.00"), Decimal("0.00")),
        ("escrow", Decimal("0.00"), Decimal("97.50")),
        ("processing_fees", Decimal("0.00"), Decimal("2.50")),
    }


def test_platform_bears_the_refund_fee_as_an_expense():
    _fee_policy("2.5", "platform")
    client = UserFactory()
    _, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    refunds.cancel_before_start(ms[0], client)
    txn = LedgerTransaction.objects.get(kind="refund")
    assert _entries(txn) == {
        ("client_funds", Decimal("100.00"), Decimal("0.00")),
        ("processing_fees", Decimal("2.50"), Decimal("0.00")),
        ("escrow", Decimal("0.00"), Decimal("102.50")),
    }


def test_a_nonsense_fee_rule_is_ignored():
    version = _fee_policy("abc", "client")
    assert refunds.provider_fee_rule(Decimal("100")) == (Decimal("0.00"), "platform")
    version.rules = {"provider_fee": {"pct": "250", "bearer": "client"}}
    version.save()
    assert refunds.provider_fee_rule(Decimal("100"))[0] == Decimal("0.00")


# ── Req 6.1/6.2: settlement report ──────────────────────────────────────────
def _paid(ref, txn_id, amount="100.00", currency="EGP"):
    return PaymentIntent.objects.create(
        amount=Decimal(amount), currency=currency, status="succeeded", gateway="paymob",
        reference=ref, provider_data={"transaction_id": txn_id},
    )  # fmt: skip


def test_settlement_report_flags_each_kind_and_alerts_finance(monkeypatch):
    events = []
    monkeypatch.setattr(reconciliation, "emit", lambda *a, **k: events.append(a))
    _paid("PAY-A", 1)  # matches
    _paid("PAY-B", 2)  # amount differs
    _paid("PAY-C", 3)  # not in the report
    csv_text = (
        "transaction_id,amount_cents,currency,success\n"
        "1,10000,EGP,true\n"
        "2,9000,EGP,true\n"
        "99,500,EGP,true\n"
    )
    run = reconciliation.reconcile_settlement_report(reconciliation.parse_settlement_csv(csv_text))
    kinds = set(ReconciliationMismatch.objects.values_list("mismatch_type", flat=True))
    assert kinds == {"amount_mismatch", "missing_internal", "missing_provider"}
    assert run.items_checked == 3 and run.mismatches_found == 3
    assert [e[0] for e in events] == ["finance.reconciliation.mismatch"] * 3


def test_settlement_report_repeats_nothing_and_a_clean_report_is_clean():
    _paid("PAY-A", 1)
    rows = [{"transaction_id": "1", "amount_cents": 10000, "currency": "EGP", "success": True}]
    assert reconciliation.reconcile_settlement_report(rows).mismatches_found == 0
    rows[0]["currency"] = "USD"
    reconciliation.reconcile_settlement_report(rows)
    n = ReconciliationMismatch.objects.count()
    reconciliation.reconcile_settlement_report(rows)
    assert ReconciliationMismatch.objects.count() == n == 1


def test_an_open_settlement_mismatch_blocks_that_providers_payout():
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    PaymentIntent.objects.create(
        amount=Decimal("100"), currency="EGP", status="succeeded", gateway="paymob",
        reference="PAY-Z", milestone_uuid=ms[0].uuid, provider_data={"transaction_id": 7},
    )  # fmt: skip
    rows = [{"transaction_id": "7", "amount_cents": 5000, "currency": "EGP", "success": True}]
    reconciliation.reconcile_settlement_report(rows)
    assert reconciliation.payouts_blocked(provider_user)


# ── Task 10: PDF ────────────────────────────────────────────────────────────
def _streams(data: bytes) -> list[bytes]:
    out = []
    for m in re.finditer(rb"stream\n(.*?)\nendstream", data, re.S):
        try:
            out.append(zlib.decompress(m.group(1)))
        except zlib.error:
            out.append(m.group(1))
    return out


def _invoice(user, project="Build"):
    seq, num = invoices.next_number()
    return Invoice.objects.create(
        number=num, sequence=seq, kind="platform_fee", recipient_user=user,
        client=user.email, project=project, amount=Decimal("12.00"), currency="EGP",
        issued_at=timezone.now().date(), status="paid",
        lines=[{"key": "platform_fee", "amount": "10.00"}, {"key": "tax", "amount": "2.00"}],
    )  # fmt: skip


def test_english_pdf_is_a_valid_document_with_selectable_text():
    inv = _invoice(UserFactory(), project="Site (v2) \\ build")
    data = invoices.invoice_pdf(inv, "en")
    assert data.startswith(b"%PDF-1.4") and data.rstrip().endswith(b"%%EOF")
    body = b"".join(_streams(data))
    assert b"Tax invoice" in body and inv.number.encode() in body
    assert b"Site \\(v2\\) \\\\ build" in body  # brackets and backslash are escaped
    assert invoices.invoice_pdf(inv, "en") == data  # same input, same bytes


@pytest.mark.skipif(_font_missing(), reason="no Arabic-capable font on this host")
def test_arabic_pdf_draws_right_to_left_text_onto_the_page():
    inv = _invoice(UserFactory())
    data = invoices.invoice_pdf(inv, "ar")
    assert data.startswith(b"%PDF-1.4") and b"/Subtype /Image" in data
    raster = max(_streams(data), key=len)
    assert len(raster) == 1190 * 1684 and min(raster) == 0  # some ink on the page
    assert invoices.invoice_pdf(inv, "ar") == data


def test_pdf_xref_offsets_point_at_their_objects():
    data = pdfmod.render_pdf("T", ["a", "b"])
    start = int(re.search(rb"startxref\n(\d+)", data).group(1))
    assert data[start : start + 4] == b"xref"
    offsets = re.findall(rb"(\d{10}) 00000 n", data)
    for i, off in enumerate(offsets, start=1):
        assert data[int(off) :].startswith(f"{i} 0 obj".encode())


def test_long_text_goes_onto_more_pages():
    data = pdfmod.render_pdf("T", [f"line {i}" for i in range(200)])
    assert data.count(b"/Type /Page ") >= 3


def test_invoice_pdf_endpoint_is_recipient_only_and_statement_pdf_lists_my_invoices():
    user = UserFactory()
    inv = _invoice(user)
    _invoice(UserFactory())
    ok = auth(user).get(f"/api/v1/finance/invoices/{inv.uuid}/pdf?lang=en")
    assert ok.status_code == 200 and ok["Content-Type"] == "application/pdf"
    assert ok.content.startswith(b"%PDF")
    assert auth(UserFactory()).get(f"/api/v1/finance/invoices/{inv.uuid}/pdf").status_code == 404
    now = timezone.now()
    st = auth(user).get(f"/api/v1/finance/statements/pdf?year={now.year}&month={now.month}")
    assert st.status_code == 200 and st["Content-Type"] == "application/pdf"
    text = b"".join(_streams(st.content))
    assert text.count(b"USAM-") == 1
    assert auth(user).get("/api/v1/finance/statements/pdf?month=13").status_code == 400


def _body(response) -> dict:
    body = response.json()
    return body.get("data", body) if isinstance(body, dict) else body


# ── Task 12: the balances the pages show come from the ledger ───────────────
def test_earnings_summary_shows_the_ledger_balance_after_a_release():
    client = UserFactory()
    provider_user, provider = make_provider()
    _, ms = make_project(client, provider, ("100.00",), fee="0.00")
    ledger.post_release(
        "R-API", client_user=client, provider_user=provider_user, gross=Decimal("100.00"),
        fee=Decimal("10.00"), currency="EGP",
    )  # fmt: skip
    data = _body(auth(provider_user).get("/api/v1/freelancer/earnings/summary"))
    egp = next(c for c in data["currencies"] if c["currency"] == "EGP")
    assert (
        Decimal(str(egp["available"]))
        == ledger.account_balance("provider_earnings", user=provider_user)
        == Decimal("90.00")
    )
    assert Decimal(str(egp["fees"])) == Decimal("10.00")
    other = _body(auth(UserFactory()).get("/api/v1/freelancer/earnings/summary"))
    assert not any(Decimal(str(c["available"])) for c in other["currencies"])


# ── Task 1: randomized ledger property test over every posting kind ─────────
@pytest.mark.parametrize("seed", range(8))
def test_every_posting_balances_and_forbidden_negatives_are_refused(seed):
    rng = random.Random(seed)
    for i in range(12):
        client = UserFactory()
        provider_user, _ = make_provider(slug=f"p{seed}-{i}")
        gross = Decimal(rng.randint(100, 500000)) / 100
        ledger.fund_escrow(f"F-{seed}-{i}", payer_user=client, amount=gross)
        refund = (gross * Decimal(rng.randint(0, 100)) / 100).quantize(Decimal("0.01"))
        if refund > 0:
            ledger.post_refund(f"RF-{seed}-{i}", client_user=client, amount=refund)
        rest = gross - refund
        fee = (rest * Decimal(rng.randint(0, 20)) / 100).quantize(Decimal("0.01"))
        warranty = (rest * Decimal(rng.randint(0, 10)) / 100).quantize(Decimal("0.01"))
        if rest > 0:
            ledger.post_release(
                f"RL-{seed}-{i}", client_user=client, provider_user=provider_user,
                gross=rest, fee=fee, warranty=warranty, enforce=True,
            )  # fmt: skip
        earned = ledger.account_balance("provider_earnings", user=provider_user)
        payout = (earned * Decimal(rng.randint(0, 100)) / 100).quantize(Decimal("0.01"))
        if payout > 0:
            ledger.post_payout_in_transit(
                f"PO-{seed}-{i}", provider_user=provider_user, amount=payout
            )
            ledger.post_payout_confirmed(
                f"PC-{seed}-{i}", provider_user=provider_user, amount=payout
            )
        if warranty > 0:
            ledger.post_warranty_release(
                f"WR-{seed}-{i}", provider_user=provider_user, amount=warranty
            )
        # Nothing can be taken twice: client holds nothing, and a bigger refund is refused.
        assert ledger.account_balance("client_funds", user=client) == Decimal("0.00")
        with pytest.raises(ledger.InsufficientFunds):
            ledger.post_refund(f"XR-{seed}-{i}", client_user=client, amount=Decimal("0.01"))
        assert ledger.account_balance("provider_earnings", user=provider_user) >= 0
    for txn in LedgerTransaction.objects.all():
        entries = list(LedgerEntry.objects.filter(transaction=txn))
        assert sum(e.debit for e in entries) == sum(e.credit for e in entries)
