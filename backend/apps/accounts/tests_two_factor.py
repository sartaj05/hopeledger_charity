from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import User, UserTwoFactorSettings


class DonorTwoFactorTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="two-factor-donor@example.com",
            username="two-factor-donor",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )
        cache.clear()

    @override_settings(DEBUG=True, DONOR_2FA_ENABLED=True)
    @patch("apps.accounts.views.send_mail")
    def test_donor_can_enable_email_two_factor(self, send_mail):
        self.client.force_authenticate(user=self.user)
        request = self.client.post(
            "/api/accounts/2fa/request/",
            {"purpose": "ENABLE"},
            format="json",
        )

        self.assertEqual(request.status_code, 200)
        self.assertTrue(send_mail.called)
        verify = self.client.post(
            "/api/accounts/2fa/verify/",
            {
                "challenge_token": request.data["challenge_token"],
                "code": request.data["debug_code"],
            },
            format="json",
        )

        self.assertEqual(verify.status_code, 200)
        self.assertTrue(verify.data["enabled"])
        self.assertTrue(
            UserTwoFactorSettings.objects.get(user=self.user).enabled
        )

    @override_settings(DEBUG=True, DONOR_2FA_ENABLED=True)
    @patch("apps.accounts.views.send_mail")
    def test_enabled_donor_login_requires_and_accepts_second_factor(self, send_mail):
        UserTwoFactorSettings.objects.create(
            user=self.user,
            method=UserTwoFactorSettings.Method.EMAIL_OTP,
            enabled=True,
        )
        self.client.force_authenticate(user=None)

        login = self.client.post(
            "/api/accounts/login/",
            {"login": self.user.email, "password": "StrongPass123!"},
            format="json",
        )

        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.data["requires_two_factor"])
        self.assertNotIn("tokens", login.data)
        self.assertTrue(send_mail.called)

        verified = self.client.post(
            "/api/accounts/2fa/verify/",
            {
                "challenge_token": login.data["challenge_token"],
                "code": login.data["debug_code"],
            },
            format="json",
        )

        self.assertEqual(verified.status_code, 200)
        self.assertIn("access", verified.data["tokens"])

    @override_settings(DEBUG=True)
    @patch("apps.accounts.views.send_mail")
    def test_disabling_two_factor_requires_current_password(self, send_mail):
        UserTwoFactorSettings.objects.create(user=self.user, enabled=True)
        self.client.force_authenticate(user=self.user)
        request = self.client.post(
            "/api/accounts/2fa/request/",
            {"purpose": "DISABLE"},
            format="json",
        )

        self.assertEqual(request.status_code, 200)
        response = self.client.post(
            "/api/accounts/2fa/verify/",
            {
                "challenge_token": request.data["challenge_token"],
                "code": request.data["debug_code"],
                "current_password": "wrong-password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(UserTwoFactorSettings.objects.get(user=self.user).enabled)
