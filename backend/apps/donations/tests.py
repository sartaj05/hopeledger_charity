from decimal import Decimal

from django.urls import reverse
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.audit.models import AuditLog

from .models import Donation, DonationTransaction, PublicLedgerEntry
from .services import (
    mark_donation_successful_after_payment,
    verify_razorpay_signature,
)


class RazorpayPaymentTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="donor@example.com",
            username="donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.donation = Donation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("250.00"),
            status=Donation.DonationStatus.PENDING,
        )
        self.transaction = DonationTransaction.objects.create(
            donation=self.donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
            gateway_order_id="order_test_123",
        )
        self.client.force_authenticate(user=self.user)

    @override_settings(RAZORPAY_KEY_SECRET="test-secret")
    def test_signature_verification_accepts_only_matching_signature(self):
        import hashlib
        import hmac

        expected = hmac.new(
            b"test-secret",
            b"order_test_123|pay_test_123",
            hashlib.sha256,
        ).hexdigest()

        self.assertTrue(
            verify_razorpay_signature(
                order_id="order_test_123",
                payment_id="pay_test_123",
                signature=expected,
            )
        )
        self.assertFalse(
            verify_razorpay_signature(
                order_id="order_test_123",
                payment_id="pay_test_123",
                signature="invalid",
            )
        )

    @override_settings(RAZORPAY_KEY_SECRET="test-secret")
    def test_invalid_payment_signature_marks_donation_failed(self):
        response = self.client.post(
            reverse("donations:razorpay_payment_verify"),
            {
                "donation_id": self.donation.id,
                "razorpay_order_id": "order_test_123",
                "razorpay_payment_id": "pay_test_123",
                "razorpay_signature": "invalid",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.donation.refresh_from_db()
        self.assertEqual(self.donation.status, Donation.DonationStatus.FAILED)
        self.assertTrue(
            AuditLog.objects.filter(
                action_type=AuditLog.ActionType.PAYMENT_FAILED,
                target_id=str(self.donation.id),
            ).exists()
        )

    def test_successful_payment_updates_transaction_and_public_ledger(self):
        mark_donation_successful_after_payment(
            donation=self.donation,
            gateway_payment_id="pay_test_123",
            gateway_signature="signature",
            raw_response={"id": "pay_test_123"},
        )

        self.donation.refresh_from_db()
        self.transaction.refresh_from_db()
        self.assertEqual(self.donation.status, Donation.DonationStatus.SUCCESS)
        self.assertTrue(self.transaction.is_verified)
        self.assertEqual(
            PublicLedgerEntry.objects.get(donation=self.donation).amount,
            Decimal("250.00"),
        )
