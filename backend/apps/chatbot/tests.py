from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.business_support.models import SupportTicket


class ChatbotApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="chatbot-user@example.com",
            username="chatbot-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=self.user)

    def test_chatbot_answers_from_approved_payment_mode(self):
        response = self.client.post(
            reverse("chatbot:ask"),
            {"message": "Can I make a recurring payment?"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["intent"], "RECURRING_PAYMENTS")
        self.assertIn("disabled", response.data["reply"])
        self.assertIsNone(response.data["ticket_id"])

    def test_chatbot_can_escalate_without_storing_normal_chat_history(self):
        response = self.client.post(
            reverse("chatbot:ask"),
            {
                "message": "My donation refund is still pending.",
                "create_ticket": True,
                "ticket_category": SupportTicket.Category.PAYMENT,
                "ticket_priority": SupportTicket.Priority.HIGH,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(response.data["ticket_id"])
        ticket = SupportTicket.objects.get(pk=response.data["ticket_id"])
        self.assertEqual(ticket.requester, self.user)
        self.assertEqual(ticket.category, SupportTicket.Category.PAYMENT)
        self.assertIn("refund", ticket.description.lower())
