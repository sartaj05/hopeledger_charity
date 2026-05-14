from django.urls import path

from .views import (
    ApproveCharityAPIView,
    CharityCampaignCreateListAPIView,
    CharityDashboardAPIView,
    CharityOrganizationCreateAPIView,
    CharityOrganizationDetailAPIView,
    CharityOrganizationListAPIView,
    MyCharityProfileAPIView,
    PendingCharityListAPIView,
    RejectCharityAPIView,
    SuperAdminCharityDetailAPIView,
)


app_name = "charities"

urlpatterns = [
    # Public APIs
    path("", CharityOrganizationListAPIView.as_view(), name="charity_list"),
    path("<int:pk>/", CharityOrganizationDetailAPIView.as_view(), name="charity_detail"),

    # Charity user APIs
    path("register/", CharityOrganizationCreateAPIView.as_view(), name="charity_register"),
    path("me/", MyCharityProfileAPIView.as_view(), name="my_charity_profile"),
    path("dashboard/", CharityDashboardAPIView.as_view(), name="charity_dashboard"),
    path("campaigns/", CharityCampaignCreateListAPIView.as_view(), name="charity_campaigns"),

    # SuperAdmin APIs
    path("admin/pending/", PendingCharityListAPIView.as_view(), name="pending_charities"),
    path("admin/<int:pk>/", SuperAdminCharityDetailAPIView.as_view(), name="admin_charity_detail"),
    path("admin/<int:pk>/approve/", ApproveCharityAPIView.as_view(), name="approve_charity"),
    path("admin/<int:pk>/reject/", RejectCharityAPIView.as_view(), name="reject_charity"),
]