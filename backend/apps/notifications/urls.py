from django.urls import path

from .views import (
    NotificationDetailAPIView,
    NotificationListAPIView,
    NotificationMarkAllReadAPIView,
    NotificationMarkReadAPIView,
    NotificationPreferenceAPIView,
    NotificationUnreadCountAPIView,
    NotificationTemplateListCreateAPIView,
    NotificationTemplateUpdateAPIView,
    NotificationDeliveryAnalyticsAPIView,
    PushDeviceCollectionAPIView,
    PushDeviceUnregisterAPIView,
)

app_name = "notifications"

urlpatterns = [
    path("", NotificationListAPIView.as_view(), name="notification_list"),
    path("unread-count/", NotificationUnreadCountAPIView.as_view(), name="notification_unread_count"),
    path("read-all/", NotificationMarkAllReadAPIView.as_view(), name="notification_read_all"),
    path("preferences/", NotificationPreferenceAPIView.as_view(), name="notification_preferences"),
    path("devices/", PushDeviceCollectionAPIView.as_view(), name="push_device_collection"),
    path("devices/unregister/", PushDeviceUnregisterAPIView.as_view(), name="push_device_unregister"),
    path("admin/templates/", NotificationTemplateListCreateAPIView.as_view(), name="admin_notification_templates"),
    path("admin/templates/<int:pk>/", NotificationTemplateUpdateAPIView.as_view(), name="admin_notification_template_update"),
    path("admin/delivery-analytics/", NotificationDeliveryAnalyticsAPIView.as_view(), name="admin_notification_delivery_analytics"),
    path("<int:pk>/", NotificationDetailAPIView.as_view(), name="notification_detail"),
    path("<int:pk>/read/", NotificationMarkReadAPIView.as_view(), name="notification_mark_read"),
]
