from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User


class ProductionReadinessApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="launch-cockpit@example.com",
            username="launch-cockpit",
            password="StrongPass123!",
        )

    def test_superadmin_can_read_launch_cockpit(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(reverse("dashboard:production_readiness"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("ready", response.data)
        self.assertIn("checks", response.data)
        self.assertTrue(response.data["checks"])
