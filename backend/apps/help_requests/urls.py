from django.urls import path

from .views import (
    BlockHelpRequestAPIView,
    CloseMyHelpRequestAPIView,
    HelpRequestCreateListAPIView,
    HelpRequestDocumentUploadAPIView,
    HelpRequestDocumentDownloadAPIView,
    VerifyHelpRequestDocumentAPIView,
    MyHelpRequestDetailAPIView,
    PendingHelpRequestListAPIView,
    PublicVerifiedHelpRequestDetailAPIView,
    PublicVerifiedHelpRequestListAPIView,
    RejectHelpRequestAPIView,
    SuperAdminHelpRequestDetailAPIView,
    SuperAdminHelpRequestListAPIView,
    VerifyHelpRequestAPIView,
)


app_name = "help_requests"

urlpatterns = [
    # Normal user APIs
    path(
        "my/",
        HelpRequestCreateListAPIView.as_view(),
        name="my_help_requests",
    ),
    path(
        "my/<int:pk>/",
        MyHelpRequestDetailAPIView.as_view(),
        name="my_help_request_detail",
    ),
    path(
        "my/<int:pk>/close/",
        CloseMyHelpRequestAPIView.as_view(),
        name="close_my_help_request",
    ),
    path(
        "my/<int:pk>/documents/upload/",
        HelpRequestDocumentUploadAPIView.as_view(),
        name="upload_help_request_document",
    ),
    path(
        "<int:pk>/documents/<int:document_id>/download/",
        HelpRequestDocumentDownloadAPIView.as_view(),
        name="download_help_request_document",
    ),
    path(
        "admin/<int:pk>/documents/<int:document_id>/verify/",
        VerifyHelpRequestDocumentAPIView.as_view(),
        name="verify_help_request_document",
    ),

    # Public APIs
    path(
        "public/",
        PublicVerifiedHelpRequestListAPIView.as_view(),
        name="public_help_requests",
    ),
    path(
        "public/<int:pk>/",
        PublicVerifiedHelpRequestDetailAPIView.as_view(),
        name="public_help_request_detail",
    ),

    # SuperAdmin APIs
    path(
        "admin/",
        SuperAdminHelpRequestListAPIView.as_view(),
        name="admin_help_requests",
    ),
    path(
        "admin/pending/",
        PendingHelpRequestListAPIView.as_view(),
        name="pending_help_requests",
    ),
    path(
        "admin/<int:pk>/",
        SuperAdminHelpRequestDetailAPIView.as_view(),
        name="admin_help_request_detail",
    ),
    path(
        "admin/<int:pk>/verify/",
        VerifyHelpRequestAPIView.as_view(),
        name="verify_help_request",
    ),
    path(
        "admin/<int:pk>/reject/",
        RejectHelpRequestAPIView.as_view(),
        name="reject_help_request",
    ),
    path(
        "admin/<int:pk>/block/",
        BlockHelpRequestAPIView.as_view(),
        name="block_help_request",
    ),
]
