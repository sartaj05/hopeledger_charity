from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.charities.models import CharityOrganization

from .models import Donation


class DonationCheckoutIdempotencyTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="idempotent-donor@example.com",
            username="idempotent-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        charity_user = User.objects.create_user(
            email="idempotent-charity@example.com",
            username="idempotent-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Idempotency Test Charity",
            registration_number="IDEMPOTENCY-TEST-001",
            contact_person_name="Idempotency Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="1 Idempotency Road",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="Testing checkout replay protection.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            payment_merchant_account_id="acc_idempotency_test",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
        )
        self.client.force_authenticate(user=self.user)

    @override_settings(
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
        RAZORPAY_KEY_ID="test-key",
        RAZORPAY_KEY_SECRET="test-secret",
    )
    @patch("apps.donations.services.get_razorpay_client")
    def test_repeated_checkout_key_reuses_order_without_new_donation(self, get_client):
        get_client.return_value.order.create.return_value = {
            "id": "order_idempotent_123",
            "amount": 25000,
            "currency": "INR",
            "receipt": "generated",
            "status": "created",
        }
        payload = {
            "donation_type": Donation.DonationType.CHARITY,
            "charity_id": self.charity.id,
            "amount": "250.00",
        }

        first = self.client.post(
            reverse("donations:razorpay_order_create"),
            payload,
            format="json",
            HTTP_IDEMPOTENCY_KEY="checkout-123456",
        )
        second = self.client.post(
            reverse("donations:razorpay_order_create"),
            payload,
            format="json",
            HTTP_IDEMPOTENCY_KEY="checkout-123456",
        )

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data["donation"]["id"], second.data["donation"]["id"])
        self.assertEqual(second.data["order"]["id"], "order_idempotent_123")
        self.assertEqual(
            Donation.objects.filter(donor=self.user).count(),
            1,
        )
        get_client.return_value.order.create.assert_called_once()

    @override_settings(
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
        RAZORPAY_KEY_ID="test-key",
        RAZORPAY_KEY_SECRET="test-secret",
    )
    @patch("apps.donations.services.get_razorpay_client")
    def test_reusing_key_with_changed_amount_is_rejected(self, get_client):
        get_client.return_value.order.create.return_value = {
            "id": "order_idempotent_456",
            "amount": 25000,
            "currency": "INR",
            "receipt": "generated",
            "status": "created",
        }
        url = reverse("donations:razorpay_order_create")
        base_payload = {
            "donation_type": Donation.DonationType.CHARITY,
            "charity_id": self.charity.id,
            "amount": "250.00",
        }
        self.client.post(
            url,
            base_payload,
            format="json",
            HTTP_IDEMPOTENCY_KEY="checkout-amount-1",
        )
        changed_payload = {**base_payload, "amount": "300.00"}

        response = self.client.post(
            url,
            changed_payload,
            format="json",
            HTTP_IDEMPOTENCY_KEY="checkout-amount-1",
        )

        self.assertEqual(response.status_code, 409)
        self.assertIn("different checkout data", response.data["message"])
        self.assertEqual(Donation.objects.filter(donor=self.user).count(), 1)
        get_client.return_value.order.create.assert_called_once()
