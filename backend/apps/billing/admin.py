from django.contrib import admin, messages
from django.http import HttpResponse

from . import batches
from .models import (
    BillingInvoiceRun,
    Compensation,
    Coupon,
    PayoutBatch,
    PayoutBatchItem,
    Retainer,
    Subscription,
)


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


class PayoutBatchItemInline(admin.TabularInline):
    model = PayoutBatchItem
    extra = 0
    can_delete = False
    readonly_fields = ("provider_user", "destination", "amount", "currency", "reference", "status")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(PayoutBatch)
class PayoutBatchAdmin(admin.ModelAdmin):
    """Maker/checker: the person who made a batch cannot approve it. Status changes only through
    these actions, never by editing the field."""

    list_display = ("reference", "total_amount", "item_count", "status", "maker", "checker")
    readonly_fields = ("status", "maker", "checker", "approved_at", "total_amount", "item_count")
    inlines = [PayoutBatchItemInline]
    actions = ["approve_selected", "export_selected", "mark_paid_selected"]

    def has_add_permission(self, request):
        return False

    def _each(self, request, queryset, fn):
        for batch in queryset:
            try:
                fn(batch)
            except batches.BatchError as exc:
                self.message_user(request, f"{batch.reference}: {exc}", messages.ERROR)

    @admin.action(description="Approve (checker)")
    def approve_selected(self, request, queryset):
        self._each(request, queryset, lambda b: batches.approve_batch(b, request.user))

    @admin.action(description="Export bank file (one batch)")
    def export_selected(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, "Select exactly one batch.", messages.ERROR)
            return None
        try:
            data = batches.export_batch(queryset.first())
        except batches.BatchError as exc:
            self.message_user(request, str(exc), messages.ERROR)
            return None
        response = HttpResponse(data, content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="{queryset.first().reference}.csv"'
        return response

    @admin.action(description="Mark paid (bank confirmed)")
    def mark_paid_selected(self, request, queryset):
        self._each(request, queryset, batches.mark_batch_paid)


@admin.register(BillingInvoiceRun)
class BillingInvoiceRunAdmin(admin.ModelAdmin):
    list_display = ("reference", "subject_type", "amount", "status", "created_at")
    list_filter = ("subject_type", "status")
