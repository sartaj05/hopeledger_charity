from django.urls import path

from .views import (
    AdminSupportTicketListAPIView,
    AdminSupportTicketUpdateAPIView,
    MySupportTicketDetailAPIView,
    MySupportTicketListCreateAPIView,
    SupportTicketReplyAPIView,
    AdminGrievanceSLAReportAPIView,
)


app_name = "business_support"

urlpatterns = [
    path("my/", MySupportTicketListCreateAPIView.as_view(), name="my_tickets"),
    path("my/<int:pk>/", MySupportTicketDetailAPIView.as_view(), name="my_ticket_detail"),
    path("<int:pk>/reply/", SupportTicketReplyAPIView.as_view(), name="ticket_reply"),
    path("admin/", AdminSupportTicketListAPIView.as_view(), name="admin_tickets"),
    path("admin/<int:pk>/", AdminSupportTicketUpdateAPIView.as_view(), name="admin_ticket_update"),
    path("admin/sla-report/", AdminGrievanceSLAReportAPIView.as_view(), name="admin_sla_report"),
]
