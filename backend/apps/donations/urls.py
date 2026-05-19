from django.urls import path

from .views import (
    CharityDonationListAPIView,
    DonationCreateAPIView,
    MyDonationDetailAPIView,
    MyDonationHistoryAPIView,
    PublicLedgerDetailAPIView,
    PublicLedgerListAPIView,
    SuperAdminDonationListAPIView,
    SuperAdminDonationSummaryAPIView,
)


app_name = "donations"

urlpatterns = [
    # User donation APIs
    path("create/", DonationCreateAPIView.as_view(), name="donation_create"),
    path("my/", MyDonationHistoryAPIView.as_view(), name="my_donations"),
    path("my/<int:pk>/", MyDonationDetailAPIView.as_view(), name="my_donation_detail"),

    # Charity donation APIs
    path(
        "charity/",
        CharityDonationListAPIView.as_view(),
        name="charity_donations",
    ),

    # Public transparency ledger APIs
    path("ledger/", PublicLedgerListAPIView.as_view(), name="public_ledger"),
    path(
        "ledger/<str:transaction_id>/",
        PublicLedgerDetailAPIView.as_view(),
        name="public_ledger_detail",
    ),

    # Custom SuperAdmin dashboard APIs
    path("admin/", SuperAdminDonationListAPIView.as_view(), name="admin_donations"),
    path(
        "admin/summary/",
        SuperAdminDonationSummaryAPIView.as_view(),
        name="admin_donation_summary",
    ),
]