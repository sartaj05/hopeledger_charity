from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import HelpRequest


class HelpRequestApiTests(APITestCase):
    def test_normal_user_can_create_livelihood_request(self):
        user = User.objects.create_user(
            email="livelihood-user@example.com",
            username="livelihood-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
            role=User.UserRole.NORMAL_USER,
        )
        self.client.force_authenticate(user=user)

        response = self.client.post(
            reverse("help_requests:my_help_requests"),
            {
                "full_name": "Asha Verma",
                "phone_number": "9876543210",
                "city": "Noida",
                "state": "Uttar Pradesh",
                "pincode": "201301",
                "category": HelpRequest.RequestCategory.LIVELIHOOD,
                "title": "Support for a tailoring shop",
                "reason": (
                    "Requesting a sewing machine and starter materials to open "
                    "a small tailoring shop and earn a stable income."
                ),
                "required_amount": "45000.00",
                "is_urgent": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        help_request = HelpRequest.objects.get(id=response.data["id"])
        self.assertEqual(
            help_request.category,
            HelpRequest.RequestCategory.LIVELIHOOD,
        )
