from django.urls import path

from .views import (
    CharityDonationListAPIView,
    CharityPayoutLedgerAPIView,
    AdminDonationSettlementAPIView,
    CharityDonationExportAPIView,
    DonationCreateAPIView,
    DonorAnalyticsAPIView,
    DonorAnalyticsExportAPIView,
    MyDonationDetailAPIView,
    MyDonationHistoryAPIView,
    DonationReceiptAPIView,
    DonationReceiptPdfAPIView,
    MyTaxReceiptBundleAPIView,
    MyReceiptDeliveryStatusAPIView,
    MyReceiptDeliveryRetryAPIView,
    PublicLedgerDetailAPIView,
    PublicLedgerExportAPIView,
    PublicLedgerListAPIView,
    RazorpayOrderCreateAPIView,
    RazorpayPaymentReconcileAPIView,
    RazorpayPaymentRetryAPIView,
    RazorpayPaymentVerifyAPIView,
    RazorpayWebhookAPIView,
    AdminWebhookReplayListAPIView,
    AdminWebhookReplayAPIView,
    RazorpayRecurringVerifyAPIView,
    RecurringDonationCancelAPIView,
    RecurringDonationListCreateAPIView,
    RecurringDonationPauseAPIView,
    RecurringDonationResumeAPIView,
    RefundDonationAPIView,
    RefundRequestCreateAPIView,
    MyRefundRequestListAPIView,
    CharityRefundRequestListAPIView,
    CharityRefundRequestReviewAPIView,
    AdminRefundRequestListAPIView,
    AdminRefundRequestDecisionAPIView,
    MyDonationExportAPIView,
    SuperAdminDonationListAPIView,
    SuperAdminDonationExportAPIView,
    SuperAdminDonationSummaryAPIView,
    SettlementReconciliationAPIView,
    PaymentReconciliationAlertListAPIView,
    PaymentReconciliationAlertUpdateAPIView,
    TaxDonationExportAPIView,
    DonationReminderPreferenceAPIView,
    PaymentCapabilitiesAPIView,
    TaxComplianceIssueForm10BEAPIView,
    MyDonationForm10BEAPIView,
    CharityTaxComplianceListAPIView,
    CharityTaxComplianceExportAPIView,
    CharityTaxComplianceFileAPIView,
    AdminReceiptDeliveryListAPIView,
    AdminReceiptDeliveryRetryAPIView,
    FCRADonorVerificationListAPIView,
    FCRADonorVerificationReviewAPIView,
    AdminPaymentDisputeListAPIView,
    AdminPaymentDisputeDetailAPIView,
)


app_name = "donations"

urlpatterns = [
    path("payment-capabilities/", PaymentCapabilitiesAPIView.as_view(), name="payment_capabilities"),
    path(
        "fcra-verifications/",
        FCRADonorVerificationListAPIView.as_view(),
        name="fcra_verifications",
    ),
    path(
        "fcra-verifications/<int:pk>/review/",
        FCRADonorVerificationReviewAPIView.as_view(),
        name="fcra_verification_review",
    ),

    # Mock donation API
    path("create/", DonationCreateAPIView.as_view(), name="donation_create"),
    path(
        "reminder-preferences/",
        DonationReminderPreferenceAPIView.as_view(),
        name="donation_reminder_preferences",
    ),

    # Razorpay payment APIs
    path(
        "razorpay/order/",
        RazorpayOrderCreateAPIView.as_view(),
        name="razorpay_order_create",
    ),
    path(
        "razorpay/verify/",
        RazorpayPaymentVerifyAPIView.as_view(),
        name="razorpay_payment_verify",
    ),
    path(
        "my/<int:pk>/payment/retry/",
        RazorpayPaymentRetryAPIView.as_view(),
        name="razorpay_payment_retry",
    ),
    path(
        "my/<int:pk>/payment/reconcile/",
        RazorpayPaymentReconcileAPIView.as_view(),
        name="razorpay_payment_reconcile",
    ),
    path(
        "razorpay/webhook/",
        RazorpayWebhookAPIView.as_view(),
        name="razorpay_webhook",
    ),

    # Recurring donation subscriptions
    path(
        "recurring/",
        RecurringDonationListCreateAPIView.as_view(),
        name="recurring_donations",
    ),
    path(
        "recurring/verify/",
        RazorpayRecurringVerifyAPIView.as_view(),
        name="recurring_donation_verify",
    ),
    path(
        "recurring/<int:pk>/pause/",
        RecurringDonationPauseAPIView.as_view(),
        name="recurring_donation_pause",
    ),
    path(
        "recurring/<int:pk>/resume/",
        RecurringDonationResumeAPIView.as_view(),
        name="recurring_donation_resume",
    ),
    path(
        "recurring/<int:pk>/cancel/",
        RecurringDonationCancelAPIView.as_view(),
        name="recurring_donation_cancel",
    ),

    # User donation APIs
    path("my/", MyDonationHistoryAPIView.as_view(), name="my_donations"),
    path("my/analytics/", DonorAnalyticsAPIView.as_view(), name="my_donor_analytics"),
    path("my/analytics/export.csv", DonorAnalyticsExportAPIView.as_view(), name="my_donor_analytics_export"),
    path("my/refund-requests/", MyRefundRequestListAPIView.as_view(), name="my_refund_requests"),
    path("my/<int:pk>/refund-request/", RefundRequestCreateAPIView.as_view(), name="refund_request_create"),
    path("my/export.csv", MyDonationExportAPIView.as_view(), name="my_donation_export"),
    path("my/<int:pk>/", MyDonationDetailAPIView.as_view(), name="my_donation_detail"),
    path("my/<int:pk>/receipt/", DonationReceiptAPIView.as_view(), name="my_donation_receipt"),
    path("my/<int:pk>/receipt.pdf/", DonationReceiptPdfAPIView.as_view(), name="my_donation_receipt_pdf"),
    path("my/tax-receipts/<str:financial_year>/bundle.zip", MyTaxReceiptBundleAPIView.as_view(), name="my_tax_receipt_bundle"),
    path("my/<int:pk>/receipt-delivery/", MyReceiptDeliveryStatusAPIView.as_view(), name="my_receipt_delivery_status"),
    path("my/<int:pk>/receipt-delivery/retry/", MyReceiptDeliveryRetryAPIView.as_view(), name="my_receipt_delivery_retry"),
    path("my/<int:pk>/form-10be/", MyDonationForm10BEAPIView.as_view(), name="my_donation_form_10be"),

    # Charity donation APIs
    path(
        "charity/tax-compliance/",
        CharityTaxComplianceListAPIView.as_view(),
        name="charity_tax_compliance",
    ),
    path(
        "charity/tax-compliance/export.csv",
        CharityTaxComplianceExportAPIView.as_view(),
        name="charity_tax_compliance_export",
    ),
    path(
        "charity/tax-compliance/<int:pk>/file/",
        CharityTaxComplianceFileAPIView.as_view(),
        name="charity_tax_compliance_file",
    ),
    path(
        "charity/refund-requests/",
        CharityRefundRequestListAPIView.as_view(),
        name="charity_refund_requests",
    ),
    path(
        "charity/refund-requests/<int:pk>/review/",
        CharityRefundRequestReviewAPIView.as_view(),
        name="charity_refund_request_review",
    ),
    path(
        "charity/payout-ledger/",
        CharityPayoutLedgerAPIView.as_view(),
        name="charity_payout_ledger",
    ),
    path(
        "charity/",
        CharityDonationListAPIView.as_view(),
        name="charity_donations",
    ),
    path(
        "charity/export.csv",
        CharityDonationExportAPIView.as_view(),
        name="charity_donation_export",
    ),

    # Public transparency ledger APIs
    path("ledger/", PublicLedgerListAPIView.as_view(), name="public_ledger"),
    path("ledger/export.csv", PublicLedgerExportAPIView.as_view(), name="public_ledger_export"),
    path(
        "ledger/<str:transaction_id>/",
        PublicLedgerDetailAPIView.as_view(),
        name="public_ledger_detail",
    ),

    # SuperAdmin dashboard APIs
    path("admin/", SuperAdminDonationListAPIView.as_view(), name="admin_donations"),
    path("admin/export.csv", SuperAdminDonationExportAPIView.as_view(), name="admin_donation_export"),
    path("admin/<int:pk>/refund/", RefundDonationAPIView.as_view(), name="admin_donation_refund"),
    path("admin/<int:pk>/settle/", AdminDonationSettlementAPIView.as_view(), name="admin_donation_settle"),
    path("admin/refund-requests/", AdminRefundRequestListAPIView.as_view(), name="admin_refund_requests"),
    path("admin/refund-requests/<int:pk>/decision/", AdminRefundRequestDecisionAPIView.as_view(), name="admin_refund_request_decision"),
    path("admin/webhook-replays/", AdminWebhookReplayListAPIView.as_view(), name="admin_webhook_replays"),
    path("admin/webhook-replays/<int:pk>/replay/", AdminWebhookReplayAPIView.as_view(), name="admin_webhook_replay"),
    path("admin/payment-disputes/", AdminPaymentDisputeListAPIView.as_view(), name="admin_payment_disputes"),
    path("admin/payment-disputes/<int:pk>/", AdminPaymentDisputeDetailAPIView.as_view(), name="admin_payment_dispute_detail"),
    path("admin/receipt-delivery/", AdminReceiptDeliveryListAPIView.as_view(), name="admin_receipt_delivery"),
    path("admin/receipt-delivery/<int:pk>/retry/", AdminReceiptDeliveryRetryAPIView.as_view(), name="admin_receipt_delivery_retry"),
    path(
        "admin/summary/",
        SuperAdminDonationSummaryAPIView.as_view(),
        name="admin_donation_summary",
    ),
    path(
        "admin/settlement-reconciliation/",
        SettlementReconciliationAPIView.as_view(),
        name="admin_settlement_reconciliation",
    ),
    path(
        "admin/reconciliation-alerts/",
        PaymentReconciliationAlertListAPIView.as_view(),
        name="admin_reconciliation_alerts",
    ),
    path(
        "admin/reconciliation-alerts/<int:pk>/",
        PaymentReconciliationAlertUpdateAPIView.as_view(),
        name="admin_reconciliation_alert_update",
    ),
    path("admin/tax-export/", TaxDonationExportAPIView.as_view(), name="admin_tax_export"),
    path("admin/tax-compliance/10bd.csv", TaxDonationExportAPIView.as_view(), name="admin_form_10bd_export"),
    path("admin/tax-compliance/<int:pk>/issue-form-10be/", TaxComplianceIssueForm10BEAPIView.as_view(), name="admin_issue_form_10be"),
]
