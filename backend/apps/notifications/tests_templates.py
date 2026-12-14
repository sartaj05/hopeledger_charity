from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Notification, NotificationTemplate, PushDelivery
from .services import create_notification


@override_settings(ADMIN_STEP_UP_REQUIRED=False)
class NotificationTemplateAndAnalyticsTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="notification-admin@example.com",
            username="notification-admin",
            password="StrongPass123!",
        )
        self.user = User.objects.create_user(
            email="notification-user@example.com",
            username="notification-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )

    def test_superadmin_can_manage_template_and_service_renders_it_safely(self):
        self.client.force_authenticate(user=self.admin)
        list_response = self.client.get(
            reverse("notifications:admin_notification_templates")
        )
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertTrue(list_response.data["available_notification_types"])

        create_response = self.client.post(
            reverse("notifications:admin_notification_templates"),
            {
                "notification_type": Notification.NotificationType.SYSTEM_ALERT,
                "title_template": "Alert for {recipient_email}",
                "message_template": "Case {case_id} needs attention.",
                "is_active": True,
            },
            format="json",
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        template = NotificationTemplate.objects.get()

        notification = create_notification(
            recipient=self.user,
            notification_type=Notification.NotificationType.SYSTEM_ALERT,
            title="Fallback title",
            message="Fallback message",
            metadata={"case_id": "CASE-7"},
            enqueue_push=False,
        )
        self.assertEqual(notification.title, "Alert for notification-user@example.com")
        self.assertEqual(notification.message, "Case CASE-7 needs attention.")

        update_response = self.client.patch(
            reverse(
                "notifications:admin_notification_template_update",
                kwargs={"pk": template.id},
            ),
            {"is_active": False},
            format="json",
        )
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)

    def test_delivery_analytics_aggregates_status_and_notification_type(self):
        notification = Notification.objects.create(
            recipient=self.user,
            notification_type=Notification.NotificationType.DONATION_SUCCESSFUL,
            title="Donation received",
            message="Thank you.",
        )
        PushDelivery.objects.create(
            notification=notification,
            token_snapshot="sent-token",
            status=PushDelivery.Status.SENT,
        )
        PushDelivery.objects.create(
            notification=notification,
            token_snapshot="failed-token",
            status=PushDelivery.Status.FAILED,
        )

        self.client.force_authenticate(user=self.admin)
        response = self.client.get(
            reverse("notifications:admin_notification_delivery_analytics"),
            {"days": 7},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total_deliveries"], 2)
        self.assertEqual(response.data["sent_count"], 1)
        self.assertEqual(response.data["sent_rate_percent"], 50.0)
        self.assertEqual(response.data["by_notification_type"][0]["count"], 2)

    def test_non_admin_cannot_read_delivery_analytics(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(
            reverse("notifications:admin_notification_delivery_analytics")
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
