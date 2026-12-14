from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import User


class AdminMFATests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="admin@example.com",
            username="admin",
            password="StrongPass123!",
            role=User.UserRole.SUPERADMIN,
            is_active=True,
            is_verified=True,
        )
        self.target = User.objects.create_user(
            email="target@example.com",
            username="target",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
        )
        self.client.force_authenticate(user=self.admin)
        cache.clear()

    @override_settings(DEBUG=True, ADMIN_STEP_UP_REQUIRED=True)
    @patch("apps.accounts.views.send_mail")
    def test_admin_mfa_issues_single_use_step_up_token(self, send_mail):
        request_response = self.client.post(
            "/api/accounts/admin/mfa/request/",
            {"purpose": "block account"},
            format="json",
        )

        self.assertEqual(request_response.status_code, 200)
        self.assertTrue(send_mail.called)
        code = request_response.json()["debug_code"]

        verify_response = self.client.post(
            "/api/accounts/admin/mfa/verify/",
            {"code": code},
            format="json",
        )

        self.assertEqual(verify_response.status_code, 200)
        step_up_token = verify_response.json()["step_up_token"]
        block_response = self.client.post(
            f"/api/accounts/admin/users/{self.target.id}/block/",
            format="json",
            HTTP_X_ADMIN_STEP_UP_TOKEN=step_up_token,
        )
        self.assertEqual(block_response.status_code, 200)

        replay_response = self.client.post(
            f"/api/accounts/admin/users/{self.target.id}/unblock/",
            format="json",
            HTTP_X_ADMIN_STEP_UP_TOKEN=step_up_token,
        )
        self.assertEqual(replay_response.status_code, 403)
