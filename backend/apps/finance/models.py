"""
Finance & Commerce domain (blueprint Domain 8, spec 09).

Design principles:
- Money is Decimal internally; never float. Serialized as {amount, currency} or formatted
  strings for presentation projections (FinanceOverview/FinanceRow).
- The **ledger is the source of truth** (double-entry: every transaction balances to zero).
  Wallet balances and finance projections are derived from ledger entries.
- Payments are provider-abstracted: a PaymentIntent records the abstract intent; a concrete
  gateway (deterministic mock in M5, Stripe/etc. later) settles it behind a stable interface.
- Quotes/contracts/orders are immutable financial artifacts once accepted.
"""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel

ZERO = Decimal("0.00")


# ── Fee configuration ─────────────────────────────────────────────────────────
class FeeSchedule(BaseModel):
    """Platform fee + tax configuration (versioned; the active one is used for quotes)."""

    name = models.CharField(max_length=120, default="default")
    platform_fee_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("10.00"))
    payment_processing_pct = models.DecimalField(max_digits=5, decimal_places=2,
                                                 default=Decimal("2.90"))
    tax_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    rush_surcharge_pct = models.DecimalField(max_digits=5, decimal_places=2,
                                             default=Decimal("15.00"))
    currency = models.CharField(max_length=3, default="USD")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "finance_fee_schedule"
        ordering = ["-created_at"]

    @classmethod
    def active(cls) -> "FeeSchedule":
        fs = cls.objects.filter(is_active=True).order_by("-created_at").first()
        if fs:
            return fs
        return cls(name="default")  # unsaved sensible default


# ── Ledger (double-entry) ─────────────────────────────────────────────────────
class AccountType(models.TextChoices):
    ASSET = "asset", "Asset"
    LIABILITY = "liability", "Liability"
    REVENUE = "revenue", "Revenue"
    EXPENSE = "expense", "Expense"
    EQUITY = "equity", "Equity"


class LedgerAccount(BaseModel):
    """A ledger account. Owner-scoped (user/org) or platform-level (owner null)."""

    owner_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                   null=True, blank=True, related_name="ledger_accounts")
    owner_organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE,
                                           null=True, blank=True, related_name="ledger_accounts")
    code = models.CharField(max_length=64)                # e.g. wallet, escrow, platform_revenue
    type = models.CharField(max_length=12, choices=AccountType.choices)
    currency = models.CharField(max_length=3, default="USD")

    class Meta:
        db_table = "finance_ledger_account"
        indexes = [models.Index(fields=["code", "owner_user"]),
                   models.Index(fields=["code", "owner_organization"])]

    def balance(self) -> Decimal:
        agg = self.entries.aggregate(d=models.Sum("debit"), c=models.Sum("credit"))
        debit = agg["d"] or ZERO
        credit = agg["c"] or ZERO
        # Assets/expenses are debit-normal; liabilities/revenue/equity are credit-normal.
        if self.type in (AccountType.ASSET, AccountType.EXPENSE):
            return debit - credit
        return credit - debit


class LedgerTransaction(BaseModel):
    """A balanced set of entries (sum of debits == sum of credits)."""

    reference = models.CharField(max_length=64, db_index=True)
    memo = models.CharField(max_length=255, blank=True, default="")
    kind = models.CharField(max_length=32, default="generic")  # payment|escrow|payout|fee|refund|credit

    class Meta:
        db_table = "finance_ledger_transaction"
        ordering = ["-created_at"]


class LedgerEntry(BaseModel):
    transaction = models.ForeignKey(LedgerTransaction, on_delete=models.CASCADE,
                                    related_name="entries")
    account = models.ForeignKey(LedgerAccount, on_delete=models.PROTECT, related_name="entries")
    debit = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    credit = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)

    class Meta:
        db_table = "finance_ledger_entry"


# ── Wallet ─────────────────────────────────────────────────────────────────────
class Wallet(BaseModel):
    owner_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                   null=True, blank=True, related_name="wallets")
    owner_organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE,
                                           null=True, blank=True, related_name="wallets")
    currency = models.CharField(max_length=3, default="USD")
    available_amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    pending_amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    credits_amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)

    class Meta:
        db_table = "finance_wallet"


# ── Quote / Contract / Order ────────────────────────────────────────────────
class Quote(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                             blank=True, related_name="quotes")
    currency = models.CharField(max_length=3, default="USD")
    lines = models.JSONField(default=list)                 # [QuoteLine]
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    platform_fee = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    taxes = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    weeks = models.PositiveIntegerField(default=0)
    team_size = models.PositiveIntegerField(default=1)
    note = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "finance_quote"
        ordering = ["-created_at"]


class Contract(BaseModel):
    quote = models.ForeignKey(Quote, on_delete=models.SET_NULL, null=True, blank=True,
                              related_name="contracts")
    reference = models.CharField(max_length=64, db_index=True)
    provider_name = models.CharField(max_length=200)
    engagement = models.CharField(max_length=200)
    scope = models.JSONField(default=list)
    deliverables = models.JSONField(default=list)
    timeline = models.CharField(max_length=120, blank=True, default="")
    milestones = models.JSONField(default=list)            # [{name,amount,due,acceptance}]
    payment = models.CharField(max_length=255, blank=True, default="")
    ip = models.CharField(max_length=255, blank=True, default="")
    confidentiality = models.CharField(max_length=255, blank=True, default="")
    cancellation = models.CharField(max_length=255, blank=True, default="")
    acceptance = models.CharField(max_length=255, blank=True, default="")
    change_policy = models.CharField(max_length=255, blank=True, default="")
    currency = models.CharField(max_length=3, default="USD")
    total = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    status = models.CharField(max_length=16, default="draft")

    class Meta:
        db_table = "finance_contract"
        ordering = ["-created_at"]


class OrderStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    FUNDED = "funded", "Funded"
    RELEASED = "released", "Released"
    REFUNDED = "refunded", "Refunded"
    CANCELLED = "cancelled", "Cancelled"


class Order(BaseModel):
    """Checkout / order: the funded engagement. Escrow-backed by ledger."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                             blank=True, related_name="orders")
    contract = models.ForeignKey(Contract, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="orders")
    quote = models.ForeignKey(Quote, on_delete=models.SET_NULL, null=True, blank=True,
                              related_name="orders")
    provider_name = models.CharField(max_length=200)
    engagement = models.CharField(max_length=200)
    scope_summary = models.CharField(max_length=500, blank=True, default="")
    milestones = models.JSONField(default=list)
    currency = models.CharField(max_length=3, default="USD")
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    platform_fee = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    taxes = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    status = models.CharField(max_length=12, choices=OrderStatus.choices,
                              default=OrderStatus.PENDING)
    project_id = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = "finance_order"
        ordering = ["-created_at"]


# ── Payment abstraction ─────────────────────────────────────────────────────
class PaymentStatus(models.TextChoices):
    REQUIRES_PAYMENT = "requires_payment", "Requires payment"
    PROCESSING = "processing", "Processing"
    SUCCEEDED = "succeeded", "Succeeded"
    FAILED = "failed", "Failed"
    REFUNDED = "refunded", "Refunded"


class PaymentIntent(BaseModel):
    """Provider-abstracted payment. A gateway settles it behind a stable interface."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payment_intents",
                              null=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                             blank=True, related_name="payment_intents")
    reference = models.CharField(max_length=64, db_index=True)
    gateway = models.CharField(max_length=32, default="mock")
    method = models.CharField(max_length=64, default="card")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    status = models.CharField(max_length=20, choices=PaymentStatus.choices,
                              default=PaymentStatus.REQUIRES_PAYMENT)
    gateway_ref = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        db_table = "finance_payment_intent"
        ordering = ["-created_at"]


class Payout(BaseModel):
    provider_name = models.CharField(max_length=200)
    reference = models.CharField(max_length=64, db_index=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    method = models.CharField(max_length=64, default="bank")
    status = models.CharField(max_length=20, default="scheduled")

    class Meta:
        db_table = "finance_payout"
        ordering = ["-created_at"]


class Invoice(BaseModel):
    number = models.CharField(max_length=64, db_index=True)
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True,
                              related_name="invoices")
    client = models.CharField(max_length=200, blank=True, default="")
    project = models.CharField(max_length=200, blank=True, default="")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    issued_at = models.DateField(null=True, blank=True)
    due_at = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, default="draft")  # draft|sent|paid|overdue

    class Meta:
        db_table = "finance_invoice"
        ordering = ["-created_at"]


class Refund(BaseModel):
    payment_intent = models.ForeignKey(PaymentIntent, on_delete=models.SET_NULL, null=True,
                                       blank=True, related_name="refunds")
    reference = models.CharField(max_length=64, db_index=True)
    counterparty = models.CharField(max_length=200, blank=True, default="")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    reason = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=20, default="processing")

    class Meta:
        db_table = "finance_refund"
        ordering = ["-created_at"]


class Credit(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             null=True, blank=True, related_name="credits")
    reference = models.CharField(max_length=64, db_index=True)
    description = models.CharField(max_length=255, blank=True, default="")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    status = models.CharField(max_length=20, default="available")  # available|used

    class Meta:
        db_table = "finance_credit"
        ordering = ["-created_at"]
