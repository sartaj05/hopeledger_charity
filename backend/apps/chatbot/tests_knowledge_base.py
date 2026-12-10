from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.chatbot.models import ChatbotKnowledgeEntry


class ChatbotKnowledgeBaseApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="knowledge-admin@example.com",
            username="knowledge-admin",
            password="StrongPass123!",
            role=User.UserRole.SUPERADMIN,
            is_active=True,
            is_verified=True,
        )
        self.user = User.objects.create_user(
            email="knowledge-user@example.com",
            username="knowledge-user",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )

    def _draft_payload(self, version="1.0"):
        return {
            "intent": "PAYMENT_MODE",
            "version": version,
            "trigger_keywords": ["payment mode", "donation mode"],
            "response_english": "One-time donations follow the configured payment mode.",
            "response_hindi": "एक बार का दान निर्धारित भुगतान मोड के अनुसार होता है।",
            "suggested_actions": ["Open a payment support ticket"],
            "ticket_category": "PAYMENT",
            "ticket_priority": "MEDIUM",
            "requires_escalation": True,
            "priority": 20,
        }

    def test_superadmin_can_publish_and_chatbot_uses_hindi_answer(self):
        self.client.force_authenticate(user=self.admin)
        create_response = self.client.post(
            reverse("chatbot:admin_knowledge_base"),
            self._draft_payload(),
            format="json",
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)

        entry_id = create_response.data["id"]
        publish_response = self.client.post(
            reverse("chatbot:admin_knowledge_publish", args=[entry_id]),
            format="json",
        )
        self.assertEqual(publish_response.status_code, status.HTTP_200_OK)
        self.assertEqual(publish_response.data["status"], "PUBLISHED")

        self.client.force_authenticate(user=self.user)
        ask_response = self.client.post(
            reverse("chatbot:ask"),
            {"message": "What is the payment mode?", "language": "HI"},
            format="json",
        )
        self.assertEqual(ask_response.status_code, status.HTTP_200_OK)
        self.assertEqual(ask_response.data["intent"], "PAYMENT_MODE")
        self.assertIn("निर्धारित भुगतान मोड", ask_response.data["reply"])

    def test_publishing_new_version_archives_previous_version(self):
        self.client.force_authenticate(user=self.admin)
        first = self.client.post(
            reverse("chatbot:admin_knowledge_base"),
            self._draft_payload("1.0"),
            format="json",
        )
        second = self.client.post(
            reverse("chatbot:admin_knowledge_base"),
            self._draft_payload("2.0"),
            format="json",
        )
        self.client.post(
            reverse("chatbot:admin_knowledge_publish", args=[first.data["id"]]),
            format="json",
        )
        self.client.post(
            reverse("chatbot:admin_knowledge_publish", args=[second.data["id"]]),
            format="json",
        )
        self.assertEqual(
            ChatbotKnowledgeEntry.objects.get(pk=first.data["id"]).status,
            ChatbotKnowledgeEntry.Status.ARCHIVED,
        )
        self.assertEqual(
            ChatbotKnowledgeEntry.objects.get(pk=second.data["id"]).status,
            ChatbotKnowledgeEntry.Status.PUBLISHED,
        )

    def test_normal_user_cannot_manage_knowledge_base(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("chatbot:admin_knowledge_base"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
