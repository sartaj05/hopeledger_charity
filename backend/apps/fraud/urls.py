from django.urls import path

from .views import (
    FraudAlertDetailAPIView,
    FraudAlertListAPIView,
    FraudMarkReviewedAPIView,
    FraudResolveAPIView,
    FraudScanAPIView,
    FraudSummaryAPIView,
)


app_name = "fraud"

urlpatterns = [
    path("alerts/", FraudAlertListAPIView.as_view(), name="fraud_alert_list"),
    path(
        "alerts/<int:pk>/",
        FraudAlertDetailAPIView.as_view(),
        name="fraud_alert_detail",
    ),
    path(
        "alerts/<int:pk>/review/",
        FraudMarkReviewedAPIView.as_view(),
        name="fraud_alert_review",
    ),
    path(
        "alerts/<int:pk>/resolve/",
        FraudResolveAPIView.as_view(),
        name="fraud_alert_resolve",
    ),
    path("scan/", FraudScanAPIView.as_view(), name="fraud_scan"),
    path("summary/", FraudSummaryAPIView.as_view(), name="fraud_summary"),
]