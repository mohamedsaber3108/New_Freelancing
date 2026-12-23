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
from django_fsm import FSMField, FSMModelMixin, transition

from apps.core.models import BaseModel

ZERO = Decimal("0.00")


def base_currency() -> str:
    """
    Default/reporting currency for NEW money fields. Reads settings.BASE_CURRENCY (EGP by default).
    Using a callable (not the literal "USD") means the base currency is configured in one place
    and new rows pick it up — WITHOUT rewriting historical transaction currencies.
    """
    return getattr(settings, "BASE_CURRENCY", "EGP")


# ── Fee configuration ─────────────────────────────────────────────────────────
class FeeSchedule(BaseModel):
    """Platform fee + tax configuration (versioned; the active one is used for quotes)."""

    name = models.CharField(max_length=120, default="default")
    platform_fee_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("10.00"))
    payment_processing_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("2.90")
    )
    tax_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    rush_surcharge_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("15.00")
    )
    # Marketplace rules the owner can edit in admin (design: "Config defaults").
    auto_release_days = models.PositiveIntegerField(default=7)
    warranty_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    warranty_days = models.PositiveIntegerField(default=14)
    payout_min_amount = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("500.00")
    )
    # Fee on payment links for clients outside the platform. Default 0% (spec 06 req 8.2).
    payment_link_fee_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0.00")
    )
    note = models.CharField(max_length=255, blank=True, default="")
    currency = models.CharField(max_length=3, default=base_currency)
    is_active = models.BooleanField(default=True)
    # "" is the default schedule. "individual" and "business" rows carry the fee for a buyer on
    # that plan (spec 06 req 4: Individual 5%, Business 3%). A plan row only supplies its own
    # `platform_fee_pct`; every other rule still comes from the default row.
    plan = models.CharField(max_length=16, blank=True, default="", db_index=True)

    class Meta:
        db_table = "finance_fee_schedule"
        ordering = ["-created_at"]

    @classmethod
    def active(cls, plan: str = "") -> "FeeSchedule":
        fs = cls.objects.filter(is_active=True, plan=plan).order_by("-created_at").first()
        if fs:
            return fs
        if plan:
            return cls.active()
        return cls(name="default")  # unsaved sensible default

    @classmethod
    def for_user(cls, user) -> "FeeSchedule":
        """The default schedule with the platform fee of the buyer's plan."""
        base = cls.active()
        row = cls.objects.filter(
            is_active=True, plan=plan_for(user)
        ).order_by("-created_at").first()  # fmt: skip
        if row is None:
            return base
        base.platform_fee_pct = row.platform_fee_pct
        return base


_BUSINESS_ROLES = ("business_owner", "business_member", "enterprise_admin")


def plan_for(user) -> str:
    """The buyer's plan: `business` for business and enterprise accounts, else `individual`.
    Anonymous visitors see the individual price."""
    role = getattr(user, "role", "") if getattr(user, "is_authenticated", False) else ""
    return "business" if role in _BUSINESS_ROLES else "individual"


# ── Ledger (double-entry) ─────────────────────────────────────────────────────
class AccountType(models.TextChoices):
    ASSET = "asset", "Asset"
    LIABILITY = "liability", "Liability"
    REVENUE = "revenue", "Revenue"
    EXPENSE = "expense", "Expense"
    EQUITY = "equity", "Equity"


class LedgerAccount(BaseModel):
    """A ledger account. Owner-scoped (user/org) or platform-level (owner null)."""

    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="ledger_accounts",
    )
    owner_organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="ledger_accounts",
    )
    code = models.CharField(max_length=64)  # e.g. wallet, escrow, platform_revenue
    type = models.CharField(max_length=12, choices=AccountType.choices)
    currency = models.CharField(max_length=3, default=base_currency)

    class Meta:
        db_table = "finance_ledger_account"
        indexes = [
            models.Index(fields=["code", "owner_user"]),
            models.Index(fields=["code", "owner_organization"]),
        ]
        # One account per (code, owner). NULL owners compare as distinct in SQL, so a plain
        # unique constraint on the three columns would not stop two platform accounts. One
        # conditional constraint per owner shape closes that.
        constraints = [
            models.UniqueConstraint(
                fields=["code"],
                condition=models.Q(owner_user__isnull=True, owner_organization__isnull=True),
                name="uniq_ledger_acct_platform",
            ),
            models.UniqueConstraint(
                fields=["code", "owner_user"],
                condition=models.Q(owner_user__isnull=False, owner_organization__isnull=True),
                name="uniq_ledger_acct_user",
            ),
            models.UniqueConstraint(
                fields=["code", "owner_organization"],
                condition=models.Q(owner_user__isnull=True, owner_organization__isnull=False),
                name="uniq_ledger_acct_org",
            ),
            models.UniqueConstraint(
                fields=["code", "owner_user", "owner_organization"],
                condition=models.Q(owner_user__isnull=False, owner_organization__isnull=False),
                name="uniq_ledger_acct_user_org",
            ),
        ]

    def balance(self) -> Decimal:
        agg = self.entries.aggregate(d=models.Sum("debit"), c=models.Sum("credit"))
        debit = agg["d"] or ZERO
        credit = agg["c"] or ZERO
        # Assets/expenses are debit-normal; liabilities/revenue/equity are credit-normal.
        if self.type in (AccountType.ASSET, AccountType.EXPENSE):
            return debit - credit
        return credit - debit


class LedgerImmutable(Exception):
    """Ledger rows are append-only. Correct a mistake with a new, reversing transaction."""


class _ImmutableQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise LedgerImmutable("Ledger rows cannot be updated.")

    def delete(self):
        raise LedgerImmutable("Ledger rows cannot be deleted.")


class _ImmutableMixin:
    """App-level guard. A PostgreSQL trigger (finance 0009) enforces the same rule in the DB."""

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise LedgerImmutable("Ledger rows cannot be updated.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise LedgerImmutable("Ledger rows cannot be deleted.")


class LedgerTransaction(_ImmutableMixin, BaseModel):
    """A balanced set of entries (sum of debits == sum of credits)."""

    objects = _ImmutableQuerySet.as_manager()

    reference = models.CharField(max_length=64, db_index=True)
    memo = models.CharField(max_length=255, blank=True, default="")
    kind = models.CharField(
        max_length=32, default="generic"
    )  # payment|escrow|payout|fee|refund|credit

    class Meta:
        db_table = "finance_ledger_transaction"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["kind", "reference"], name="uniq_ledger_kind_ref"),
        ]


class LedgerEntry(_ImmutableMixin, BaseModel):
    objects = _ImmutableQuerySet.as_manager()

    transaction = models.ForeignKey(
        LedgerTransaction, on_delete=models.CASCADE, related_name="entries"
    )
    account = models.ForeignKey(LedgerAccount, on_delete=models.PROTECT, related_name="entries")
    debit = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    credit = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)

    class Meta:
        db_table = "finance_ledger_entry"


# ── Wallet ─────────────────────────────────────────────────────────────────────
class Wallet(BaseModel):
    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="wallets",
    )
    owner_organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="wallets",
    )
    currency = models.CharField(max_length=3, default=base_currency)
    available_amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    pending_amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    credits_amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)

    class Meta:
        db_table = "finance_wallet"


# ── Quote / Contract / Order ────────────────────────────────────────────────
class Quote(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quotes",
    )
    currency = models.CharField(max_length=3, default=base_currency)
    lines = models.JSONField(default=list)  # [QuoteLine]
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
    quote = models.ForeignKey(
        Quote, on_delete=models.SET_NULL, null=True, blank=True, related_name="contracts"
    )
    reference = models.CharField(max_length=64, db_index=True)
    provider_name = models.CharField(max_length=200)
    engagement = models.CharField(max_length=200)
    scope = models.JSONField(default=list)
    deliverables = models.JSONField(default=list)
    timeline = models.CharField(max_length=120, blank=True, default="")
    milestones = models.JSONField(default=list)  # [{name,amount,due,acceptance}]
    payment = models.CharField(max_length=255, blank=True, default="")
    ip = models.CharField(max_length=255, blank=True, default="")
    confidentiality = models.CharField(max_length=255, blank=True, default="")
    cancellation = models.CharField(max_length=255, blank=True, default="")
    acceptance = models.CharField(max_length=255, blank=True, default="")
    change_policy = models.CharField(max_length=255, blank=True, default="")
    currency = models.CharField(max_length=3, default=base_currency)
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


class Order(FSMModelMixin, BaseModel):
    """Checkout / order: the funded engagement. Escrow-backed by ledger.

    `status` is a state machine (django-fsm-2, protected): change it only through the transition
    methods. Funding goes through `commerce.settle_intent`.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    contract = models.ForeignKey(
        Contract, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders"
    )
    quote = models.ForeignKey(
        Quote, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders"
    )
    provider_name = models.CharField(max_length=200)
    engagement = models.CharField(max_length=200)
    scope_summary = models.CharField(max_length=500, blank=True, default="")
    milestones = models.JSONField(default=list)
    currency = models.CharField(max_length=3, default=base_currency)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    platform_fee = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    taxes = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    status = FSMField(
        max_length=12,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING,
        protected=True,
    )
    project_id = models.CharField(max_length=64, blank=True, default="")
    # full: one payment funds every milestone (the earlier behaviour).
    # per_milestone: the client funds milestones one at a time.
    funding_mode = models.CharField(max_length=16, default="full")

    class Meta:
        db_table = "finance_order"
        ordering = ["-created_at"]

    @transition(field=status, source=OrderStatus.PENDING, target=OrderStatus.FUNDED)
    def fund(self):
        pass

    @transition(field=status, source=OrderStatus.FUNDED, target=OrderStatus.RELEASED)
    def release(self):
        pass

    @transition(field=status, source=OrderStatus.FUNDED, target=OrderStatus.REFUNDED)
    def refund(self):
        pass

    @transition(field=status, source=OrderStatus.PENDING, target=OrderStatus.CANCELLED)
    def cancel(self):
        pass


# ── Payment abstraction ─────────────────────────────────────────────────────
class PaymentStatus(models.TextChoices):
    REQUIRES_PAYMENT = "requires_payment", "Requires payment"
    PROCESSING = "processing", "Processing"
    SUCCEEDED = "succeeded", "Succeeded"
    FAILED = "failed", "Failed"
    REFUNDED = "refunded", "Refunded"
    # Provider event disagrees with our record (amount/currency). A human decides; never settles.
    NEEDS_REVIEW = "needs_review", "Needs review"


# An order may have at most one intent in these states at a time.
OPEN_INTENT_STATUSES = ("processing", "requires_payment", "needs_review")


class PaymentIntent(FSMModelMixin, BaseModel):
    """Provider-abstracted payment. A gateway settles it behind a stable interface.

    `status` is a state machine (django-fsm-2, protected). `settle_intent` is the only place an
    order or milestone becomes funded.
    """

    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="payment_intents", null=True, blank=True
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payment_intents",
    )
    reference = models.CharField(max_length=64, db_index=True)
    gateway = models.CharField(max_length=32, default="mock")
    method = models.CharField(max_length=64, default="card")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default=base_currency)
    status = FSMField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.REQUIRES_PAYMENT,
        protected=True,
    )
    gateway_ref = models.CharField(max_length=120, blank=True, default="")
    # Set when the intent funds one milestone (not the whole order). No FK: engagement already
    # depends on finance, so a FK here would be a migration cycle.
    milestone_uuid = models.UUIDField(null=True, blank=True, db_index=True)
    payment_link = models.ForeignKey(
        "finance.PaymentLink",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payment_intents",
    )
    # Reference of the consultation booking this intent pays (spec 11 task 5). A plain string:
    # buying already depends on finance, so a FK would be a migration cycle.
    consultation_ref = models.CharField(max_length=32, blank=True, default="", db_index=True)
    # Provider fields we need later: client_secret for the checkout, transaction id for
    # refund/void. Never card data.
    provider_data = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "finance_payment_intent"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["order"],
                condition=models.Q(status__in=OPEN_INTENT_STATUSES),
                name="uniq_open_intent_per_order",
            ),
            models.UniqueConstraint(
                fields=["milestone_uuid"],
                condition=models.Q(status__in=OPEN_INTENT_STATUSES),
                name="uniq_open_intent_per_milestone",
            ),
        ]

    _OPEN = [PaymentStatus.REQUIRES_PAYMENT, PaymentStatus.PROCESSING]

    @transition(
        field=status, source=PaymentStatus.REQUIRES_PAYMENT, target=PaymentStatus.PROCESSING
    )
    def mark_processing(self):
        pass

    @transition(field=status, source=_OPEN, target=PaymentStatus.SUCCEEDED)
    def succeed(self):
        pass

    @transition(field=status, source=_OPEN, target=PaymentStatus.FAILED)
    def fail(self):
        pass

    @transition(
        field=status, source=[*_OPEN, PaymentStatus.SUCCEEDED], target=PaymentStatus.NEEDS_REVIEW
    )
    def flag_review(self):
        pass

    @transition(field=status, source=PaymentStatus.SUCCEEDED, target=PaymentStatus.REFUNDED)
    def refund(self):
        pass


class Payout(BaseModel):
    provider_name = models.CharField(max_length=200)
    reference = models.CharField(max_length=64, db_index=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default=base_currency)
    method = models.CharField(max_length=64, default="bank")
    status = models.CharField(max_length=20, default="scheduled")

    class Meta:
        db_table = "finance_payout"
        ordering = ["-created_at"]


class Invoice(BaseModel):
    number = models.CharField(max_length=64, db_index=True)
    order = models.ForeignKey(
        Order, on_delete=models.SET_NULL, null=True, blank=True, related_name="invoices"
    )
    client = models.CharField(max_length=200, blank=True, default="")
    project = models.CharField(max_length=200, blank=True, default="")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default=base_currency)
    issued_at = models.DateField(null=True, blank=True)
    due_at = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, default="draft")  # draft|sent|paid|overdue
    # Platform-fee invoices (spec 06 task 10). `order` invoices keep the earlier shape.
    kind = models.CharField(max_length=16, default="order")  # order|platform_fee|payment_link
    recipient_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices_received",
    )
    milestone_uuid = models.UUIDField(null=True, blank=True)
    entity = models.CharField(max_length=24, default="usam")
    sequence = models.PositiveIntegerField(null=True, blank=True)
    lines = models.JSONField(default=list, blank=True)
    # An invoice a freelancer wrote for a client who is not on the platform (spec 10 task 9).
    # It is paid through this payment link.
    payment_link = models.ForeignKey(
        "PaymentLink", on_delete=models.SET_NULL, null=True, blank=True, related_name="invoices"
    )

    class Meta:
        db_table = "finance_invoice"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["entity", "sequence"],
                condition=models.Q(sequence__isnull=False),
                name="uniq_invoice_sequence_per_entity",
            ),
            models.UniqueConstraint(
                fields=["kind", "milestone_uuid", "recipient_user"],
                condition=models.Q(milestone_uuid__isnull=False),
                name="uniq_invoice_per_milestone_party",
            ),
        ]


class InvoiceSequence(BaseModel):
    """Gap-free invoice counter per issuing entity and year. Lock the row to take a number."""

    entity = models.CharField(max_length=24)
    year = models.PositiveIntegerField()
    last_number = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "finance_invoice_sequence"
        constraints = [
            models.UniqueConstraint(fields=["entity", "year"], name="uniq_invoice_seq_entity_year")
        ]


class PaymentLinkStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    PAID = "paid", "Paid"
    CANCELLED = "cancelled", "Cancelled"
    EXPIRED = "expired", "Expired"


class PaymentLink(BaseModel):
    """A payment request from a provider to a client who has no account (spec 06 req 8).

    The amount and currency are fixed by the provider when the link is made. The payer cannot
    change them. One link is paid once.
    """

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payment_links"
    )
    token = models.CharField(max_length=64, unique=True)
    title = models.CharField(max_length=200)
    description = models.CharField(max_length=500, blank=True, default="")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default=base_currency)
    client_email = models.EmailField(blank=True, default="")
    fee_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(
        max_length=12, choices=PaymentLinkStatus.choices, default=PaymentLinkStatus.ACTIVE
    )
    expires_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "finance_payment_link"
        ordering = ["-created_at"]


class Refund(BaseModel):
    payment_intent = models.ForeignKey(
        PaymentIntent, on_delete=models.SET_NULL, null=True, blank=True, related_name="refunds"
    )
    reference = models.CharField(max_length=64, db_index=True)
    counterparty = models.CharField(max_length=200, blank=True, default="")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default=base_currency)
    reason = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=20, default="processing")

    class Meta:
        db_table = "finance_refund"
        ordering = ["-created_at"]


class Credit(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="credits",
    )
    reference = models.CharField(max_length=64, db_index=True)
    description = models.CharField(max_length=255, blank=True, default="")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default=base_currency)
    status = models.CharField(max_length=20, default="available")  # available|used

    class Meta:
        db_table = "finance_credit"
        ordering = ["-created_at"]


# ══════════════════════════════════════════════════════════════════════════════
# Financial governance (spec §28–30, §25–26): refund-policy engine, refund workflow,
# chargebacks, FX, payment-provider configuration. INTERNAL domain capabilities — fully
# implemented. External provider calls (Stripe/Paymob/bank/FX feed) are gated by configuration.
# These reuse the existing double-entry ledger (apps.finance.ledger) for all money movement;
# they do NOT introduce a parallel balance system.
# ══════════════════════════════════════════════════════════════════════════════


class RefundPolicy(BaseModel):
    """A named refund/cancellation policy that applies to an engagement type (spec §28)."""

    ENGAGEMENT_TYPES = [
        ("service", "Service"),
        ("project", "Project"),
        ("milestone", "Milestone"),
        ("consultation", "Consultation"),
        ("solution", "Solution"),
        ("managed_outcome", "Managed outcome"),
        ("retainer", "Retainer"),
        ("subscription", "Subscription"),
        ("custom_project", "Custom project"),
    ]
    code = models.CharField(max_length=64, unique=True)
    engagement_type = models.CharField(max_length=24, choices=ENGAGEMENT_TYPES)
    description = models.TextField(blank=True, default="")
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "finance_refund_policy"
        ordering = ["engagement_type", "code"]

    def current_version(self):
        return self.versions.filter(status="published").order_by("-published_at").first()


class RefundPolicyVersion(BaseModel):
    """
    Immutable published version of a refund policy (spec §20/§42-43 analogue for finance).
    `rules` encodes the decision table (state → outcome). Historical engagements are evaluated
    against the version stored at purchase time, never today's version.
    """

    STATUS = [("draft", "Draft"), ("published", "Published"), ("superseded", "Superseded")]
    policy = models.ForeignKey(RefundPolicy, on_delete=models.CASCADE, related_name="versions")
    semantic_version = models.CharField(max_length=32)
    status = models.CharField(max_length=16, choices=STATUS, default="draft", db_index=True)
    rules = models.JSONField(default=dict)  # {project_state: {outcome, pct}}
    change_summary = models.TextField(blank=True, default="")
    content_hash = models.CharField(max_length=64, blank=True, default="")
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "finance_refund_policy_version"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["policy", "semantic_version"], name="uq_refund_policy_version"
            ),
        ]


class RefundCase(FSMModelMixin, BaseModel):
    """
    A refund request + its lifecycle (spec §29). Named RefundCase to avoid colliding with the
    pre-existing flat `Refund` record; this is the authoritative workflow entity.
    """

    STATUS = [
        ("requested", "Requested"),
        ("under_review", "Under review"),
        ("approved", "Approved"),
        ("partial", "Partial"),
        ("waiting_provider", "Waiting provider"),
        ("processing", "Processing"),
        ("refunded", "Refunded"),
        ("failed", "Failed"),
        ("rejected", "Rejected"),
        ("cancelled", "Cancelled"),
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="refund_cases"
    )
    order_reference = models.CharField(max_length=64, db_index=True, blank=True, default="")
    engagement_type = models.CharField(max_length=24, default="service")
    amount_requested = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    amount_approved = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default=base_currency)
    # The policy version applicable at purchase/engagement time (spec §20/§43).
    policy_version = models.ForeignKey(
        RefundPolicyVersion,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="refund_cases",
    )
    # Moves through the transition methods below (protected: no direct assignment).
    status = FSMField(
        max_length=20, choices=STATUS, default="requested", db_index=True, protected=True
    )
    idempotency_key = models.CharField(max_length=200, blank=True, default="", db_index=True)
    reason = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "finance_refund_case"
        ordering = ["-created_at"]

    @transition(field=status, source="requested", target="under_review")
    def review(self):
        pass

    @transition(field=status, source=["requested", "under_review"], target="approved")
    def approve(self):
        pass

    @transition(field=status, source=["requested", "under_review"], target="partial")
    def approve_partial(self):
        pass

    @transition(field=status, source=["requested", "under_review"], target="rejected")
    def reject(self):
        pass

    @transition(field=status, source=["requested", "under_review"], target="cancelled")
    def cancel(self):
        pass

    @transition(
        field=status, source=["approved", "partial", "waiting_provider"], target="processing"
    )
    def start_processing(self):
        pass

    @transition(
        field=status, source=["approved", "partial", "processing"], target="waiting_provider"
    )
    def wait_for_provider(self):
        pass

    @transition(
        field=status,
        source=["approved", "partial", "processing", "waiting_provider"],
        target="refunded",
    )
    def mark_refunded(self):
        pass

    @transition(field=status, source=["processing", "waiting_provider"], target="failed")
    def mark_failed(self):
        pass


class RefundDecision(BaseModel):
    """The outcome of evaluating a RefundCase against its policy version (spec §12/§28)."""

    OUTCOMES = [
        ("full_refund", "Full refund"),
        ("partial_refund", "Partial refund"),
        ("credit", "Credit"),
        ("no_refund", "No refund"),
        ("provider_compensation", "Provider compensation"),
        ("platform_compensation", "Platform compensation"),
    ]
    refund_case = models.ForeignKey(RefundCase, on_delete=models.CASCADE, related_name="decisions")
    outcome = models.CharField(max_length=24, choices=OUTCOMES)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    rationale = models.TextField(blank=True, default="")
    decided_by = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        db_table = "finance_refund_decision"
        ordering = ["-created_at"]


class RefundAttempt(BaseModel):
    """An attempt to execute a refund through a provider adapter (spec §21/§29)."""

    STATUS = [
        ("pending", "Pending"),
        ("waiting_provider", "Waiting provider"),
        ("succeeded", "Succeeded"),
        ("failed", "Failed"),
    ]
    refund_case = models.ForeignKey(RefundCase, on_delete=models.CASCADE, related_name="attempts")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default=base_currency)
    provider = models.CharField(max_length=32, default="mock")
    provider_reference = models.CharField(max_length=120, blank=True, default="")
    ledger_transaction_ref = models.CharField(max_length=64, blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS, default="pending")
    error = models.TextField(blank=True, default="")

    class Meta:
        db_table = "finance_refund_attempt"
        ordering = ["-created_at"]


class Chargeback(BaseModel):
    """Payment-processor chargeback — SEPARATE from a project/marketplace dispute (spec §30/§34)."""

    STATUS = [
        ("received", "Received"),
        ("evidence_required", "Evidence required"),
        ("responded", "Responded"),
        ("won", "Won"),
        ("lost", "Lost"),
        ("reversed", "Reversed"),
        ("closed", "Closed"),
    ]
    payment_reference = models.CharField(max_length=64, db_index=True, blank=True, default="")
    order_reference = models.CharField(max_length=64, db_index=True, blank=True, default="")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default=base_currency)
    reason_code = models.CharField(max_length=64, blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS, default="received", db_index=True)
    provider = models.CharField(max_length=32, default="mock")
    provider_reference = models.CharField(max_length=120, blank=True, default="")
    ledger_transaction_ref = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = "finance_chargeback"
        ordering = ["-created_at"]


class ChargebackEvidence(BaseModel):
    chargeback = models.ForeignKey(Chargeback, on_delete=models.CASCADE, related_name="evidence")
    label = models.CharField(max_length=120)
    reference = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "finance_chargeback_evidence"
        ordering = ["-created_at"]


class ChargebackEvent(BaseModel):
    chargeback = models.ForeignKey(Chargeback, on_delete=models.CASCADE, related_name="events")
    from_status = models.CharField(max_length=20, blank=True, default="")
    to_status = models.CharField(max_length=20)
    note = models.CharField(max_length=255, blank=True, default="")
    actor = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        db_table = "finance_chargeback_event"
        ordering = ["created_at"]


# ── FX foundations (spec §26) ───────────────────────────────────────────────
class ExchangeRate(BaseModel):
    """A stored FX rate. No live feed is assumed; rates are entered/configured or test-seeded."""

    base_currency_code = models.CharField(max_length=3)
    quote_currency_code = models.CharField(max_length=3)
    rate = models.DecimalField(max_digits=18, decimal_places=8)
    provider = models.CharField(max_length=32, default="manual")
    provider_reference = models.CharField(max_length=120, blank=True, default="")
    as_of = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "finance_exchange_rate"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["base_currency_code", "quote_currency_code"])]


class FXQuote(BaseModel):
    """A short-lived conversion quote (spec §24-26). Expires; never silently reused."""

    source_currency = models.CharField(max_length=3)
    destination_currency = models.CharField(max_length=3)
    rate = models.DecimalField(max_digits=18, decimal_places=8)
    fee_pct = models.DecimalField(max_digits=5, decimal_places=2, default=ZERO)
    provider = models.CharField(max_length=32, default="manual")
    provider_reference = models.CharField(max_length=120, blank=True, default="")
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "finance_fx_quote"
        ordering = ["-created_at"]


class Conversion(BaseModel):
    """A realized currency conversion. Preserves BOTH source and destination amounts (spec §24)."""

    quote = models.ForeignKey(
        FXQuote, null=True, blank=True, on_delete=models.SET_NULL, related_name="conversions"
    )
    source_amount = models.DecimalField(max_digits=18, decimal_places=2)
    source_currency = models.CharField(max_length=3)
    destination_amount = models.DecimalField(max_digits=18, decimal_places=2)
    destination_currency = models.CharField(max_length=3)
    rate = models.DecimalField(max_digits=18, decimal_places=8)
    base_reporting_amount = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )

    class Meta:
        db_table = "finance_conversion"
        ordering = ["-created_at"]


# ── Payment provider configuration (spec §16-17, §21, §27) ───────────────────
class PaymentProviderConfig(BaseModel):
    """
    Configuration record for a payment provider adapter. The ADAPTER CONTRACT is implemented in
    code (apps.finance.gateways); this row records which provider is configured and whether its
    secrets are present. Secrets themselves live in env/secret storage — NEVER in this row.
    """

    PROVIDERS = [
        ("mock", "Mock"),
        ("stripe", "Stripe"),
        ("paymob", "Paymob"),
        ("mpgs", "MPGS (Bank of Alexandria)"),
        ("bank", "Bank"),
    ]
    STATUS = [
        ("configured", "Configured"),
        ("not_configured", "Not configured"),
        ("suspended", "Suspended"),
    ]
    provider = models.CharField(max_length=24, choices=PROVIDERS, unique=True)
    display_name = models.CharField(max_length=120, blank=True, default="")
    is_active = models.BooleanField(default=False)
    # True only when the required secret(s) are present in the environment (never stored here).
    credentials_present = models.BooleanField(default=False)
    webhook_configured = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS, default="not_configured")
    supported_currencies = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "finance_payment_provider_config"
        ordering = ["provider"]


class PaymentWebhookEvent(BaseModel):
    """
    Idempotent store of inbound provider webhook events (spec §19/§28). `event_id` is unique per
    provider so a replayed webhook does not move money twice. Signature verification happens in
    the gateway adapter before a row is trusted.
    """

    provider = models.CharField(max_length=24, default="mock")
    event_id = models.CharField(max_length=200, db_index=True)
    event_type = models.CharField(max_length=120, blank=True, default="")
    signature_verified = models.BooleanField(default=False)
    amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, blank=True, default="")
    payload = models.JSONField(default=dict, blank=True)
    processed = models.BooleanField(default=False)

    class Meta:
        db_table = "finance_payment_webhook_event"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "event_id"], name="uq_webhook_provider_event"
            ),
        ]


# ── Reconciliation foundation (spec §28-29) ──────────────────────────────────
class ReconciliationRun(BaseModel):
    """A reconciliation pass comparing internal payments, ledger, and provider transactions."""

    STATUS = [("running", "Running"), ("completed", "Completed"), ("failed", "Failed")]
    provider = models.CharField(max_length=32, default="mock")
    status = models.CharField(max_length=16, choices=STATUS, default="running")
    items_checked = models.PositiveIntegerField(default=0)
    mismatches_found = models.PositiveIntegerField(default=0)
    note = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "finance_reconciliation_run"
        ordering = ["-created_at"]


class ReconciliationItem(BaseModel):
    """One compared record within a run."""

    run = models.ForeignKey(ReconciliationRun, on_delete=models.CASCADE, related_name="items")
    payment_reference = models.CharField(max_length=64, blank=True, default="")
    provider_reference = models.CharField(max_length=120, blank=True, default="")
    internal_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    provider_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    matched = models.BooleanField(default=True)

    class Meta:
        db_table = "finance_reconciliation_item"
        ordering = ["-created_at"]


class ReconciliationMismatch(BaseModel):
    """An investigation item for a mismatch. The ledger is NEVER auto-corrected (spec §28)."""

    TYPES = [
        ("missing_internal", "Missing internal"),
        ("missing_provider", "Missing provider"),
        ("amount_mismatch", "Amount mismatch"),
        ("currency_mismatch", "Currency mismatch"),
        ("status_mismatch", "Status mismatch"),
        ("duplicate_provider", "Duplicate provider"),
        ("duplicate_internal", "Duplicate internal"),
    ]
    STATUS = [("open", "Open"), ("investigating", "Investigating"), ("resolved", "Resolved")]
    run = models.ForeignKey(ReconciliationRun, on_delete=models.CASCADE, related_name="mismatches")
    mismatch_type = models.CharField(max_length=24, choices=TYPES)
    payment_reference = models.CharField(max_length=64, blank=True, default="")
    provider_reference = models.CharField(max_length=120, blank=True, default="")
    detail = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=16, choices=STATUS, default="open", db_index=True)

    class Meta:
        db_table = "finance_reconciliation_mismatch"
        ordering = ["-created_at"]


# ── Payout destination safety (spec §21, Phase 16) ──────────────────────────
class PayoutDestination(BaseModel):
    """
    A provider-tokenized payout destination for a payee. SAFETY: never stores raw bank
    credentials — only a provider token/reference and masked display metadata (e.g. last4). The
    actual account/IBAN lives with the payment/payout provider, not in USAM's database.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payout_destinations"
    )
    kind = models.CharField(max_length=24, default="bank")  # bank|wallet|card
    provider_token = models.CharField(max_length=255, blank=True, default="")  # NOT raw details
    display_mask = models.CharField(max_length=64, blank=True, default="")  # e.g. "•••• 1234"
    label = models.CharField(max_length=120, blank=True, default="")
    is_active = models.BooleanField(default=False, db_index=True)
    verified = models.BooleanField(default=False)

    class Meta:
        db_table = "finance_payout_destination"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.kind}:{self.display_mask or self.label}"


class PayoutDestinationChange(BaseModel):
    """
    Workflow record for CHANGING a payee's active payout destination (spec §21 safety). A change
    is never applied immediately: it enters a cooldown window, triggers a notification, requires
    explicit confirmation, and is fully audited. During cooldown, payouts to the new destination
    are not permitted. This mitigates account-takeover payout redirection.
    """

    STATUS = [
        ("pending", "Pending confirmation"),
        ("cooldown", "In cooldown"),
        ("confirmed", "Confirmed / applied"),
        ("cancelled", "Cancelled"),
        ("rejected", "Rejected"),
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payout_dest_changes"
    )
    previous_destination = models.ForeignKey(
        PayoutDestination,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="changes_from",
    )
    new_destination = models.ForeignKey(
        PayoutDestination, on_delete=models.CASCADE, related_name="changes_to"
    )
    status = models.CharField(max_length=16, choices=STATUS, default="pending", db_index=True)
    cooldown_until = models.DateTimeField(null=True, blank=True)
    requested_ip = models.GenericIPAddressField(null=True, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    notification_sent = models.BooleanField(default=False)

    class Meta:
        db_table = "finance_payout_destination_change"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"payout-change:{self.user_id}:{self.status}"


class MilestoneRefundAgreement(BaseModel):
    """A partial refund both sides agreed to (spec 06 req 5.2). It runs only after the client AND
    the provider have both agreed. `amount` is fixed by whoever proposed it."""

    milestone_uuid = models.UUIDField(db_index=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    proposed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="refund_proposals"
    )
    client_agreed_at = models.DateTimeField(null=True, blank=True)
    provider_agreed_at = models.DateTimeField(null=True, blank=True)
    executed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "finance_milestone_refund_agreement"
        ordering = ["-created_at"]
