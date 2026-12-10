from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Notification
from .services import create_notification


class DonorNotificationCenterTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="donor-center@example.com",
            username="donor-center",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=self.user)
        create_notification(
            recipient=self.user,
            notification_type=Notification.NotificationType.DONATION_SUCCESSFUL,
            title="Donation confirmed",
            message="Your payment was confirmed.",
        )
        create_notification(
            recipient=self.user,
            notification_type=Notification.NotificationType.RECEIPT_ISSUED,
            title="Receipt ready",
            message="Your receipt is ready.",
        )

    def test_center_returns_type_catalog_and_filters_donor_notifications(self):
        response = self.client.get(
            reverse("notifications:notification_list"),
            {"notification_type": Notification.NotificationType.RECEIPT_ISSUED},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["notification_type"],
            Notification.NotificationType.RECEIPT_ISSUED,
        )
        values = {item["value"] for item in response.data["notification_types"]}
        self.assertIn(Notification.NotificationType.REFUND_COMPLETED, values)
        self.assertIn(Notification.NotificationType.PRIVACY_REQUEST_UPDATED, values)

    def test_donor_can_mark_all_notifications_read(self):
        response = self.client.post(reverse("notifications:notification_read_all"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["updated_count"], 2)
        self.assertFalse(
            Notification.objects.filter(recipient=self.user, is_read=False).exists()
        )
