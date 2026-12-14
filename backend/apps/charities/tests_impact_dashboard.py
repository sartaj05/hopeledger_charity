from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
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


class CharityImpactDashboardTests(APITestCase):
    def setUp(self):
        self.charity_user = User.objects.create_user(
            email="impact-dashboard-charity@example.com",
            username="impact-dashboard-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.donor = User.objects.create_user(
            email="impact-dashboard-donor@example.com",
            username="impact-dashboard-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Impact Dashboard Charity",
            registration_number="IMPACT-DASHBOARD-001",
            contact_person_name="Impact Owner",
            contact_email=self.charity_user.email,
            contact_phone="9876543210",
            address="Impact Road",
            city="Jaipur",
            state="Rajasthan",
            pincode="302001",
            mission="Testing charity impact reporting.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )
        self.campaign = CharityCampaign.objects.create(
            charity=self.charity,
            title="School kits",
            description="Fund school kits.",
            goal_amount=Decimal("1000.00"),
            collected_amount=Decimal("600.00"),
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )

    def test_charity_dashboard_returns_impact_metrics_and_campaign_rows(self):
        Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CAMPAIGN,
            campaign=self.campaign,
            amount=Decimal("600.00"),
            status=Donation.DonationStatus.SUCCESS,
            donated_at=timezone.now(),
        )
        update = CampaignImpactUpdate.objects.create(
            campaign=self.campaign,
            created_by=self.charity_user,
            title="First delivery",
            description="School kits were delivered.",
            milestone_label="Kits delivered",
            milestone_percent=100,
            amount_spent=Decimal("350.00"),
            is_published=True,
        )
        CampaignImpactAttachment.objects.create(
            impact_update=update,
            uploaded_by=self.charity_user,
            attachment_type=CampaignImpactAttachment.AttachmentType.PHOTO,
            file=SimpleUploadedFile("delivery.jpg", b"image", content_type="image/jpeg"),
            is_public=True,
            consent_status=CampaignImpactAttachment.ConsentStatus.CONFIRMED,
            consent_reference="CONSENT-001",
        )
        CampaignImpactAttachment.objects.create(
            impact_update=update,
            uploaded_by=self.charity_user,
            attachment_type=CampaignImpactAttachment.AttachmentType.EXPENSE_PROOF,
            file=SimpleUploadedFile("invoice.pdf", b"pdf", content_type="application/pdf"),
            is_public=False,
        )

        self.client.force_authenticate(user=self.charity_user)
        response = self.client.get(reverse("charities:charity_dashboard"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        impact = response.data["impact_dashboard"]
        self.assertEqual(impact["successful_donations"], 1)
        self.assertEqual(impact["unique_donors"], 1)
        self.assertEqual(impact["total_received_amount"], "600.00")
        self.assertEqual(impact["reported_spend"], "350.00")
        self.assertEqual(impact["published_updates"], 1)
        self.assertEqual(impact["milestones_completed"], 1)
        self.assertEqual(impact["public_photos"], 1)
        self.assertEqual(impact["expense_proofs"], 1)
        self.assertEqual(impact["campaigns"][0]["successful_donations"], 1)
        self.assertEqual(impact["campaigns"][0]["progress_percentage"], 60.0)

