from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Incident, IncidentEscalation


class IncidentConsoleApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="incident-admin@example.com",
            username="incident-admin",
            password="StrongPass123!",
        )
        self.user = User.objects.create_user(
            email="incident-user@example.com",
            username="incident-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=self.admin)

    def test_admin_can_open_acknowledge_escalate_and_resolve_incident(self):
        response = self.client.post(
            reverse("dashboard:incident_list"),
            {
                "incident_key": "PAYMENT-WEBHOOK-2026-001",
                "title": "Webhook backlog",
                "summary": "Payment webhooks are not draining.",
                "severity": Incident.Severity.HIGH,
                "runbook_url": "https://runbooks.example/payments/webhooks",
                "runbook_steps": ["Check queue depth", "Replay one event safely"],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        incident_id = response.data["id"]
        self.assertEqual(response.data["status"], Incident.Status.OPEN)

        acknowledge = self.client.patch(
            reverse("dashboard:incident_detail", kwargs={"pk": incident_id}),
            {"status": Incident.Status.ACKNOWLEDGED},
            format="json",
        )
        self.assertEqual(acknowledge.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(acknowledge.data["acknowledged_at"])

        escalation = self.client.post(
            reverse(
                "dashboard:incident_escalation_list",
                kwargs={"incident_id": incident_id},
            ),
            {
                "level": 2,
                "channel": IncidentEscalation.Channel.INTERNAL,
                "target": "payments-oncall",
                "note": "Escalated after the first runbook step.",
            },
            format="json",
        )
        self.assertEqual(escalation.status_code, status.HTTP_201_CREATED)
        self.assertEqual(escalation.data["level"], 2)

        resolved = self.client.patch(
            reverse("dashboard:incident_detail", kwargs={"pk": incident_id}),
            {
                "status": Incident.Status.RESOLVED,
                "resolution_note": "Queue drained and replay verified.",
            },
            format="json",
        )
        self.assertEqual(resolved.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(resolved.data["resolved_at"])

    def test_normal_user_cannot_open_incident(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("dashboard:incident_list"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
