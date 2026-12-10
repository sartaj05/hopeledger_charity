from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.charities.models import CharityCampaign, CharityOrganization
from apps.donations.models import Donation, RefundRequest

from .models import FraudAlert
from .services import scan_donation_for_fraud, scan_refund_for_fraud


class FraudRiskScoringTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="risk-user@example.com",
            username="risk-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.user,
            organization_name="Risk Test Charity",
            registration_number="RISK-001",
            contact_person_name="Risk Contact",
            contact_email="risk-charity@example.com",
            contact_phone="9876543210",
            address="1 Test Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Testing risk controls",
        )
        self.campaign = CharityCampaign.objects.create(
            charity=self.charity,
            title="Risk Test Campaign",
            description="Testing duplicate donations",
            goal_amount=Decimal("100000.00"),
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )

    def _donation(self, **overrides):
        values = {
            "donor": self.user,
            "donation_type": Donation.DonationType.CAMPAIGN,
            "campaign": self.campaign,
            "amount": Decimal("1000.00"),
            "status": Donation.DonationStatus.SUCCESS,
        }
        values.update(overrides)
        return Donation.objects.create(**values)

    def test_duplicate_and_foreign_source_signals_are_scored(self):
        first = self._donation()
        second = self._donation()

        alerts = scan_donation_for_fraud(second)
        self.assertIn(
            FraudAlert.AlertType.DUPLICATE_DONATION,
            {alert.alert_type for alert in alerts},
        )

        foreign = self._donation(
            donor_country_code="US",
            donor_source_classification=Donation.SourceClassification.FOREIGN,
        )
        foreign_alerts = scan_donation_for_fraud(foreign)
        foreign_alert = next(
            alert
            for alert in foreign_alerts
            if alert.alert_type == FraudAlert.AlertType.FOREIGN_SOURCE_ANOMALY
        )
        self.assertEqual(foreign_alert.risk_band, "CRITICAL")
        self.assertNotEqual(first.id, second.id)

    def test_unusual_refund_activity_is_scored(self):
        first_donation = self._donation()
        second_donation = self._donation(amount=Decimal("26000.00"))
        now = timezone.now()
        first_refund = RefundRequest.objects.create(
            donation=first_donation,
            requester=self.user,
            reason="Duplicate charge was confirmed.",
            status=RefundRequest.Status.COMPLETED,
            processed_at=now,
        )
        RefundRequest.objects.create(
            donation=second_donation,
            requester=self.user,
            reason="Duplicate charge was confirmed.",
            status=RefundRequest.Status.COMPLETED,
            processed_at=now,
        )

        alerts = scan_refund_for_fraud(first_refund)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].alert_type, FraudAlert.AlertType.UNUSUAL_REFUND)
