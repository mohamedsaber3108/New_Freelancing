from django.contrib import admin

from .models import BillingInvoiceRun, Compensation, Coupon, PayoutBatch, Retainer, Subscription


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        "plan",
        "user",
        "interval",
        "amount",
        "status",
        "next_bill_at",
        "dunning_attempts",
    )
    list_filter = ("status", "interval")


@admin.register(Retainer)
class RetainerAdmin(admin.ModelAdmin):
    list_display = ("client_name", "provider", "monthly_amount", "status", "next_bill_at")
    list_filter = ("status",)


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "percent_off", "amount_off", "active", "redemptions")


@admin.register(Compensation)
class CompensationAdmin(admin.ModelAdmin):
    list_display = ("reference", "user", "kind", "amount", "status")


@admin.register(PayoutBatch)
class PayoutBatchAdmin(admin.ModelAdmin):
    list_display = ("reference", "total_amount", "item_count", "status", "created_at")


@admin.register(BillingInvoiceRun)
class BillingInvoiceRunAdmin(admin.ModelAdmin):
    list_display = ("reference", "subject_type", "amount", "status", "created_at")
    list_filter = ("subject_type", "status")
