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
    Quote,
    Refund,
    Wallet,
)


@admin.register(FeeSchedule)
class FeeScheduleAdmin(admin.ModelAdmin):
    list_display = ("name", "platform_fee_pct", "tax_pct", "rush_surcharge_pct", "is_active")


@admin.register(LedgerAccount)
class LedgerAccountAdmin(admin.ModelAdmin):
    list_display = ("code", "type", "currency", "owner_user", "owner_organization")
    list_filter = ("type", "currency")


class LedgerEntryInline(admin.TabularInline):
    model = LedgerEntry
    extra = 0


@admin.register(LedgerTransaction)
class LedgerTransactionAdmin(admin.ModelAdmin):
    list_display = ("reference", "kind", "memo", "created_at")
    list_filter = ("kind",)
    inlines = [LedgerEntryInline]


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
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
class OrderAdmin(admin.ModelAdmin):
    list_display = ("uuid", "provider_name", "engagement", "total", "status", "project_id")
    list_filter = ("status",)


@admin.register(PaymentIntent)
class PaymentIntentAdmin(admin.ModelAdmin):
    list_display = ("reference", "gateway", "method", "amount", "status")
    list_filter = ("status", "gateway")


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = ("reference", "provider_name", "amount", "method", "status")


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("number", "client", "project", "amount", "status", "issued_at")
    list_filter = ("status",)


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ("reference", "counterparty", "amount", "status")


@admin.register(Credit)
class CreditAdmin(admin.ModelAdmin):
    list_display = ("reference", "user", "amount", "status")
