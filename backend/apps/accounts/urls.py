from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    ApproveCharityAccountAPIView,
    CharityAccountsAdminListAPIView,
    CharityRegistrationTrackAPIView,
    LoginAPIView,
    ProfileAPIView,
    RegisterAPIView,
    RejectCharityAccountAPIView,
)


app_name = "accounts"

urlpatterns = [
    path("register/", RegisterAPIView.as_view(), name="register"),
    path("login/", LoginAPIView.as_view(), name="login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("profile/", ProfileAPIView.as_view(), name="profile"),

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
]