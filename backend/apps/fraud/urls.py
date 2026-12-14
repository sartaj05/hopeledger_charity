from django.urls import path

from .views import (
    FraudAlertDetailAPIView,
    FraudAlertListAPIView,
    FraudAppealDetailAPIView,
    FraudAppealListCreateAPIView,
    FraudCaseNoteListCreateAPIView,
    FraudMarkReviewedAPIView,
    FraudResolveAPIView,
    FraudRuleDetailAPIView,
    FraudRuleListAPIView,
    FraudRiskProfileDetailAPIView,
    FraudRiskProfileListAPIView,
    FraudScanAPIView,
    FraudSummaryAPIView,
    SettlementHoldReviewAPIView,
    SettlementHoldAppealDetailAPIView,
    SettlementHoldAppealListCreateAPIView,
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
    path(
        "risk-profiles/",
        FraudRiskProfileListAPIView.as_view(),
        name="fraud_risk_profile_list",
    ),
    path(
        "risk-profiles/<int:pk>/",
        FraudRiskProfileDetailAPIView.as_view(),
        name="fraud_risk_profile_detail",
    ),
    path(
        "settlement-holds/<int:pk>/review/",
        SettlementHoldReviewAPIView.as_view(),
        name="settlement_hold_review",
    ),
    path(
        "settlement-holds/<int:hold_id>/appeals/",
        SettlementHoldAppealListCreateAPIView.as_view(),
        name="settlement_hold_appeals",
    ),
    path(
        "settlement-hold-appeals/<int:pk>/",
        SettlementHoldAppealDetailAPIView.as_view(),
        name="settlement_hold_appeal_detail",
    ),
    path("rules/", FraudRuleListAPIView.as_view(), name="fraud_rule_list"),
    path(
        "rules/<int:pk>/",
        FraudRuleDetailAPIView.as_view(),
        name="fraud_rule_detail",
    ),
    path(
        "alerts/<int:alert_id>/notes/",
        FraudCaseNoteListCreateAPIView.as_view(),
        name="fraud_case_notes",
    ),
    path(
        "alerts/<int:alert_id>/appeals/",
        FraudAppealListCreateAPIView.as_view(),
        name="fraud_appeals",
    ),
    path(
        "appeals/<int:pk>/",
        FraudAppealDetailAPIView.as_view(),
        name="fraud_appeal_detail",
    ),
]
