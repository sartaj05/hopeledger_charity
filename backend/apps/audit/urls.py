from django.urls import path

from .views import (
    AuditActionChoicesAPIView,
    AuditLogDetailAPIView,
    AuditLogListAPIView,
)


app_name = "audit"

urlpatterns = [
    path("logs/", AuditLogListAPIView.as_view(), name="audit_log_list"),
    path("logs/<int:pk>/", AuditLogDetailAPIView.as_view(), name="audit_log_detail"),
    path("choices/", AuditActionChoicesAPIView.as_view(), name="audit_choices"),
]