from datetime import timedelta
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Donation


class DonorAnalyticsTests(APITestCase):
    def setUp(self):
        self.donor = User.objects.create_user(
            email="analytics-donor@example.com",
            username="analytics-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=self.donor)

    def _donation(self, *, amount, status_value, donated_at, **fields):
        return Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal(amount),
            status=status_value,
            donated_at=donated_at,
            **fields,
        )

    def test_returns_private_period_trends_mix_streak_and_receipts(self):
        now = timezone.now()
        current_month = now.replace(day=1, hour=12, minute=0, second=0, microsecond=0)
        previous_month = current_month - timedelta(days=1)
        first = self._donation(
            amount="100.00",
            status_value=Donation.DonationStatus.SUCCESS,
            donated_at=previous_month,
            tax_receipt_number="HL-ANALYTICS-1",
            tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.SENT,
        )
        self._donation(
            amount="200.00",
            status_value=Donation.DonationStatus.SUCCESS,
            donated_at=now,
            tax_receipt_number="HL-ANALYTICS-2",
            tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.PENDING,
        )
        self._donation(
            amount="25.00",
            status_value=Donation.DonationStatus.REFUNDED,
            donated_at=now,
        )

        response = self.client.get(
            reverse("donations:my_donor_analytics"),
            {"days": 365},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["overview"]["successful_count"], 2)
        self.assertEqual(response.data["overview"]["successful_amount"], "300.00")
        self.assertEqual(response.data["overview"]["average_amount"], "150.00")
        self.assertEqual(response.data["overview"]["refunded_amount"], "25.00")
        self.assertEqual(len(response.data["monthly_trend"]), 2)
        self.assertEqual(response.data["giving_streak"]["current_months"], 2)
        self.assertEqual(response.data["giving_streak"]["best_months"], 2)
        self.assertEqual(response.data["receipt_summary"], {
            "issued": 2,
            "sent": 1,
            "pending": 1,
            "failed": 0,
        })
        self.assertEqual(response.data["donation_mix"][0]["count"], 2)
        self.assertIn("REPEAT_DONOR", [item["code"] for item in response.data["segments"]])
        self.assertEqual(first.donor_id, self.donor.id)

    def test_donor_can_export_analytics_and_segments(self):
        now = timezone.now()
        self._donation(
            amount="125.00",
            status_value=Donation.DonationStatus.SUCCESS,
            donated_at=now,
        )

        response = self.client.get(
            reverse("donations:my_donor_analytics_export"),
            {"days": 30},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", response["Content-Type"])
        export = response.content.decode()
        self.assertIn("SUMMARY", export)
        self.assertIn("NEW_DONOR", export)

    def test_non_donor_roles_cannot_read_donor_analytics(self):
        admin = User.objects.create_superuser(
            email="analytics-admin@example.com",
            username="analytics-admin",
            password="StrongPass123!",
        )
        self.client.force_authenticate(user=admin)

        response = self.client.get(reverse("donations:my_donor_analytics"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
