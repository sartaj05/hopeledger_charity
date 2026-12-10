from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Donation


class ReceiptDeliveryTrackingTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="receipt-admin@example.com",
            username="receipt-admin",
            password="StrongPass123!",
        )
        self.donor = User.objects.create_user(
            email="receipt-donor@example.com",
            username="receipt-donor",
            password="StrongPass123!",
        )
        self.donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("300.00"),
            status=Donation.DonationStatus.SUCCESS,
            tax_receipt_number="HL-2026-RECEIPT",
            tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.FAILED,
            tax_receipt_delivery_attempts=2,
            tax_receipt_delivery_error="SMTP temporarily unavailable",
        )

    def test_donor_can_queue_receipt_resend_and_admin_can_track_and_retry(self):
        self.client.force_authenticate(user=self.donor)
        response = self.client.get(
            reverse("donations:my_receipt_delivery_status", kwargs={"pk": self.donation.id})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["delivery_status"], Donation.TaxReceiptDeliveryStatus.FAILED)
        response = self.client.post(
            reverse("donations:my_receipt_delivery_retry", kwargs={"pk": self.donation.id}),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["delivery_status"], Donation.TaxReceiptDeliveryStatus.PENDING)

        self.client.force_authenticate(user=self.admin)
        response = self.client.get(reverse("donations:admin_receipt_delivery"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["pending"], 1)
        response = self.client.post(
            reverse("donations:admin_receipt_delivery_retry", kwargs={"pk": self.donation.id}),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.donation.refresh_from_db()
        self.assertEqual(self.donation.tax_receipt_delivery_status, Donation.TaxReceiptDeliveryStatus.PENDING)
