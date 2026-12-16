from django.urls import path

from .views import (
    DashboardOverviewAPIView,
    DonationStatsAPIView,
    PublicImpactReportAPIView,
    PendingApprovalsAPIView,
    RecentActivityAPIView,
    SuperAdminAnalyticsAPIView,
    AdvancedReportingAPIView,
    ProductionReadinessAPIView,
    LaunchReadinessEvidenceListCreateAPIView,
    OperationalHealthAPIView,
    DatabasePerformanceAPIView,
    UserStatsAPIView,
    IncidentListCreateAPIView,
    IncidentDetailAPIView,
    IncidentEscalationListCreateAPIView,
)


app_name = "dashboard"

urlpatterns = [
    path("impact/", PublicImpactReportAPIView.as_view(), name="public_impact"),
    path("overview/", DashboardOverviewAPIView.as_view(), name="dashboard_overview"),
    path("production-readiness/", ProductionReadinessAPIView.as_view(), name="production_readiness"),
    path("launch-evidence/", LaunchReadinessEvidenceListCreateAPIView.as_view(), name="launch_evidence"),
    path("operational-health/", OperationalHealthAPIView.as_view(), name="operational_health"),
    path("database-performance/", DatabasePerformanceAPIView.as_view(), name="database_performance"),
    path("incidents/", IncidentListCreateAPIView.as_view(), name="incident_list"),
    path("incidents/<int:pk>/", IncidentDetailAPIView.as_view(), name="incident_detail"),
    path(
        "incidents/<int:incident_id>/escalations/",
        IncidentEscalationListCreateAPIView.as_view(),
        name="incident_escalation_list",
    ),
    path(
        "pending-approvals/",
        PendingApprovalsAPIView.as_view(),
        name="pending_approvals",
    ),
    path(
        "recent-activity/",
        RecentActivityAPIView.as_view(),
        name="recent_activity",
    ),
    path("users/stats/", UserStatsAPIView.as_view(), name="user_stats"),
    path("donations/stats/", DonationStatsAPIView.as_view(), name="donation_stats"),
    path(
        "analytics/",
        SuperAdminAnalyticsAPIView.as_view(),
        name="superadmin_analytics",
    ),
    path(
        "reports/",
        AdvancedReportingAPIView.as_view(),
        name="advanced_reporting",
    ),
]
