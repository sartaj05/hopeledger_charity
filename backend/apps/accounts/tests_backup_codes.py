from unittest.mock import patch

from django.contrib.auth.hashers import check_password
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from .models import User, UserBackupCode, UserTwoFactorSettings


class DonorBackupCodeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        cache.clear()
        self.user = User.objects.create_user(
            email="backup-donor@example.com",
            username="backup-donor",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )
        UserTwoFactorSettings.objects.create(
            user=self.user,
            enabled=True,
        )
        self.client.force_authenticate(user=self.user)

    def tearDown(self):
        cache.clear()
        super().tearDown()

    def test_rotation_returns_codes_once_and_stores_only_hashes(self):
        response = self.client.post(
            "/api/accounts/2fa/backup-codes/rotate/",
            {"current_password": "StrongPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        codes = response.data["codes"]
        self.assertEqual(len(codes), 10)
        self.assertEqual(UserBackupCode.objects.filter(user=self.user).count(), 10)
        self.assertTrue(
            check_password(
                codes[0],
                UserBackupCode.objects.filter(user=self.user).first().code_hash,
            )
        )
        self.assertNotIn(codes[0], UserBackupCode.objects.values_list("code_hash", flat=True))

        status_response = self.client.get("/api/accounts/2fa/backup-codes/")
        self.assertEqual(status_response.status_code, 200)
        self.assertEqual(status_response.data["available"], 10)

    def test_rotation_requires_current_password(self):
        response = self.client.post(
            "/api/accounts/2fa/backup-codes/rotate/",
            {"current_password": "wrong-password"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(UserBackupCode.objects.filter(user=self.user).count(), 0)

    @patch("apps.accounts.views.send_mail")
    def test_backup_code_completes_login_and_cannot_be_reused(self, send_mail):
        rotate = self.client.post(
            "/api/accounts/2fa/backup-codes/rotate/",
            {"current_password": "StrongPass123!"},
            format="json",
        )
        backup_code = rotate.data["codes"][0]
        self.client.force_authenticate(user=None)

        login = self.client.post(
            "/api/accounts/login/",
            {"login": self.user.email, "password": "StrongPass123!"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        verify = self.client.post(
            "/api/accounts/2fa/verify/",
            {
                "challenge_token": login.data["challenge_token"],
                "backup_code": backup_code,
            },
            format="json",
        )
        self.assertEqual(verify.status_code, 200)
        self.assertIn("access", verify.data["tokens"])
        self.assertEqual(
            UserBackupCode.objects.filter(user=self.user, used_at__isnull=False).count(),
            1,
        )

        second_login = self.client.post(
            "/api/accounts/login/",
            {"login": self.user.email, "password": "StrongPass123!"},
            format="json",
        )
        replay = self.client.post(
            "/api/accounts/2fa/verify/",
            {
                "challenge_token": second_login.data["challenge_token"],
                "backup_code": backup_code,
            },
            format="json",
        )
        self.assertEqual(replay.status_code, 400)
