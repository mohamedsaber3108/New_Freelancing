"""M8 unit: payout engine (escrow drawdown), subscription/retainer billing, dunning, coupons."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

pytestmark = [pytest.mark.unit, pytest.mark.django_db]


def _provider(user=None):
    from apps.talent.models import Provider
    from tests.factories import UserFactory

    u = user or UserFactory(role="freelancer")
    return (
        Provider.objects.create(
            owner_user=u, provider_type="freelancer", slug=f"p-{u.id}", name="Ada Dev"
        ),
        u,
    )


def _seed_earnings(provider_user, amount):
    """Credit provider_earnings (as milestone acceptance would)."""
    from apps.finance import ledger
    from apps.finance.models import AccountType

    escrow = ledger.get_account("escrow", AccountType.ASSET)
    earnings = ledger.get_account("provider_earnings", AccountType.LIABILITY, user=provider_user)
    ledger.post(
        "SEED",
        [
            (escrow, Decimal(str(amount)), Decimal("0")),
            (earnings, Decimal("0"), Decimal(str(amount))),
        ],
        kind="release",
    )


class TestPayoutEngine:
    def test_payout_draws_down_escrow(self):
        from apps.billing import engine
        from apps.finance import ledger

        provider, user = _provider()
        _seed_earnings(user, 5000)
        assert ledger.account_balance("escrow") == Decimal("5000.00")

        payout = engine.process_payout(provider)
        assert payout is not None
        assert payout.amount == Decimal("5000.00")
        # Escrow asset drawn down to 0; provider earnings settled to 0.
        assert ledger.account_balance("escrow") == Decimal("0.00")
        assert ledger.account_balance("provider_earnings", user=user) == Decimal("0.00")

    def test_no_payout_when_zero_balance(self):
        from apps.billing import engine

        provider, user = _provider()
        assert engine.process_payout(provider) is None

    def test_process_all_payouts_batch(self):
        from apps.billing import engine

        provider, user = _provider()
        _seed_earnings(user, 3000)
        batch = engine.process_all_payouts()
        assert batch.item_count == 1
        assert batch.total_amount == Decimal("3000.00")


class TestSubscriptionBilling:
    def test_subscription_charges_and_advances(self):
        from apps.billing import engine
        from apps.billing.models import BillingStatus, Subscription
        from tests.factories import UserFactory

        sub = Subscription.objects.create(
            user=UserFactory(),
            plan="pro",
            interval="monthly",
            amount=Decimal("49.00"),
            next_bill_at=date.today(),
        )
        run = engine.charge_subscription(sub)
        sub.refresh_from_db()
        assert run.status == "charged"
        assert sub.status == BillingStatus.ACTIVE
        assert sub.next_bill_at > date.today()

    def test_coupon_reduces_charge(self):
        from apps.billing import engine
        from apps.billing.models import Coupon, Subscription
        from tests.factories import UserFactory

        Coupon.objects.create(code="HALF", percent_off=50, active=True)
        sub = Subscription.objects.create(
            user=UserFactory(),
            plan="pro",
            amount=Decimal("100.00"),
            coupon_code="HALF",
            next_bill_at=date.today(),
        )
        run = engine.charge_subscription(sub)
        assert run.amount == Decimal("50.00")


class TestRetainerBilling:
    def test_retainer_charges_and_pays_provider(self):
        from apps.billing import engine
        from apps.billing.models import Retainer
        from apps.finance import ledger
        from tests.factories import UserFactory

        provider, puser = _provider()
        ret = Retainer.objects.create(
            provider=provider,
            client_user=UserFactory(),
            client_name="Acme",
            monthly_amount=Decimal("4000.00"),
            hours_included=40,
            hours_used=45,
            overage_rate=Decimal("100.00"),
            next_bill_at=date.today(),
        )
        run = engine.charge_retainer(ret)
        # monthly 4000 + 5 overage hours * 100 = 4500
        assert run.amount == Decimal("4500.00")
        assert ledger.account_balance("provider_earnings", user=puser) == Decimal("4500.00")
        ret.refresh_from_db()
        assert ret.hours_used == 0  # reset for new cycle


class TestBillingCycle:
    def test_run_billing_cycle_bills_due(self):
        from apps.billing import engine
        from apps.billing.models import Retainer, Subscription
        from tests.factories import UserFactory

        Subscription.objects.create(
            user=UserFactory(), amount=Decimal("29"), next_bill_at=date.today() - timedelta(days=1)
        )
        provider, _ = _provider()
        Retainer.objects.create(
            provider=provider,
            client_user=UserFactory(),
            monthly_amount=Decimal("2000"),
            next_bill_at=date.today(),
        )
        result = engine.run_billing_cycle()
        assert result["charged"] == 2


class TestCompensation:
    def test_issue_compensation_creates_credit(self):
        from apps.billing import engine
        from apps.finance.models import Credit
        from tests.factories import UserFactory

        user = UserFactory()
        comp = engine.issue_compensation(user, amount=Decimal("250"), reason="SLA breach")
        assert comp.kind == "credit"
        assert Credit.objects.filter(user=user, reference=comp.reference).exists()
