from django.urls import path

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
]
