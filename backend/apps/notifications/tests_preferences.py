from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Notification, NotificationChannelPreference, PushDelivery
from .services import create_notification


class NotificationPreferenceApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="notification-preferences@example.com",
            username="notification-preferences",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=self.user)

    def test_user_can_read_and_update_channel_matrix(self):
        response = self.client.get(reverse("notifications:notification_preferences"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["fallback_policy"]["in_app_always_available"])
        self.assertGreater(len(response.data["preferences"]), 0)

        response = self.client.put(
            reverse("notifications:notification_preferences"),
            {
                "preferences": [
                    {
                        "notification_type": Notification.NotificationType.DONATION_SUCCESSFUL,
                        "channel": NotificationChannelPreference.Channel.PUSH,
                        "enabled": False,
                        "priority": 2,
                    },
                    {
                        "notification_type": Notification.NotificationType.DONATION_SUCCESSFUL,
                        "channel": NotificationChannelPreference.Channel.EMAIL,
                        "enabled": True,
                        "priority": 1,
                    },
                ]
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            NotificationChannelPreference.objects.filter(
                user=self.user,
                notification_type=Notification.NotificationType.DONATION_SUCCESSFUL,
                channel=NotificationChannelPreference.Channel.PUSH,
                enabled=False,
            ).exists()
        )

    def test_disabled_push_falls_back_to_in_app_notification(self):
        NotificationChannelPreference.objects.create(
            user=self.user,
            notification_type=Notification.NotificationType.SYSTEM_ALERT,
            channel=NotificationChannelPreference.Channel.PUSH,
            enabled=False,
            priority=2,
        )
        notification = create_notification(
            recipient=self.user,
            notification_type=Notification.NotificationType.SYSTEM_ALERT,
            title="System alert",
            message="In-app delivery is still available.",
        )

        self.assertTrue(Notification.objects.filter(pk=notification.id).exists())
        self.assertFalse(PushDelivery.objects.filter(notification=notification).exists())
