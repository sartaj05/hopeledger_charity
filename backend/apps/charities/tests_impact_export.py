from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.donations.models import Donation

from .models import (
    CampaignImpactAttachment,
    CampaignImpactUpdate,
    CharityCampaign,
    CharityOrganization,
)


class PublicCharityImpactExportTests(APITestCase):
    def setUp(self):
        charity_user = User.objects.create_user(
            email="impact-export-charity@example.com",
            username="impact-export-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        donor = User.objects.create_user(
            email="impact-export-donor@example.com",
            username="impact-export-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Public Impact Export Charity",
            registration_number="IMPACT-EXPORT-001",
            contact_person_name="Impact Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="Impact Road",
            city="Jaipur",
            state="Rajasthan",
            pincode="302001",
            mission="Testing public impact exports",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )
        self.campaign = CharityCampaign.objects.create(
            charity=self.charity,
            title="Public school kits",
            description="A public impact campaign.",
            goal_amount=Decimal("1000.00"),
            collected_amount=Decimal("600.00"),
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )
        Donation.objects.create(
            donor=donor,
            donation_type=Donation.DonationType.CAMPAIGN,
            campaign=self.campaign,
            amount=Decimal("600.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        update = CampaignImpactUpdate.objects.create(
            campaign=self.campaign,
            created_by=charity_user,
            title="Kits delivered",
            description="Public update with aggregate results.",
            milestone_label="Delivery complete",
            milestone_percent=100,
            amount_spent=Decimal("350.00"),
            is_published=True,
        )
        CampaignImpactAttachment.objects.create(
            impact_update=update,
            uploaded_by=charity_user,
            attachment_type=CampaignImpactAttachment.AttachmentType.PHOTO,
            file=SimpleUploadedFile("public.jpg", b"image", content_type="image/jpeg"),
            is_public=True,
            consent_status=CampaignImpactAttachment.ConsentStatus.CONFIRMED,
        )
        CampaignImpactAttachment.objects.create(
            impact_update=update,
            uploaded_by=charity_user,
            attachment_type=CampaignImpactAttachment.AttachmentType.EXPENSE_PROOF,
            file=SimpleUploadedFile("private-proof.pdf", b"pdf", content_type="application/pdf"),
            is_public=False,
        )

    def test_public_export_contains_aggregate_rows_but_not_private_proof(self):
        response = self.client.get(
            reverse(
                "charities:public_charity_impact_report_export",
                kwargs={"pk": self.charity.id},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", response["Content-Type"])
        self.assertIn("total_received_amount", response.content.decode())
        self.assertIn("Kits delivered", response.content.decode())
        self.assertNotIn("private-proof.pdf", response.content.decode())

    def test_unapproved_charity_has_no_public_export(self):
        self.charity.is_verified = False
        self.charity.save(update_fields=["is_verified", "updated_at"])

        response = self.client.get(
            reverse(
                "charities:public_charity_impact_report_export",
                kwargs={"pk": self.charity.id},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
