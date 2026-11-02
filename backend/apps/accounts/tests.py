from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User


class AccountApiTests(APITestCase):
    def test_normal_user_can_register_and_receives_tokens(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "donor1",
                "email": "donor1@example.com",
                "role": User.UserRole.NORMAL_USER,
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("tokens", response.data)
        self.assertTrue(response.data["user"]["is_verified"])
        self.assertTrue(User.objects.get(email="donor1@example.com").is_active)

    def test_login_rejects_invalid_password(self):
        User.objects.create_user(
            email="donor2@example.com",
            username="donor2",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )

        response = self.client.post(
            reverse("accounts:login"),
            {"login": "donor2@example.com", "password": "wrong-password"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("message", response.data)

    def test_registration_rejects_invalid_mobile_number(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "invalidphone",
                "email": "invalidphone@example.com",
                "phone_number": "1234567890",
                "role": User.UserRole.NORMAL_USER,
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("phone_number", response.data)
