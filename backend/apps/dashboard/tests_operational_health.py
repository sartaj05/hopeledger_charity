from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User


class OperationalHealthApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="health-admin@example.com",
            username="health-admin",
            password="StrongPass123!",
        )
        self.officer = User.objects.create_user(
            email="health-officer@example.com",
            username="health-officer",
            password="StrongPass123!",
            role=User.UserRole.VERIFICATION_OFFICER,
            is_active=True,
            is_verified=True,
        )
        self.user = User.objects.create_user(
            email="health-user@example.com",
            username="health-user",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )

    def test_internal_operator_can_read_safe_health_snapshot(self):
        self.client.force_authenticate(user=self.officer)

        response = self.client.get(reverse("dashboard:operational_health"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(response.data["overall"], {"HEALTHY", "DEGRADED", "CRITICAL"})
        self.assertIn("database", {check["key"] for check in response.data["checks"]})
        self.assertIn("metrics", response.data)
        self.assertIn("thresholds", response.data)
        self.assertIn("alerts", response.data)

    @override_settings(OPERATIONS_ALERT_PENDING_APPROVALS=0)
    def test_thresholds_generate_escalation_alerts_without_mutating_data(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(reverse("dashboard:operational_health"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["alerts"])
        alert = response.data["alerts"][0]
        self.assertEqual(alert["code"], "PENDING_APPROVALS_BACKLOG")
        self.assertEqual(alert["threshold"], 0)

    def test_normal_user_cannot_read_operational_health(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(reverse("dashboard:operational_health"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
