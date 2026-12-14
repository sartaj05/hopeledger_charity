from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityCampaign, CharityOrganization
from apps.donations.models import Donation, DonationTransaction
from apps.donations.payouts import build_charity_payout_ledger
from apps.donations.services import mark_donation_successful_after_payment
from apps.notifications.models import Notification

from .models import FraudAlert, FraudRiskProfile, SettlementHold
from .services import scan_donation_for_fraud


class CompositeRiskProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="profile-donor@example.com",
            username="profile-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.user,
            organization_name="Profile Test Charity",
            registration_number="PROFILE-001",
            contact_person_name="Profile Contact",
            contact_email="profile-charity@example.com",
            contact_phone="9876543210",
            address="1 Test Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Testing composite risk profiles",
        )
        self.campaign = CharityCampaign.objects.create(
            charity=self.charity,
            title="Profile Test Campaign",
            description="Testing settlement holds",
            goal_amount=Decimal("100000.00"),
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )

    def create_donation(self, **overrides):
        values = {
            "donor": self.user,
            "donation_type": Donation.DonationType.CAMPAIGN,
            "campaign": self.campaign,
            "amount": Decimal("60000.00"),
            "status": Donation.DonationStatus.SUCCESS,
        }
        values.update(overrides)
        return Donation.objects.create(**values)

    def test_highest_signals_combine_and_create_settlement_hold(self):
        donation = self.create_donation(
            donor_country_code="US",
            donor_source_classification=Donation.SourceClassification.FOREIGN,
        )

        scan_donation_for_fraud(donation)

        profile = FraudRiskProfile.objects.get(donor=self.user)
        hold = SettlementHold.objects.get(donation=donation)
        self.assertEqual(profile.risk_score, 100)
        self.assertEqual(profile.status, FraudRiskProfile.Status.HOLD)
        self.assertGreaterEqual(profile.active_signal_count, 2)
        self.assertTrue(hold.is_blocking_settlement)
        self.assertEqual(hold.risk_profile_id, profile.id)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.user,
                notification_type=Notification.NotificationType.FRAUD_ALERT_CREATED,
                target_id=str(hold.id),
            ).exists()
        )

        ledger = build_charity_payout_ledger(charity=self.charity)
        self.assertEqual(ledger["results"][0]["settlement_status"], "FRAUD_HOLD")
        self.assertEqual(ledger["results"][0]["settlement_hold"]["id"], hold.id)

    def test_payment_confirmation_scores_before_settlement(self):
        donation = self.create_donation(status=Donation.DonationStatus.PENDING)
        DonationTransaction.objects.create(donation=donation)

        mark_donation_successful_after_payment(
            donation=donation,
            gateway_payment_id="pay_profile_1",
            gateway_signature="signature",
            raw_response={"status": "captured"},
        )

        self.assertTrue(
            SettlementHold.objects.filter(
                donation=donation,
                status=SettlementHold.Status.ACTIVE,
            ).exists()
        )


@override_settings(ADMIN_STEP_UP_REQUIRED=False)
class SettlementHoldReviewApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="profile-admin@example.com",
            username="profile-admin",
            password="StrongPass123!",
            role=User.UserRole.SUPERADMIN,
            is_staff=True,
            is_superuser=True,
            is_active=True,
            is_verified=True,
        )
        self.donor = User.objects.create_user(
            email="held-donor@example.com",
            username="held-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("60000.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        self.profile = FraudRiskProfile.objects.create(
            donor=self.donor,
            risk_score=85,
            status=FraudRiskProfile.Status.HOLD,
            active_signal_count=1,
            signal_summary=[{"alert_type": FraudAlert.AlertType.LARGE_DONATION}],
        )
        self.hold = SettlementHold.objects.create(
            donation=self.donation,
            donor=self.donor,
            risk_profile=self.profile,
            risk_score=85,
            reason="Composite risk score exceeded settlement threshold.",
            signals=self.profile.signal_summary,
        )

    def test_superadmin_can_list_profiles_and_release_hold(self):
        self.client.force_authenticate(user=self.admin)

        profiles = self.client.get(reverse("fraud:fraud_risk_profile_list"))
        self.assertEqual(profiles.status_code, status.HTTP_200_OK)
        self.assertEqual(profiles.data["results"][0]["risk_score"], 85)
        self.assertEqual(len(profiles.data["results"][0]["active_holds"]), 1)

        response = self.client.post(
            reverse("fraud:settlement_hold_review", kwargs={"pk": self.hold.id}),
            {"action": "RELEASE", "review_note": "Payment evidence verified."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["hold"]["status"], SettlementHold.Status.RELEASED)
        self.hold.refresh_from_db()
        self.assertEqual(self.hold.reviewed_by_id, self.admin.id)
        self.assertEqual(self.hold.review_note, "Payment evidence verified.")
