from django.urls import path
from .views import (
    ApproveCharityAccountAPIView,
    AuditedTokenRefreshAPIView,
    CharityAccountsAdminListAPIView,
    CharityRegistrationTrackAPIView,
    LoginAPIView,
    AdminMFARequestAPIView,
    AdminMFAVerifyAPIView,
    EmailVerificationConfirmAPIView,
    EmailVerificationRequestAPIView,
    LogoutAPIView,
    PasswordChangeAPIView,
    PasswordResetConfirmAPIView,
    PasswordResetRequestAPIView,
    PhoneOtpRequestAPIView,
    PhoneOtpVerifyAPIView,
    ProfileAPIView,
    PrivacySettingsAPIView,
    DataRightsRequestListCreateAPIView,
    AccountDataExportAPIView,
    DPDPRetentionAutomationAPIView,
    PublicLegalDocumentAPIView,
    AdminLegalDocumentListCreateAPIView,
    AdminLegalDocumentUpdateAPIView,
    AdminLegalDocumentPublishAPIView,
    RegisterAPIView,
    RejectCharityAccountAPIView,
)
from .views import (
    SuperAdminBlockUserAPIView,
    SuperAdminUnblockUserAPIView,
    SuperAdminUserDetailAPIView,
    SuperAdminUserListAPIView,
)

app_name = "accounts"

urlpatterns = [
    path("register/", RegisterAPIView.as_view(), name="register"),
    path("login/", LoginAPIView.as_view(), name="login"),
    path("password-reset/", PasswordResetRequestAPIView.as_view(), name="password_reset"),
    path("password-reset/confirm/", PasswordResetConfirmAPIView.as_view(), name="password_reset_confirm"),
    path("email-verification/request/", EmailVerificationRequestAPIView.as_view(), name="email_verification_request"),
    path("email-verification/confirm/", EmailVerificationConfirmAPIView.as_view(), name="email_verification_confirm"),
    path("password-change/", PasswordChangeAPIView.as_view(), name="password_change"),
    path("phone/request/", PhoneOtpRequestAPIView.as_view(), name="phone_otp_request"),
    path("phone/verify/", PhoneOtpVerifyAPIView.as_view(), name="phone_otp_verify"),
    path("admin/mfa/request/", AdminMFARequestAPIView.as_view(), name="admin_mfa_request"),
    path("admin/mfa/verify/", AdminMFAVerifyAPIView.as_view(), name="admin_mfa_verify"),
    path("logout/", LogoutAPIView.as_view(), name="logout"),
    path("token/refresh/", AuditedTokenRefreshAPIView.as_view(), name="token_refresh"),
    path("profile/", ProfileAPIView.as_view(), name="profile"),
    path("privacy/", PrivacySettingsAPIView.as_view(), name="privacy"),
    path("data-rights/", DataRightsRequestListCreateAPIView.as_view(), name="data_rights"),
    path("data-export/", AccountDataExportAPIView.as_view(), name="data_export"),
    path("legal/<slug:slug>/", PublicLegalDocumentAPIView.as_view(), name="public_legal_document"),
    path(
        "admin/dpdp-retention/",
        DPDPRetentionAutomationAPIView.as_view(),
        name="admin_dpdp_retention",
    ),
    path("admin/legal/", AdminLegalDocumentListCreateAPIView.as_view(), name="admin_legal_documents"),
    path("admin/legal/<int:pk>/", AdminLegalDocumentUpdateAPIView.as_view(), name="admin_legal_document_update"),
    path("admin/legal/<int:pk>/publish/", AdminLegalDocumentPublishAPIView.as_view(), name="admin_legal_document_publish"),

    path(
        "charity-track/<str:registration_number>/",
        CharityRegistrationTrackAPIView.as_view(),
        name="charity_registration_track",
    ),

    path(
        "admin/charity-accounts/",
        CharityAccountsAdminListAPIView.as_view(),
        name="admin_charity_accounts",
    ),
    path(
        "admin/pending-charities/<int:user_id>/approve/",
        ApproveCharityAccountAPIView.as_view(),
        name="approve_charity_account",
    ),
    path(
        "admin/pending-charities/<int:user_id>/reject/",
        RejectCharityAccountAPIView.as_view(),
        name="reject_charity_account",
    ),
    path(
        "admin/users/",
        SuperAdminUserListAPIView.as_view(),
        name="admin_user_list",
    ),
    path(
        "admin/users/<int:pk>/",
        SuperAdminUserDetailAPIView.as_view(),
        name="admin_user_detail",
    ),
    path(
        "admin/users/<int:pk>/block/",
        SuperAdminBlockUserAPIView.as_view(),
        name="admin_block_user",
    ),
    path(
        "admin/users/<int:pk>/unblock/",
        SuperAdminUnblockUserAPIView.as_view(),
        name="admin_unblock_user",
    ),
]
