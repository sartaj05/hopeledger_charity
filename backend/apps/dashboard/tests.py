from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.donations.models import Donation


class PublicImpactReportTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="impact-donor@example.com",
            username="impact-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )

    def test_public_impact_report_returns_aggregate_successful_donation_metrics(self):
        Donation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.HELP_REQUEST,
            amount=Decimal("125.00"),
            status=Donation.DonationStatus.SUCCESS,
            donated_at=timezone.now(),
        )
        Donation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.CAMPAIGN,
            amount=Decimal("75.00"),
            status=Donation.DonationStatus.PENDING,
        )

        response = self.client.get("/api/dashboard/impact/?days=30")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["period_days"], 30)
        self.assertEqual(response.data["overview"]["successful_donations"], 1)
        self.assertEqual(response.data["overview"]["total_amount"], Decimal("125.00"))
        self.assertEqual(response.data["overview"]["donors_reached"], 1)
        self.assertEqual(
            response.data["donation_type_breakdown"][0]["type"],
            Donation.DonationType.HELP_REQUEST,
        )

    def test_invalid_period_falls_back_to_one_year(self):
        response = self.client.get("/api/dashboard/impact/?days=12")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["period_days"], 365)
