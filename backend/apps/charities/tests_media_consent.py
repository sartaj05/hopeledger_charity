from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import (
    CampaignImpactAttachment,
    CampaignImpactUpdate,
    CharityCampaign,
    CharityOrganization,
    MediaTakedownRequest,
)


@override_settings(ADMIN_STEP_UP_REQUIRED=False)
class BeneficiaryMediaConsentApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="media-admin@example.com",
            username="media-admin",
            password="StrongPass123!",
        )
        charity_user = User.objects.create_user(
            email="media-charity@example.com",
            username="media-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Media Consent Charity",
            registration_number="MEDIA-CONSENT-001",
            contact_person_name="Media Contact",
            contact_email="media-contact@example.com",
            contact_phone="9876543210",
            address="Media office",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="A media consent test mission.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )
        campaign = CharityCampaign.objects.create(
            charity=charity,
            title="Consent campaign",
            description="A campaign with a public impact photo.",
            goal_amount="10000.00",
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )
        update = CampaignImpactUpdate.objects.create(
            campaign=campaign,
            created_by=charity_user,
            title="Delivery milestone",
            description="The first delivery was completed.",
            is_published=True,
        )
        self.attachment = CampaignImpactAttachment.objects.create(
            impact_update=update,
            uploaded_by=charity_user,
            attachment_type=CampaignImpactAttachment.AttachmentType.PHOTO,
            file=SimpleUploadedFile("beneficiary.jpg", b"photo bytes", content_type="image/jpeg"),
            caption="Beneficiary delivery photo",
            is_public=True,
            consent_status=CampaignImpactAttachment.ConsentStatus.CONFIRMED,
            consent_reference="CONSENT-2026-001",
        )

    def test_public_takedown_request_enters_review_and_removed_media_is_hidden(self):
        request_url = reverse(
            "charities:media_takedown_request",
            kwargs={"pk": self.attachment.id},
        )
        response = self.client.post(
            request_url,
            {
                "reason": "The beneficiary did not consent to this public photo.",
                "requester_email": "beneficiary-contact@example.com",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        takedown = MediaTakedownRequest.objects.get()
        self.assertEqual(takedown.status, MediaTakedownRequest.Status.OPEN)

        self.client.force_authenticate(user=self.admin)
        queue_response = self.client.get(reverse("charities:admin_media_takedown_list"))
        self.assertEqual(queue_response.status_code, status.HTTP_200_OK)
        self.assertEqual(queue_response.data["count"], 1)

        review_response = self.client.patch(
            reverse(
                "charities:admin_media_takedown_review",
                kwargs={"pk": takedown.id},
            ),
            {
                "status": MediaTakedownRequest.Status.REMOVED,
                "reviewer_note": "Removed after beneficiary consent concern was verified.",
            },
            format="json",
        )
        self.assertEqual(review_response.status_code, status.HTTP_200_OK)
        self.attachment.refresh_from_db()
        takedown.refresh_from_db()
        self.assertFalse(self.attachment.is_public)
        self.assertEqual(
            self.attachment.consent_status,
            CampaignImpactAttachment.ConsentStatus.WITHDRAWN,
        )
        self.assertEqual(takedown.status, MediaTakedownRequest.Status.REMOVED)

    def test_final_media_decision_requires_a_reviewer_note(self):
        takedown = MediaTakedownRequest.objects.create(
            attachment=self.attachment,
            reason="Please review this public beneficiary photo.",
        )
        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(
            reverse(
                "charities:admin_media_takedown_review",
                kwargs={"pk": takedown.id},
            ),
            {"status": MediaTakedownRequest.Status.DISMISSED, "reviewer_note": "No."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reviewer_note", response.data)
