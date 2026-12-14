from decimal import Decimal

from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityCampaign, CharityOrganization
from apps.donations.models import Donation
from apps.notifications.models import Notification

from .models import FraudRiskProfile, SettlementHold, SettlementHoldAppeal


@override_settings(ADMIN_STEP_UP_REQUIRED=False)
class SettlementHoldAppealApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="hold-appeal-admin@example.com",
            username="hold-appeal-admin",
            password="StrongPass123!",
            role=User.UserRole.SUPERADMIN,
            is_staff=True,
            is_superuser=True,
            is_active=True,
            is_verified=True,
        )
        self.donor = User.objects.create_user(
            email="hold-appeal-donor@example.com",
            username="hold-appeal-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        charity = CharityOrganization.objects.create(
            user=self.admin,
            organization_name="Hold Appeal Charity",
            registration_number="HOLD-APPEAL-001",
            contact_person_name="Appeal Contact",
            contact_email="hold-appeal-charity@example.com",
            contact_phone="9876543210",
            address="1 Appeal Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Testing settlement hold appeals",
        )
        campaign = CharityCampaign.objects.create(
            charity=charity,
            title="Hold Appeal Campaign",
            description="Testing settlement hold appeals",
            goal_amount=Decimal("100000.00"),
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )
        donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CAMPAIGN,
            campaign=campaign,
            amount=Decimal("60000.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        profile = FraudRiskProfile.objects.create(
            donor=self.donor,
            risk_score=85,
            status=FraudRiskProfile.Status.HOLD,
            active_signal_count=1,
            signal_summary=[{"code": "large_donation"}],
        )
        self.hold = SettlementHold.objects.create(
            donation=donation,
            donor=self.donor,
            risk_profile=profile,
            risk_score=85,
            reason="Settlement paused for review.",
            signals=profile.signal_summary,
        )

    def test_donor_can_submit_and_admin_can_review_hold_appeal(self):
        self.client.force_authenticate(user=self.donor)
        response = self.client.post(
            reverse(
                "fraud:settlement_hold_appeals",
                kwargs={"hold_id": self.hold.id},
            ),
            {"reason": "I can provide the source-of-funds documents."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        appeal_id = response.data["id"]
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.admin,
                title="Settlement hold appeal submitted",
            ).exists()
        )

        self.client.force_authenticate(user=self.admin)
        review = self.client.patch(
            reverse(
                "fraud:settlement_hold_appeal_detail",
                kwargs={"pk": appeal_id},
            ),
            {
                "status": SettlementHoldAppeal.Status.UNDER_REVIEW,
                "response": "Documents are now assigned to a reviewer.",
            },
            format="json",
        )

        self.assertEqual(review.status_code, status.HTTP_200_OK)
        self.assertEqual(review.data["status"], SettlementHoldAppeal.Status.UNDER_REVIEW)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.donor,
                title="Settlement hold appeal updated",
            ).exists()
        )

    def test_other_donor_cannot_submit_or_view_hold_appeal(self):
        other = User.objects.create_user(
            email="hold-appeal-other@example.com",
            username="hold-appeal-other",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=other)
        response = self.client.post(
            reverse(
                "fraud:settlement_hold_appeals",
                kwargs={"hold_id": self.hold.id},
            ),
            {"reason": "Not my hold."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
