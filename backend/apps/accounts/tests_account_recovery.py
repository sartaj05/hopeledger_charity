from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken

from .models import AccountRecoveryRequest, User, UserSession


class AccountRecoveryTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="recovery-donor@example.com",
            username="recovery-donor",
            password="OldStrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )

    def tearDown(self):
        cache.clear()
        super().tearDown()

    @override_settings(DEBUG=False)
    @patch("apps.accounts.views.send_mail")
    def test_recovery_request_is_generic_for_existing_and_unknown_email(self, send_mail):
        existing = self.client.post(
            "/api/accounts/account-recovery/request/",
            {"email": self.user.email},
            format="json",
        )
        self.assertEqual(existing.status_code, 200)
        self.assertEqual(
            existing.data,
            {"message": "If the account exists, a recovery link has been sent."},
        )

        cache.clear()
        unknown = self.client.post(
            "/api/accounts/account-recovery/request/",
            {"email": "unknown@example.com"},
            format="json",
        )
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(unknown.data, existing.data)
        self.assertTrue(send_mail.called)

    @override_settings(DEBUG=True)
    @patch("apps.accounts.views.send_mail")
    def test_confirmation_changes_password_invalidates_sessions_and_is_single_use(self, send_mail):
        login = self.client.post(
            "/api/accounts/login/",
            {"login": self.user.email, "password": "OldStrongPass123!"},
            format="json",
        )
        old_refresh = RefreshToken(login.data["tokens"]["refresh"])
        session = UserSession.objects.get(session_id=old_refresh["session_id"])

        request = self.client.post(
            "/api/accounts/account-recovery/request/",
            {"email": self.user.email},
            format="json",
        )
        self.assertEqual(request.status_code, 200)
        token = request.data["debug_recovery_token"]
        confirm_payload = {
            "token": token,
            "new_password": "Zx!9qL2@vN7#pR4",
            "confirm_password": "Zx!9qL2@vN7#pR4",
        }
        confirmation = self.client.post(
            "/api/accounts/account-recovery/confirm/",
            confirm_payload,
            format="json",
        )

        self.assertEqual(confirmation.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Zx!9qL2@vN7#pR4"))
        session.refresh_from_db()
        self.assertIsNotNone(session.revoked_at)
        self.assertTrue(
            BlacklistedToken.objects.filter(token__jti=old_refresh["jti"]).exists()
        )
        self.assertIsNotNone(AccountRecoveryRequest.objects.get().used_at)

        replay = self.client.post(
            "/api/accounts/account-recovery/confirm/",
            confirm_payload,
            format="json",
        )
        self.assertEqual(replay.status_code, 400)
        self.assertEqual(send_mail.call_count, 1)

    @override_settings(DEBUG=True)
    @patch("apps.accounts.views.send_mail")
    def test_password_policy_is_checked_before_recovery_completion(self, send_mail):
        request = self.client.post(
            "/api/accounts/account-recovery/request/",
            {"email": self.user.email},
            format="json",
        )
        response = self.client.post(
            "/api/accounts/account-recovery/confirm/",
            {
                "token": request.data["debug_recovery_token"],
                "new_password": "password",
                "confirm_password": "password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(self.user.check_password("OldStrongPass123!"))
        self.assertIsNone(AccountRecoveryRequest.objects.get().used_at)
