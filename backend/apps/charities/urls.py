from django.urls import path

from .views import (
    ApproveCampaignAPIView,
    ApproveCharityAPIView,
    CharityCampaignCreateListAPIView,
    CharityCampaignDetailAPIView,
    CharityDashboardAPIView,
    CharityOrganizationCreateAPIView,
    CharityOrganizationDetailAPIView,
    CharityCertificateDownloadAPIView,
    CharityVerificationDocumentDownloadAPIView,
    CharityVerificationDocumentListCreateAPIView,
    CharityVerificationDocumentReviewAPIView,
    CampaignSharePreviewAPIView,
    PublicCampaignContentReportAPIView,
    CampaignContentReportListAPIView,
    CampaignContentReportReviewAPIView,
    MediaTakedownRequestListAPIView,
    MediaTakedownRequestReviewAPIView,
    CharityOrganizationListAPIView,
    CharityFCRAControlAPIView,
    CharityPaymentOnboardingAPIView,
    CharityPayoutAccountChangeListCreateAPIView,
    CharityPayoutAccountChangeReviewAPIView,
    CampaignImpactAttachmentCreateAPIView,
    CampaignImpactAttachmentDownloadAPIView,
    PublicMediaTakedownRequestAPIView,
    CampaignImpactUpdateDetailAPIView,
    CampaignImpactUpdateListCreateAPIView,
    CampaignUpdateSubscriptionDetailAPIView,
    CampaignUpdateSubscriptionListCreateAPIView,
    SavedCharityDetailAPIView,
    SavedCharityListCreateAPIView,
    MyCharityProfileAPIView,
    PendingCampaignListAPIView,
    PendingCharityListAPIView,
    PublicCampaignListAPIView,
    PublicCampaignDetailAPIView,
    PublicCharityImpactReportExportAPIView,
    PublicCharityFinancialStatementListAPIView,
    CharityFinancialStatementListCreateAPIView,
    CharityFinancialStatementDetailAPIView,
    CharityFinancialStatementPublishAPIView,
    RejectCampaignAPIView,
    RejectCharityAPIView,
    SuperAdminCampaignListAPIView,
    SuperAdminCharityDetailAPIView,
    CharityKYCAlertAPIView,
    SuperAdminCharityKYCExpiryAPIView,
)


app_name = "charities"

urlpatterns = [
    # Public APIs
    path("", CharityOrganizationListAPIView.as_view(), name="charity_list"),
    path("saved/", SavedCharityListCreateAPIView.as_view(), name="saved_charity_list"),
    path("saved/<int:charity_id>/", SavedCharityDetailAPIView.as_view(), name="saved_charity_detail"),
    path("subscriptions/", CampaignUpdateSubscriptionListCreateAPIView.as_view(), name="campaign_subscription_list"),
    path("<int:pk>/", CharityOrganizationDetailAPIView.as_view(), name="charity_detail"),
    path(
        "<int:pk>/impact-report.csv",
        PublicCharityImpactReportExportAPIView.as_view(),
        name="public_charity_impact_report_export",
    ),
    path(
        "<int:charity_id>/financial-statements/",
        PublicCharityFinancialStatementListAPIView.as_view(),
        name="public_financial_statement_list",
    ),
    path("<int:pk>/certificate/download/", CharityCertificateDownloadAPIView.as_view(), name="charity_certificate_download"),
    path("verification-documents/", CharityVerificationDocumentListCreateAPIView.as_view(), name="verification_document_list_create"),
    path("verification-documents/<int:pk>/download/", CharityVerificationDocumentDownloadAPIView.as_view(), name="verification_document_download"),
    path("verification-documents/<int:pk>/review/", CharityVerificationDocumentReviewAPIView.as_view(), name="verification_document_review"),
    path(
        "campaigns/public/",
        PublicCampaignListAPIView.as_view(),
        name="public_campaign_list",
    ),
    path(
        "campaigns/public/<int:pk>/",
        PublicCampaignDetailAPIView.as_view(),
        name="public_campaign_detail",
    ),
    path(
        "campaigns/<int:pk>/share/",
        CampaignSharePreviewAPIView.as_view(),
        name="campaign_share_preview",
    ),
    path(
        "campaigns/<int:pk>/report/",
        PublicCampaignContentReportAPIView.as_view(),
        name="campaign_content_report",
    ),
    path(
        "impact-attachments/<int:pk>/download/",
        CampaignImpactAttachmentDownloadAPIView.as_view(),
        name="campaign_impact_attachment_download",
    ),
    path(
        "impact-attachments/<int:pk>/takedown/",
        PublicMediaTakedownRequestAPIView.as_view(),
        name="media_takedown_request",
    ),

    # Charity user APIs
    path("register/", CharityOrganizationCreateAPIView.as_view(), name="charity_register"),
    path("me/", MyCharityProfileAPIView.as_view(), name="my_charity_profile"),
    path("dashboard/", CharityDashboardAPIView.as_view(), name="charity_dashboard"),
    path("payout-account-changes/", CharityPayoutAccountChangeListCreateAPIView.as_view(), name="payout_account_change_list"),
    path("admin/payout-account-changes/<int:pk>/review/", CharityPayoutAccountChangeReviewAPIView.as_view(), name="payout_account_change_review"),
    path(
        "financial-statements/",
        CharityFinancialStatementListCreateAPIView.as_view(),
        name="charity_financial_statement_list",
    ),
    path(
        "financial-statements/<int:pk>/",
        CharityFinancialStatementDetailAPIView.as_view(),
        name="charity_financial_statement_detail",
    ),
    path(
        "financial-statements/<int:pk>/publish/",
        CharityFinancialStatementPublishAPIView.as_view(),
        name="charity_financial_statement_publish",
    ),
    path("kyc-alerts/", CharityKYCAlertAPIView.as_view(), name="charity_kyc_alerts"),
    path("campaigns/", CharityCampaignCreateListAPIView.as_view(), name="charity_campaigns"),
    path(
        "campaigns/<int:campaign_id>/impact-updates/",
        CampaignImpactUpdateListCreateAPIView.as_view(),
        name="campaign_impact_updates",
    ),
    path(
        "campaigns/<int:campaign_id>/subscription/",
        CampaignUpdateSubscriptionDetailAPIView.as_view(),
        name="campaign_subscription_detail",
    ),
    path(
        "campaigns/<int:campaign_id>/impact-updates/<int:pk>/",
        CampaignImpactUpdateDetailAPIView.as_view(),
        name="campaign_impact_update_detail",
    ),
    path(
        "impact-updates/<int:update_id>/attachments/",
        CampaignImpactAttachmentCreateAPIView.as_view(),
        name="campaign_impact_attachment_create",
    ),
    path("campaigns/<int:pk>/", CharityCampaignDetailAPIView.as_view(), name="charity_campaign_detail"),

    # SuperAdmin charity organization APIs
    path("admin/pending/", PendingCharityListAPIView.as_view(), name="pending_charities"),
    path("admin/<int:pk>/", SuperAdminCharityDetailAPIView.as_view(), name="admin_charity_detail"),
    path("admin/<int:pk>/payment-onboarding/", CharityPaymentOnboardingAPIView.as_view(), name="admin_charity_payment_onboarding"),
    path("admin/<int:pk>/fcra/", CharityFCRAControlAPIView.as_view(), name="admin_charity_fcra"),
    path("admin/<int:pk>/kyc-expiry/", SuperAdminCharityKYCExpiryAPIView.as_view(), name="admin_charity_kyc_expiry"),
    path("admin/<int:pk>/approve/", ApproveCharityAPIView.as_view(), name="approve_charity"),
    path("admin/<int:pk>/reject/", RejectCharityAPIView.as_view(), name="reject_charity"),

    # SuperAdmin campaign approval APIs
    path(
        "admin/campaigns/",
        SuperAdminCampaignListAPIView.as_view(),
        name="admin_campaign_list",
    ),
    path(
        "admin/campaigns/pending/",
        PendingCampaignListAPIView.as_view(),
        name="admin_pending_campaigns",
    ),
    path(
        "admin/campaigns/<int:pk>/approve/",
        ApproveCampaignAPIView.as_view(),
        name="admin_approve_campaign",
    ),
    path(
        "admin/campaigns/<int:pk>/reject/",
        RejectCampaignAPIView.as_view(),
        name="admin_reject_campaign",
    ),
    path(
        "admin/campaign-reports/",
        CampaignContentReportListAPIView.as_view(),
        name="admin_campaign_content_reports",
    ),
    path(
        "admin/campaign-reports/<int:pk>/",
        CampaignContentReportReviewAPIView.as_view(),
        name="admin_campaign_content_report_review",
    ),
    path(
        "admin/media-takedowns/",
        MediaTakedownRequestListAPIView.as_view(),
        name="admin_media_takedown_list",
    ),
    path(
        "admin/media-takedowns/<int:pk>/",
        MediaTakedownRequestReviewAPIView.as_view(),
        name="admin_media_takedown_review",
    ),
]
