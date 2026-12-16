from io import StringIO
import csv

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import (
    CampaignImpactAttachment,
    CampaignImpactUpdate,
    CharityCampaign,
    CharityOrganization,
)


@override_settings(ADMIN_STEP_UP_REQUIRED=False)
class BeneficiaryConsentTimelineTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="consent-timeline-admin@example.com",
            username="consent-timeline-admin",
            password="StrongPass123!",
        )
        self.charity_user = User.objects.create_user(
            email="consent-timeline-charity@example.com",
            username="consent-timeline-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.donor = User.objects.create_user(
            email="consent-timeline-donor@example.com",
            username="consent-timeline-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Consent Timeline Charity",
            registration_number="CONSENT-TIMELINE-001",
            contact_person_name="Consent Contact",
            contact_email=self.charity_user.email,
            contact_phone="9876543210",
            address="Consent office",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="Track beneficiary consent evidence.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )
        self.campaign = CharityCampaign.objects.create(
            charity=charity,
            title="Consent timeline campaign",
            description="A campaign with documented consent.",
            goal_amount="10000.00",
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )
        update = CampaignImpactUpdate.objects.create(
            campaign=self.campaign,
            created_by=self.charity_user,
            title="Beneficiary milestone",
            description="A consented update.",
            is_published=True,
        )
        self.attachment = CampaignImpactAttachment.objects.create(
            impact_update=update,
            uploaded_by=self.charity_user,
            attachment_type=CampaignImpactAttachment.AttachmentType.PHOTO,
            file=SimpleUploadedFile("consent.jpg", b"photo bytes", content_type="image/jpeg"),
            caption="Consented beneficiary photo",
            is_public=True,
            consent_status=CampaignImpactAttachment.ConsentStatus.CONFIRMED,
            consent_reference="CONSENT-TIMELINE-001",
        )

    def test_charity_can_export_consent_timeline_with_takedown_history(self):
        takedown = self.client.post(
            reverse(
                "charities:media_takedown_request",
                kwargs={"pk": self.attachment.id},
            ),
            {
                "reason": "The beneficiary requested removal of this photo.",
                "requester_email": "beneficiary@example.com",
            },
            format="json",
        )
        self.assertEqual(takedown.status_code, status.HTTP_201_CREATED)
        takedown_id = takedown.data["request_id"]

        self.client.force_authenticate(user=self.admin)
        review = self.client.patch(
            reverse(
                "charities:admin_media_takedown_review",
                kwargs={"pk": takedown_id},
            ),
            {
                "status": "REMOVED",
                "reviewer_note": "Consent withdrawal was verified and media was removed.",
            },
            format="json",
        )
        self.assertEqual(review.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=self.charity_user)
        response = self.client.get(
            reverse(
                "charities:beneficiary_consent_timeline_export",
                kwargs={"campaign_id": self.campaign.id},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        rows = list(csv.DictReader(StringIO(response.content.decode("utf-8"))))
        event_types = {row["Event Type"] for row in rows}
        self.assertIn("CONSENT_RECORDED", event_types)
        self.assertIn("TAKEDOWN_REQUESTED", event_types)
        self.assertIn("TAKEDOWN_REVIEWED", event_types)
        self.assertIn("CONSENT-TIMELINE-001", response.content.decode("utf-8"))
        self.assertIn("WITHDRAWN", response.content.decode("utf-8"))
        self.assertNotIn("consent.jpg", response.content.decode("utf-8"))

    def test_donor_cannot_export_private_consent_timeline(self):
        self.client.force_authenticate(user=self.donor)
        response = self.client.get(
            reverse(
                "charities:beneficiary_consent_timeline_export",
                kwargs={"campaign_id": self.campaign.id},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
