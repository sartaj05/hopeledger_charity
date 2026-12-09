from io import StringIO
import json
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Notification, PushDelivery, PushDevice
from .push import PushProviderError, dispatch_pending_push_deliveries
from .services import create_notification


class PushDeviceApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="push-user@example.com",
            username="push-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=self.user)

    def test_authenticated_user_can_register_and_list_a_push_device(self):
        response = self.client.post(
            reverse("notifications:push_device_collection"),
            {
                "token": "fcm-token-1",
                "platform": "ANDROID",
                "app_version": "1.2.0",
                "locale": "hi",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        device = PushDevice.objects.get(token="fcm-token-1")
        self.assertEqual(device.user, self.user)
        self.assertEqual(device.platform, PushDevice.Platform.ANDROID)

        listed = self.client.get(
            reverse("notifications:push_device_collection")
        )
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listed.data["devices"]), 1)
        self.assertNotIn("token", listed.data["devices"][0])

    def test_registering_the_same_token_reactivates_and_updates_metadata(self):
        device = PushDevice.objects.create(
            user=self.user,
            token="fcm-token-2",
            platform=PushDevice.Platform.IOS,
            is_active=False,
        )

        response = self.client.post(
            reverse("notifications:push_device_collection"),
            {
                "token": device.token,
                "platform": "WEB",
                "locale": "en",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        device.refresh_from_db()
        self.assertTrue(device.is_active)
        self.assertEqual(device.platform, PushDevice.Platform.WEB)
        self.assertEqual(device.locale, "en")

    def test_user_can_unregister_a_push_device(self):
        device = PushDevice.objects.create(
            user=self.user,
            token="fcm-token-3",
        )

        response = self.client.post(
            reverse("notifications:push_device_unregister"),
            {"token": device.token},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        device.refresh_from_db()
        self.assertFalse(device.is_active)


class PushDeliveryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="push-delivery@example.com",
            username="push-delivery",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.device = PushDevice.objects.create(
            user=self.user,
            token="delivery-token",
            platform=PushDevice.Platform.ANDROID,
        )

    @override_settings(PUSH_NOTIFICATIONS_ENABLED=True)
    def test_notification_creates_one_queued_delivery_per_active_device(self):
        notification = create_notification(
            recipient=self.user,
            notification_type=Notification.NotificationType.SYSTEM_ALERT,
            title="Payment update",
            message="Your donation was confirmed.",
            target_url="/user/donations",
        )

        delivery = PushDelivery.objects.get(notification=notification)
        self.assertEqual(delivery.status, PushDelivery.Status.QUEUED)
        self.assertEqual(delivery.token_snapshot, self.device.token)

    @override_settings(PUSH_NOTIFICATIONS_ENABLED=True)
    @patch(
        "apps.notifications.push._send_fcm_message",
        return_value="projects/demo/messages/123",
    )
    def test_dispatch_marks_delivery_sent(self, _send):
        notification = create_notification(
            recipient=self.user,
            title="Campaign update",
            message="A campaign needs your attention.",
        )

        result = dispatch_pending_push_deliveries()

        delivery = PushDelivery.objects.get(notification=notification)
        self.assertEqual(delivery.status, PushDelivery.Status.SENT)
        self.assertEqual(delivery.provider_message_id, "projects/demo/messages/123")
        self.assertEqual(result["sent"], 1)

    @override_settings(PUSH_NOTIFICATIONS_ENABLED=True)
    @patch(
        "apps.notifications.push._send_fcm_message",
        side_effect=PushProviderError(
            "token is no longer registered",
            deactivate=True,
        ),
    )
    def test_invalid_provider_token_deactivates_device(self, _send):
        notification = create_notification(
            recipient=self.user,
            title="System update",
            message="The platform was updated.",
        )

        dispatch_pending_push_deliveries()

        delivery = PushDelivery.objects.get(notification=notification)
        self.device.refresh_from_db()
        self.assertEqual(delivery.status, PushDelivery.Status.DEACTIVATED)
        self.assertFalse(self.device.is_active)

    @override_settings(PUSH_NOTIFICATIONS_ENABLED=False)
    def test_management_command_reports_disabled_delivery_without_error(self):
        output = StringIO()

        call_command("dispatch_push_notifications", stdout=output)

        self.assertIn("processed=0", output.getvalue())


class PushReadinessCommandTests(TestCase):
    def test_disabled_push_delivery_is_allowed_without_require_enabled(self):
        output = StringIO()

        call_command("check_push_notification_readiness", stdout=output)

        self.assertIn("push: disabled", output.getvalue())
        self.assertIn("readiness checks passed", output.getvalue())

    @override_settings(
        PUSH_NOTIFICATIONS_ENABLED=True,
        FCM_PROJECT_ID="hopeledger-production",
        FCM_SERVICE_ACCOUNT_JSON=json.dumps(
            {
                "project_id": "hopeledger-production",
                "client_email": "firebase-adminsdk@example.iam.gserviceaccount.com",
                "private_key": "-----BEGIN PRIVATE KEY-----\\nkey\\n-----END PRIVATE KEY-----\\n",
            }
        ),
        FCM_SEND_TIMEOUT_SECONDS=10,
    )
    def test_valid_firebase_configuration_passes(self):
        output = StringIO()

        call_command("check_push_notification_readiness", stdout=output)

        self.assertIn("Firebase configuration ready", output.getvalue())

    @override_settings(
        PUSH_NOTIFICATIONS_ENABLED=True,
        FCM_PROJECT_ID="",
        FCM_SERVICE_ACCOUNT_JSON="not-json",
    )
    def test_invalid_firebase_configuration_fails(self):
        output = StringIO()

        with self.assertRaisesMessage(
            Exception,
            "Push notification readiness failed",
        ):
            call_command("check_push_notification_readiness", stdout=output)

        self.assertIn("configuration invalid", output.getvalue())
