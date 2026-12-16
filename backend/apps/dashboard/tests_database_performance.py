from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import DatabasePerformanceSample


class DatabasePerformanceDashboardTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="performance-admin@example.com",
            username="performance-admin",
            password="StrongPass123!",
        )
        self.officer = User.objects.create_user(
            email="performance-officer@example.com",
            username="performance-officer",
            password="StrongPass123!",
            role=User.UserRole.VERIFICATION_OFFICER,
            is_active=True,
            is_verified=True,
        )
        self.user = User.objects.create_user(
            email="performance-user@example.com",
            username="performance-user",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )

    def test_internal_operator_can_read_database_performance_aggregates(self):
        self.client.force_authenticate(user=self.officer)

        response = self.client.get(
            reverse("dashboard:database_performance"),
            {"hours": 24},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(response.data["overall"], {"HEALTHY", "DEGRADED", "CRITICAL"})
        self.assertEqual(response.data["database"]["alias"], "default")
        self.assertIn("latency_ms", response.data["current"])
        self.assertGreaterEqual(response.data["current"]["query_count"], 1)
        self.assertIn("p95", response.data["summary"]["latency_ms"])
        self.assertNotIn("sql", response.data)
        self.assertEqual(DatabasePerformanceSample.objects.count(), 1)

    def test_hours_parameter_is_bounded_and_validated(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            reverse("dashboard:database_performance"),
            {"hours": "not-a-number"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(DatabasePerformanceSample.objects.count(), 0)

    def test_normal_user_cannot_read_database_performance(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(reverse("dashboard:database_performance"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
