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
from .link_views import (
    InvoiceHtmlView,
    InvoicePdfView,
    PaymentLinkPayView,
    PaymentLinkPublicView,
    PaymentLinkStatusView,
    PaymentLinksView,
    StatementCsvView,
    StatementPdfView,
)
from .org_invoice import ConsolidatedInvoiceView
from .payment_views import (
    MilestoneCancelView,
    MilestoneFundView,
    MilestoneRefundAgreeView,
    MilestoneRefundProposeView,
    MilestoneRequestChangesView,
    MilestoneSubmitView,
    MilestoneWarrantyReleaseView,
    MpgsConfirmView,
    MpgsWebhookView,
    PaymentIntentStatusView,
    PaymobWebhookView,
    PayoutDestinationConfirmView,
    PayoutDestinationsView,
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
    path(
        "finance/org/<uuid:org_uuid>/consolidated-invoice",
        ConsolidatedInvoiceView.as_view(),
        name="finance-org-consolidated-invoice",
    ),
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
    # Paymob (Egypt): HMAC-verified callback, payment status, milestone escrow steps
    path("finance/webhooks/paymob", PaymobWebhookView.as_view(), name="paymob-webhook"),
    path("finance/webhooks/mpgs", MpgsWebhookView.as_view(), name="mpgs-webhook"),
    path(
        "finance/intents/<uuid:intent_id>/confirm",
        MpgsConfirmView.as_view(),
        name="mpgs-confirm",
    ),
    path(
        "finance/payment-intents/<uuid:intent_id>",
        PaymentIntentStatusView.as_view(),
        name="payment-intent-status",
    ),
    path("finance/milestones/fund", MilestoneFundView.as_view(), name="milestone-fund"),
    path("finance/milestones/submit", MilestoneSubmitView.as_view(), name="milestone-submit"),
    path(
        "finance/milestones/request-changes",
        MilestoneRequestChangesView.as_view(),
        name="milestone-request-changes",
    ),
    path("finance/milestones/cancel", MilestoneCancelView.as_view(), name="milestone-cancel"),
    path(
        "finance/milestones/release-warranty",
        MilestoneWarrantyReleaseView.as_view(),
        name="milestone-release-warranty",
    ),
    path(
        "finance/milestones/refund-proposals",
        MilestoneRefundProposeView.as_view(),
        name="milestone-refund-propose",
    ),
    path(
        "finance/milestones/refund-proposals/<uuid:agreement_id>/agree",
        MilestoneRefundAgreeView.as_view(),
        name="milestone-refund-agree",
    ),
    # Payout destinations
    path("finance/payout-destinations", PayoutDestinationsView.as_view(), name="payout-dest"),
    path(
        "finance/payout-destinations/<uuid:destination_id>/confirm",
        PayoutDestinationConfirmView.as_view(),
        name="payout-dest-confirm",
    ),
    # Payment links, invoices, statements
    path("finance/payment-links", PaymentLinksView.as_view(), name="payment-links"),
    path(
        "finance/payment-links/status/<uuid:intent_id>",
        PaymentLinkStatusView.as_view(),
        name="payment-link-status",
    ),
    path("finance/payment-links/<str:token>", PaymentLinkPublicView.as_view(), name="payment-link"),
    path(
        "finance/payment-links/<str:token>/pay",
        PaymentLinkPayView.as_view(),
        name="payment-link-pay",
    ),
    path("finance/invoices/<uuid:invoice_id>/html", InvoiceHtmlView.as_view(), name="invoice-html"),
    path("finance/invoices/<uuid:invoice_id>/pdf", InvoicePdfView.as_view(), name="invoice-pdf"),
    path("finance/statements", StatementCsvView.as_view(), name="statement-csv"),
    path("finance/statements/pdf", StatementPdfView.as_view(), name="statement-pdf"),
]
