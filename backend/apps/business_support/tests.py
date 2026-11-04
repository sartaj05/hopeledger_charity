from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import SupportTicket


class SupportTicketApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="support-user@example.com",
            username="support-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.admin = User.objects.create_superuser(
            email="support-admin@example.com",
            username="support-admin",
            password="StrongPass123!",
        )

    def test_user_can_create_and_list_own_ticket(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            reverse("business_support:my_tickets"),
            {
                "category": SupportTicket.Category.PAYMENT,
                "subject": "Payment is pending",
                "description": "My bank was debited but the donation is still pending.",
                "priority": SupportTicket.Priority.HIGH,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], SupportTicket.Status.OPEN)
        response = self.client.get(reverse("business_support:my_tickets"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(len(response.data["results"]), 1)

    def test_superadmin_can_update_ticket_status(self):
        ticket = SupportTicket.objects.create(
            requester=self.user,
            category=SupportTicket.Category.FRAUD,
            subject="Suspicious request",
            description="Please review this activity.",
        )
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            reverse(
                "business_support:admin_ticket_update",
                kwargs={"pk": ticket.id},
            ),
            {
                "status": SupportTicket.Status.RESOLVED,
                "resolution_note": "Reviewed and resolved.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, SupportTicket.Status.RESOLVED)
        self.assertEqual(ticket.assigned_to, self.admin)
        self.assertIsNotNone(ticket.resolved_at)

# Create your tests here.
