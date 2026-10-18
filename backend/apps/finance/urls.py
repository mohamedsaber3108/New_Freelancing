from django.urls import path

from .governance_views import (
    ChargebacksView,
    ChargebackTransitionView,
    RefundApproveView,
    RefundDetailView,
    RefundExecuteView,
    RefundRejectView,
    RefundsView,
)
from .views import (
    CheckoutView,
    ContractView,
    FinanceOverviewView,
    FinanceRowsView,
    FreelancerEarningsView,
    FreelancerInvoicesView,
    FreelancerPricingView,
    FundView,
    QuoteView,
    StripeWebhookView,
)

urlpatterns = [
    # engagementService commerce flow
    path("engagement/quote", QuoteView.as_view(), name="engagement-quote"),
    path("engagement/contract", ContractView.as_view(), name="engagement-contract"),
    path("engagement/checkout", CheckoutView.as_view(), name="engagement-checkout"),
    path("engagement/fund", FundView.as_view(), name="engagement-fund"),
    # platformService finance — explicit kinds so we never swallow other /platform/* routes
    # that later milestones (M7/M8) add (conversations, contracts, trust, support, ...).
    path("platform/finance", FinanceOverviewView.as_view(), name="platform-finance"),
    path(
        "platform/invoices",
        FinanceRowsView.as_view(),
        {"kind": "invoices"},
        name="platform-invoices",
    ),
    path(
        "platform/payments",
        FinanceRowsView.as_view(),
        {"kind": "payments"},
        name="platform-payments",
    ),
    path(
        "platform/payouts", FinanceRowsView.as_view(), {"kind": "payouts"}, name="platform-payouts"
    ),
    path(
        "platform/refunds", FinanceRowsView.as_view(), {"kind": "refunds"}, name="platform-refunds"
    ),
    path(
        "platform/credits", FinanceRowsView.as_view(), {"kind": "credits"}, name="platform-credits"
    ),
    path(
        "platform/history", FinanceRowsView.as_view(), {"kind": "history"}, name="platform-history"
    ),
    # freelancerService finance
    path("freelancer/invoices", FreelancerInvoicesView.as_view(), name="freelancer-invoices"),
    path("freelancer/earnings", FreelancerEarningsView.as_view(), name="freelancer-earnings"),
    path("freelancer/pricing", FreelancerPricingView.as_view(), name="freelancer-pricing"),
    # Stripe webhook (async payment settlement)
    path("webhooks/stripe", StripeWebhookView.as_view(), name="stripe-webhook"),
    # Refund workflow (state changes go through governance services, never raw PATCH)
    path("refunds", RefundsView.as_view(), name="refunds"),
    path("refunds/<str:refund_id>", RefundDetailView.as_view(), name="refund-detail"),
    path("refunds/<str:refund_id>/approve", RefundApproveView.as_view(), name="refund-approve"),
    path("refunds/<str:refund_id>/reject", RefundRejectView.as_view(), name="refund-reject"),
    path("refunds/<str:refund_id>/execute", RefundExecuteView.as_view(), name="refund-execute"),
    # Chargebacks (finance admin)
    path("chargebacks", ChargebacksView.as_view(), name="chargebacks"),
    path(
        "chargebacks/<str:chargeback_id>/transition/<str:to_status>",
        ChargebackTransitionView.as_view(),
        name="chargeback-transition",
    ),
]
