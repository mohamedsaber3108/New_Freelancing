from django.contrib import admin

from .models import (
    Contract,
    Credit,
    FeeSchedule,
    Invoice,
    LedgerAccount,
    LedgerEntry,
    LedgerTransaction,
    Order,
    PaymentIntent,
    Payout,
    PayoutDestination,
    PayoutDestinationChange,
    Quote,
    Refund,
    Wallet,
)


class ReadOnlyAdminMixin:
    """Money records are written only by the finance services, never by hand in admin.

    shortcut: this also blocks admin-side cascade deletes of a user that owns such rows
    (Django checks delete rights on related objects). Account erasure goes through
    apps/legal (deletion_matrix.py, deletion_consumers.py,
    enforcement.orchestrate_account_deletion): keep the ledger rows and anonymize the
    user row only. Revisit if an operator needs a break-glass path.
    """

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PayoutDestination)
class PayoutDestinationAdmin(admin.ModelAdmin):
    list_display = ("user", "kind", "display_mask", "is_active", "verified")
    list_filter = ("kind", "is_active", "verified")
    raw_id_fields = ("user",)


@admin.register(PayoutDestinationChange)
class PayoutDestinationChangeAdmin(admin.ModelAdmin):
    list_display = ("user", "status", "cooldown_until", "confirmed_at", "notification_sent")
    list_filter = ("status",)
    raw_id_fields = ("user", "previous_destination", "new_destination")


@admin.register(FeeSchedule)
class FeeScheduleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "plan",
        "platform_fee_pct",
        "tax_pct",
        "rush_surcharge_pct",
        "is_active",
    )


@admin.register(LedgerAccount)
class LedgerAccountAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("code", "type", "currency", "owner_user", "owner_organization")
    list_filter = ("type", "currency")


class LedgerEntryInline(ReadOnlyAdminMixin, admin.TabularInline):
    model = LedgerEntry
    extra = 0


@admin.register(LedgerTransaction)
class LedgerTransactionAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("reference", "kind", "memo", "created_at")
    list_filter = ("kind",)
    inlines = [LedgerEntryInline]


@admin.register(Wallet)
class WalletAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = (
        "owner_user",
        "owner_organization",
        "currency",
        "available_amount",
        "pending_amount",
        "credits_amount",
    )


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ("uuid", "currency", "subtotal", "platform_fee", "total", "created_at")


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ("reference", "provider_name", "engagement", "total", "status")


@admin.register(Order)
class OrderAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("uuid", "provider_name", "engagement", "total", "status", "project_id")
    list_filter = ("status",)


@admin.register(PaymentIntent)
class PaymentIntentAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("reference", "gateway", "method", "amount", "status")
    list_filter = ("status", "gateway")


@admin.register(Payout)
class PayoutAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("reference", "provider_name", "amount", "method", "status")


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("number", "client", "project", "amount", "status", "issued_at")
    list_filter = ("status",)


@admin.register(Refund)
class RefundAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("reference", "counterparty", "amount", "status")


@admin.register(Credit)
class CreditAdmin(admin.ModelAdmin):
    list_display = ("reference", "user", "amount", "status")


# ── Financial governance admin (refund engine, chargebacks, FX, reconciliation) ──
from .models import (  # noqa: E402
    Chargeback,
    ChargebackEvent,
    Conversion,
    ExchangeRate,
    FXQuote,
    PaymentProviderConfig,
    PaymentWebhookEvent,
    ReconciliationItem,
    ReconciliationMismatch,
    ReconciliationRun,
    RefundAttempt,
    RefundCase,
    RefundDecision,
    RefundPolicy,
    RefundPolicyVersion,
)


@admin.register(RefundPolicy)
class RefundPolicyAdmin(admin.ModelAdmin):
    list_display = ("code", "engagement_type", "active")
    list_filter = ("engagement_type", "active")


@admin.register(RefundPolicyVersion)
class RefundPolicyVersionAdmin(admin.ModelAdmin):
    list_display = ("policy", "semantic_version", "status", "published_at")
    list_filter = ("status",)

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.status in ("published", "superseded"):
            return [f.name for f in obj._meta.fields]
        return ["content_hash", "published_at"]


@admin.register(RefundCase)
class RefundCaseAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("uuid", "user", "status", "amount_requested", "amount_approved", "currency")
    list_filter = ("status", "engagement_type", "currency")
    raw_id_fields = ("user", "policy_version")


@admin.register(RefundDecision)
class RefundDecisionAdmin(admin.ModelAdmin):
    list_display = ("refund_case", "outcome", "amount", "created_at")
    list_filter = ("outcome",)


@admin.register(RefundAttempt)
class RefundAttemptAdmin(admin.ModelAdmin):
    list_display = ("refund_case", "status", "amount", "provider", "created_at")
    list_filter = ("status", "provider")


@admin.register(Chargeback)
class ChargebackAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("uuid", "status", "amount", "currency", "payment_reference", "provider")
    list_filter = ("status", "provider")


@admin.register(ChargebackEvent)
class ChargebackEventAdmin(admin.ModelAdmin):
    list_display = ("chargeback", "from_status", "to_status", "actor", "created_at")


@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):
    list_display = ("base_currency_code", "quote_currency_code", "rate", "provider", "as_of")


@admin.register(FXQuote)
class FXQuoteAdmin(admin.ModelAdmin):
    list_display = ("source_currency", "destination_currency", "rate", "expires_at")


@admin.register(Conversion)
class ConversionAdmin(admin.ModelAdmin):
    list_display = (
        "source_amount",
        "source_currency",
        "destination_amount",
        "destination_currency",
        "rate",
    )


@admin.register(PaymentProviderConfig)
class PaymentProviderConfigAdmin(admin.ModelAdmin):
    list_display = ("provider", "is_active", "credentials_present", "webhook_configured", "status")
    list_filter = ("is_active", "status")
    # Secrets are NEVER stored here; nothing sensitive to hide, but keep status read-only-ish.


@admin.register(PaymentWebhookEvent)
class PaymentWebhookEventAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = (
        "provider",
        "event_id",
        "event_type",
        "signature_verified",
        "processed",
        "created_at",
    )
    list_filter = ("provider", "signature_verified", "processed")
    readonly_fields = ("payload",)


@admin.register(ReconciliationRun)
class ReconciliationRunAdmin(admin.ModelAdmin):
    list_display = ("uuid", "provider", "status", "items_checked", "mismatches_found", "created_at")
    list_filter = ("provider", "status")


@admin.register(ReconciliationMismatch)
class ReconciliationMismatchAdmin(admin.ModelAdmin):
    list_display = ("run", "mismatch_type", "status", "payment_reference", "provider_reference")
    list_filter = ("mismatch_type", "status")


@admin.register(ReconciliationItem)
class ReconciliationItemAdmin(admin.ModelAdmin):
    list_display = ("run", "payment_reference", "matched", "internal_amount", "provider_amount")
    list_filter = ("matched",)
