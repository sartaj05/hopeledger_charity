from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from apps.accounts.models import User
from apps.charities.models import CharityCampaign, CharityOrganization
from apps.donations.models import Donation

from .models import FraudAlert


class AutomatedFraudRiskScanTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="automated-risk@example.com",
            username="automated-risk",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.user,
            organization_name="Automated Risk Charity",
            registration_number="AUTO-RISK-001",
            contact_person_name="Risk Contact",
            contact_email="auto-risk-charity@example.com",
            contact_phone="9876543210",
            address="1 Test Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Testing automated risk scans",
        )
        self.campaign = CharityCampaign.objects.create(
            charity=self.charity,
            title="Automated Risk Campaign",
            description="Testing scheduled fraud scoring",
            goal_amount=Decimal("100000.00"),
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )

    def create_donation(self, amount=Decimal("60000.00")):
        return Donation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.CAMPAIGN,
            campaign=self.campaign,
            amount=amount,
            status=Donation.DonationStatus.SUCCESS,
        )

    def test_command_scores_recent_activity_and_is_idempotent(self):
        self.create_donation()
        output = StringIO()

        call_command(
            "scan_fraud_risk",
            "--limit",
            "50",
            "--lookback-hours",
            "24",
            stdout=output,
        )

        self.assertEqual(
            FraudAlert.objects.filter(
                alert_type=FraudAlert.AlertType.LARGE_DONATION
            ).count(),
            1,
        )
        self.assertIn("donations=1", output.getvalue())
        self.assertIn("created_alerts=1", output.getvalue())

        output = StringIO()
        call_command("scan_fraud_risk", stdout=output)
        self.assertIn("created_alerts=0", output.getvalue())
        self.assertEqual(FraudAlert.objects.count(), 1)

    def test_dry_run_does_not_create_alerts(self):
        self.create_donation()
        output = StringIO()

        call_command("scan_fraud_risk", "--dry-run", stdout=output)

        self.assertEqual(FraudAlert.objects.count(), 0)
        self.assertIn("mode=dry-run", output.getvalue())
        self.assertIn("donations=1", output.getvalue())
        self.assertIn("created_alerts=0", output.getvalue())
