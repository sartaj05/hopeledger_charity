from django.test import RequestFactory, TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityCampaign, CharityOrganization

from .models import AuditLog, ReviewAssignment
from .services import create_audit_log


class AuditLogServiceTests(TestCase):
    def test_refresh_deduplicates_read_only_view_events(self):
        user = User.objects.create_user(
            email="audit-refresh@example.com",
            username="audit-refresh",
            password="StrongPass123!",
        )
        request = RequestFactory().get("/api/notifications/")
        request.user = user

        first = create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.NOTIFICATION_LIST_VIEWED,
            target_model="Notification",
            target_display="Notification center",
            message="Notification list was viewed.",
        )
        second = create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.NOTIFICATION_LIST_VIEWED,
            target_model="Notification",
            target_display="Notification center",
            message="Notification list was viewed.",
        )

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(
            AuditLog.objects.filter(
                actor=user,
                action_type=AuditLog.ActionType.NOTIFICATION_LIST_VIEWED,
            ).count(),
            1,
        )

    def test_business_actions_are_not_deduplicated(self):
        user = User.objects.create_user(
            email="audit-business@example.com",
            username="audit-business",
            password="StrongPass123!",
        )
        request = RequestFactory().post("/api/help-requests/")
        request.user = user

        first = create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            target_model="HelpRequest",
            target_id="1",
            message="Help request was created.",
        )
        second = create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            target_model="HelpRequest",
            target_id="1",
            message="Help request was created.",
        )

        self.assertNotEqual(first.pk, second.pk)


class ReviewQueueApiTests(APITestCase):
    def setUp(self):
        self.reviewer = User.objects.create_user(
            email="queue-reviewer@example.com",
            username="queue-reviewer",
            password="StrongPass123!",
            role=User.UserRole.VERIFICATION_OFFICER,
            is_active=True,
            is_verified=True,
        )
        charity_user = User.objects.create_user(
            email="queue-charity@example.com",
            username="queue-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Queue Foundation",
            registration_number="QUEUE-NGO-001",
            contact_person_name="Queue Contact",
            contact_email="queue-contact@example.com",
            contact_phone="9876543210",
            address="Queue office",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="Review queue test charity",
            verification_status=CharityOrganization.VerificationStatus.PENDING,
        )
        self.campaign = CharityCampaign.objects.create(
            charity=charity,
            title="Queue campaign",
            description="Campaign waiting for review.",
            goal_amount="1000.00",
            status=CharityCampaign.CampaignStatus.PENDING,
        )
        self.client.force_authenticate(user=self.reviewer)

    def test_queue_materializes_pending_campaign_and_supports_assignment_and_sla(self):
        queue_url = reverse("audit:review_queue")
        response = self.client.get(queue_url, {"target_type": "CAMPAIGN"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        assignment_data = next(
            item
            for item in response.data["results"]
            if item["target_id"] == self.campaign.id
        )
        self.assertEqual(assignment_data["status"], ReviewAssignment.Status.QUEUED)
        self.assertFalse(assignment_data["is_overdue"])

        assignment_response = self.client.post(
            queue_url,
            {
                "target_type": "CAMPAIGN",
                "target_id": self.campaign.id,
                "assigned_to_id": self.reviewer.id,
                "priority": 5,
                "notes": "Review campaign evidence first.",
                "due_at": "2026-12-01T10:00:00Z",
            },
            format="json",
        )
        self.assertEqual(assignment_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            assignment_response.data["status"],
            ReviewAssignment.Status.IN_PROGRESS,
        )
        self.assertTrue(assignment_response.data["is_overdue"])
        self.assertEqual(assignment_response.data["assigned_to_email"], self.reviewer.email)

        detail_response = self.client.patch(
            reverse(
                "audit:review_assignment_detail",
                kwargs={"pk": assignment_response.data["id"]},
            ),
            {"status": ReviewAssignment.Status.COMPLETED},
            format="json",
        )
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertFalse(detail_response.data["is_overdue"])

        overdue_response = self.client.get(
            queue_url,
            {"target_type": "CAMPAIGN", "overdue": "true"},
        )
        self.assertEqual(overdue_response.status_code, status.HTTP_200_OK)
        self.assertEqual(overdue_response.data["results"], [])

    def test_bulk_rejection_processes_each_pending_record_and_completes_queue(self):
        response = self.client.post(
            reverse("audit:review_queue_bulk_action"),
            {
                "action": "REJECT",
                "items": [
                    {
                        "target_type": "CAMPAIGN",
                        "target_id": self.campaign.id,
                        "rejection_reason": "Add a clearer campaign budget.",
                    },
                    {
                        "target_type": "CHARITY",
                        "target_id": self.campaign.charity_id,
                        "rejection_reason": "Upload the missing registration proof.",
                    },
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["succeeded"], 2)
        self.assertEqual(response.data["summary"]["failed"], 0)
        self.campaign.refresh_from_db()
        self.campaign.charity.refresh_from_db()
        self.assertEqual(
            self.campaign.status,
            CharityCampaign.CampaignStatus.REJECTED,
        )
        self.assertEqual(
            self.campaign.charity.verification_status,
            CharityOrganization.VerificationStatus.REJECTED,
        )
        self.assertEqual(
            ReviewAssignment.objects.filter(
                target_id__in=[self.campaign.id, self.campaign.charity_id],
                status=ReviewAssignment.Status.COMPLETED,
            ).count(),
            2,
        )

    def test_bulk_rejection_requires_a_reason_for_every_item(self):
        response = self.client.post(
            reverse("audit:review_queue_bulk_action"),
            {
                "action": "REJECT",
                "items": [
                    {
                        "target_type": "CAMPAIGN",
                        "target_id": self.campaign.id,
                        "rejection_reason": "",
                    }
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("items", response.data)
