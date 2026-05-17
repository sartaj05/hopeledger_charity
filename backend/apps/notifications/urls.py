from django.urls import path

from .views import (
    NotificationDetailAPIView,
    NotificationListAPIView,
    NotificationMarkAllReadAPIView,
    NotificationMarkReadAPIView,
    NotificationUnreadCountAPIView,
)

app_name = "notifications"

urlpatterns = [
    path("", NotificationListAPIView.as_view(), name="notification_list"),
    path("unread-count/", NotificationUnreadCountAPIView.as_view(), name="notification_unread_count"),
    path("read-all/", NotificationMarkAllReadAPIView.as_view(), name="notification_read_all"),
    path("<int:pk>/", NotificationDetailAPIView.as_view(), name="notification_detail"),
    path("<int:pk>/read/", NotificationMarkReadAPIView.as_view(), name="notification_mark_read"),
]