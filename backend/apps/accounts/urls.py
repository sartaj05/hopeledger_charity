from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CharityRegistrationTrackAPIView,
    LoginAPIView,
    ProfileAPIView,
    RegisterAPIView,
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
]