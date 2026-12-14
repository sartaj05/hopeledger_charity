from django.urls import reverse
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import CampaignContentReport, CharityCampaign, CharityOrganization


@override_settings(ADMIN_STEP_UP_REQUIRED=False)
class CampaignModerationApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="moderation-admin@example.com",
            username="moderation-admin",
            password="StrongPass123!",
        )
        self.reporter = User.objects.create_user(
            email="moderation-reporter@example.com",
            username="moderation-reporter",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )
        charity_user = User.objects.create_user(
            email="moderation-charity@example.com",
            username="moderation-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Moderation Charity",
            registration_number="MODERATION-001",
            contact_person_name="Review Contact",
            contact_email="review-contact@example.com",
            contact_phone="9876543210",
            address="Review office",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="A public campaign mission.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )
        self.campaign = CharityCampaign.objects.create(
            charity=charity,
            title="Moderation campaign",
            description="A campaign that can be reported by the public.",
            goal_amount="10000.00",
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )

    def test_public_report_is_throttled_by_contract_and_duplicate_user_reports_are_blocked(self):
        report_url = reverse(
            "charities:campaign_content_report",
            kwargs={"pk": self.campaign.id},
        )
        response = self.client.post(
            report_url,
            {"reason": "MISLEADING", "details": "The campaign information is not clear."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        report = CampaignContentReport.objects.get()
        self.assertIsNone(report.reported_by)
        self.assertEqual(report.status, CampaignContentReport.Status.OPEN)

        self.client.force_authenticate(user=self.reporter)
        first = self.client.post(
            report_url,
            {"reason": "FRAUD", "details": "The payment request appears suspicious."},
            format="json",
        )
        duplicate = self.client.post(
            report_url,
            {"reason": "FRAUD", "details": "The same concern remains unresolved."},
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(duplicate.status_code, status.HTTP_409_CONFLICT)

    def test_admin_can_review_and_take_down_a_reported_campaign(self):
        report = CampaignContentReport.objects.create(
            campaign=self.campaign,
            reported_by=self.reporter,
            reason=CampaignContentReport.Reason.HARMFUL,
            details="This campaign needs a safety review before it remains public.",
        )
        list_response = self.client.get(
            reverse("charities:admin_campaign_content_reports")
        )
        self.assertEqual(list_response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.admin)
        list_response = self.client.get(
            reverse("charities:admin_campaign_content_reports"),
            {"status": "OPEN"},
        )
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data["count"], 1)

        review_response = self.client.patch(
            reverse(
                "charities:admin_campaign_content_report_review",
                kwargs={"pk": report.id},
            ),
            {
                "status": CampaignContentReport.Status.ACTIONED,
                "reviewer_note": "Campaign was taken down pending charity remediation.",
            },
            format="json",
        )
        self.assertEqual(review_response.status_code, status.HTTP_200_OK)
        self.campaign.refresh_from_db()
        report.refresh_from_db()
        self.assertEqual(report.status, CampaignContentReport.Status.ACTIONED)
        self.assertFalse(self.campaign.is_public)
        self.assertEqual(
            self.campaign.status,
            CharityCampaign.CampaignStatus.REJECTED,
        )

    def test_final_moderation_decision_requires_a_reviewer_note(self):
        report = CampaignContentReport.objects.create(
            campaign=self.campaign,
            reason=CampaignContentReport.Reason.OTHER,
            details="Please review the campaign information for policy compliance.",
        )
        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(
            reverse(
                "charities:admin_campaign_content_report_review",
                kwargs={"pk": report.id},
            ),
            {"status": CampaignContentReport.Status.DISMISSED, "reviewer_note": "No."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reviewer_note", response.data)
