from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import PhoneVerificationCode, User
from .sms import SMSDeliveryError


class PhoneDeliveryFallbackTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="sms-donor@example.com",
            username="sms-donor",
            password="StrongPass123!",
            phone_number="9876543210",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=self.user)

    def tearDown(self):
        cache.clear()
        super().tearDown()

    @override_settings(SMS_PROVIDER="HTTP", SMS_PROVIDER_URL="https://sms.example.test")
    @patch("apps.accounts.views.send_mail")
    @patch("apps.accounts.views.send_sms", side_effect=SMSDeliveryError("provider down"))
    def test_sms_failure_falls_back_to_email(self, send_sms, send_mail):
        response = self.client.post(
            "/api/accounts/phone/request/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["delivery_channels"], ["email"])
        self.assertTrue(response.data["fallback_used"])
        self.assertTrue(send_sms.called)
        self.assertTrue(send_mail.called)
        self.assertEqual(
            PhoneVerificationCode.objects.get(user=self.user).delivery_channels,
            ["email"],
        )

    @override_settings(SMS_PROVIDER="CONSOLE")
    @patch("apps.accounts.views.send_mail")
    @patch("apps.accounts.views.send_sms", return_value="console")
    def test_successful_sms_does_not_send_fallback_email(self, send_sms, send_mail):
        response = self.client.post(
            "/api/accounts/phone/request/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["delivery_channels"], ["sms"])
        self.assertFalse(response.data["fallback_used"])
        self.assertTrue(send_sms.called)
        self.assertFalse(send_mail.called)

    @override_settings(SMS_PROVIDER="HTTP", SMS_PROVIDER_URL="https://sms.example.test")
    @patch("apps.accounts.views.send_sms")
    @patch("apps.accounts.views.send_mail")
    def test_user_can_explicitly_request_email_delivery(self, send_mail, send_sms):
        response = self.client.post(
            "/api/accounts/phone/request/",
            {"delivery_method": "EMAIL"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["delivery_channels"], ["email"])
        self.assertFalse(send_sms.called)
        self.assertTrue(send_mail.called)
