from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User


class EmailVerificationTests(TestCase):
    @override_settings(EMAIL_VERIFICATION_REQUIRED=True, DEBUG=True)
    @patch("apps.accounts.views.send_mail")
    def test_registration_requires_email_verification_before_login(self, send_mail):
        client = APIClient()
        registration = client.post(
            "/api/accounts/register/",
            {
                "username": "verified-donor",
                "email": "verified-donor@example.com",
                "role": User.UserRole.NORMAL_USER,
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(registration.status_code, 201)
        self.assertTrue(registration.data["requires_email_verification"])
        self.assertNotIn("tokens", registration.data)
        self.assertTrue(send_mail.called)

        user = User.objects.get(email="verified-donor@example.com")
        login_before_verification = client.post(
            "/api/accounts/login/",
            {"login": user.email, "password": "StrongPass123!"},
            format="json",
        )
        self.assertEqual(login_before_verification.status_code, 400)

        verification = client.post(
            "/api/accounts/email-verification/confirm/",
            {
                "uid": registration.data["debug_verification_uid"],
                "token": registration.data["debug_verification_token"],
            },
            format="json",
        )
        self.assertEqual(verification.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.is_verified)
        self.assertIn("tokens", verification.data)

    def test_password_change_blacklists_existing_refresh_tokens(self):
        user = User.objects.create_user(
            email="password-change@example.com",
            username="password-change",
            password="OldStrongPass123!",
            is_active=True,
            is_verified=True,
        )
        refresh = RefreshToken.for_user(user)
        client = APIClient()
        client.force_authenticate(user=user)

        response = client.post(
            "/api/accounts/password-change/",
            {
                "current_password": "OldStrongPass123!",
                "new_password": "NewStrongPass123!",
                "confirm_password": "NewStrongPass123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            BlacklistedToken.objects.filter(token__jti=refresh["jti"]).exists()
        )
