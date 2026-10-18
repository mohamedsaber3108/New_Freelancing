"""M5 unit: dynamic quote engine, ledger double-entry, payment gateway."""

from decimal import Decimal

import pytest

from apps.finance import pricing
from apps.finance.models import AccountType, FeeSchedule

pytestmark = pytest.mark.unit


class TestQuoteEngine:
    def test_base_quote_totals_balance(self, db):
        q = pricing.build_quote({"base": 1000, "currency": "USD", "taxable": False})
        # subtotal = base (no addons/complexity/team/rush); total = subtotal + fee + taxes
        assert q["subtotal"] == 1000.0
        assert q["taxes"] == 0.0
        assert q["platformFee"] > 0
        assert round(q["subtotal"] + q["platformFee"] + q["taxes"], 2) == q["total"]

    def test_addons_and_complexity(self, db):
        q = pricing.build_quote(
            {
                "base": 1000,
                "currency": "USD",
                "addons": [{"id": "a", "label": "SEO", "detail": "", "amount": 500}],
                "complexity": 1.5,
            }
        )
        kinds = [l["kind"] for l in q["lines"]]
        assert "addon" in kinds and "complexity" in kinds and "fee" in kinds
        # base 1000 + addon 500 = 1500; complexity 1.5 adds 750 => subtotal 2250
        assert q["subtotal"] == 2250.0

    def test_team_scaling_adds_line(self, db):
        q = pricing.build_quote({"base": 1000, "currency": "USD", "teamSize": 3})
        team_lines = [l for l in q["lines"] if l["kind"] == "team"]
        assert len(team_lines) == 1
        # 2 extra members * 850 = 1700
        assert team_lines[0]["amount"] == 1700.0

    def test_rush_surcharge(self, db):
        base_q = pricing.build_quote({"base": 1000, "currency": "USD"})
        rush_q = pricing.build_quote({"base": 1000, "currency": "USD", "rush": True})
        assert rush_q["total"] > base_q["total"]
        assert any(l["kind"] == "timeline" for l in rush_q["lines"])

    def test_taxable_adds_tax_line(self):
        fs = FeeSchedule(
            name="t",
            platform_fee_pct=Decimal("10"),
            tax_pct=Decimal("14"),
            rush_surcharge_pct=Decimal("15"),
        )
        q = pricing.build_quote({"base": 1000, "currency": "USD", "taxable": True}, fee_schedule=fs)
        assert q["taxes"] > 0
        assert any(l["kind"] == "tax" for l in q["lines"])

    def test_quote_shape_matches_contract(self, db):
        q = pricing.build_quote({"base": 500, "currency": "USD"})
        for key in (
            "id",
            "currency",
            "lines",
            "subtotal",
            "platformFee",
            "taxes",
            "total",
            "weeks",
            "teamSize",
            "note",
        ):
            assert key in q
        for line in q["lines"]:
            assert set(line.keys()) == {"id", "label", "detail", "amount", "kind"}


class TestPricingIntelligence:
    def test_shape(self):
        p = pricing.pricing_intelligence(
            {"base": 80, "complexity": 1.2, "urgency": 1.5, "demand": 2}
        )
        for key in ("suggestedRange", "recommended", "marketPercentile", "drivers", "reasoning"):
            assert key in p
        assert p["suggestedRange"]["min"] <= p["suggestedRange"]["max"]


class TestLedger:
    def test_post_balanced_transaction(self, db):
        from apps.finance import ledger

        escrow = ledger.get_account("escrow", AccountType.ASSET)
        liab = ledger.get_account("client_funds", AccountType.LIABILITY)
        txn = ledger.post(
            "TX-1",
            [(escrow, Decimal("100"), Decimal("0")), (liab, Decimal("0"), Decimal("100"))],
            kind="escrow",
        )
        assert txn.entries.count() == 2
        assert escrow.balance() == Decimal("100")
        assert liab.balance() == Decimal("100")

    def test_unbalanced_transaction_rejected(self, db):
        from apps.finance import ledger

        escrow = ledger.get_account("escrow", AccountType.ASSET)
        liab = ledger.get_account("client_funds", AccountType.LIABILITY)
        with pytest.raises(ValueError):
            ledger.post(
                "TX-2",
                [(escrow, Decimal("100"), Decimal("0")), (liab, Decimal("0"), Decimal("90"))],
            )


class TestGateway:
    def test_mock_gateway_succeeds(self, db):
        from apps.finance.gateways import get_gateway
        from apps.finance.models import PaymentIntent, PaymentStatus

        intent = PaymentIntent.objects.create(
            reference="PAY-X",
            amount=Decimal("500"),
            currency="USD",
            status=PaymentStatus.PROCESSING,
        )
        settled = get_gateway("mock").charge(intent)
        assert settled.status == PaymentStatus.SUCCEEDED
        assert settled.gateway_ref.startswith("mock_")
