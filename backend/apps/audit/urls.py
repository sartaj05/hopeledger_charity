from django.urls import path

from .views import (
    AuditActionChoicesAPIView,
    AuditLogDetailAPIView,
    AuditLogListAPIView,
    ReviewAssignmentDetailAPIView,
    BulkReviewActionAPIView,
    ReviewQueueAPIView,
)


app_name = "audit"

urlpatterns = [
    path("logs/", AuditLogListAPIView.as_view(), name="audit_log_list"),
    path("logs/<int:pk>/", AuditLogDetailAPIView.as_view(), name="audit_log_detail"),
    path("choices/", AuditActionChoicesAPIView.as_view(), name="audit_choices"),
    path("review-queue/", ReviewQueueAPIView.as_view(), name="review_queue"),
    path("review-queue/bulk-action/", BulkReviewActionAPIView.as_view(), name="review_queue_bulk_action"),
    path("review-queue/<int:pk>/", ReviewAssignmentDetailAPIView.as_view(), name="review_assignment_detail"),
]
