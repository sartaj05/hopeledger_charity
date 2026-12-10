from datetime import timedelta

from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.notifications.models import Notification

from .models import SupportTicket


class GrievanceSLATests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="sla-user@example.com",
            username="sla-user",
            password="StrongPass123!",
        )
        self.admin = User.objects.create_superuser(
            email="sla-admin@example.com",
            username="sla-admin",
            password="StrongPass123!",
        )

    @override_settings(GRIEVANCE_SLA_HOURS_HIGH=2)
    def test_ticket_exposes_sla_and_admin_report(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            reverse("business_support:my_tickets"),
            {
                "category": SupportTicket.Category.PAYMENT,
                "subject": "Payment complaint",
                "description": "Payment requires review.",
                "priority": SupportTicket.Priority.HIGH,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(response.data["sla_due_at"])
        self.assertEqual(response.data["sla_status"], "ON_TRACK")

        self.client.force_authenticate(user=self.admin)
        response = self.client.get(reverse("business_support:admin_sla_report"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["total"], 1)
        self.assertEqual(len(response.data["officers"]), 1)

    def test_escalation_command_marks_overdue_ticket_and_notifies_admin(self):
        ticket = SupportTicket.objects.create(
            requester=self.user,
            category=SupportTicket.Category.FRAUD,
            subject="Overdue grievance",
            description="Needs escalation.",
            sla_due_at=timezone.now() - timedelta(hours=1),
        )
        call_command("escalate_grievances")
        ticket.refresh_from_db()
        self.assertIsNotNone(ticket.escalated_at)
        self.assertEqual(ticket.escalation_level, 1)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.admin,
                title="Grievance SLA breached",
            ).exists()
        )
