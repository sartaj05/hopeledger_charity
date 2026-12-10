from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityOrganization

from .models import Donation, FCRADonorVerification


class FCRADonorVerificationTests(APITestCase):
    def setUp(self):
        self.donor = User.objects.create_user(
            email="fcra-donor@example.com",
            username="fcra-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.charity_user = User.objects.create_user(
            email="fcra-charity@example.com",
            username="fcra-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="FCRA Test Charity",
            registration_number="FCRA-TEST-001",
            contact_person_name="FCRA Owner",
            contact_email=self.charity_user.email,
            contact_phone="9876543210",
            address="FCRA Road",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
            mission="FCRA verification tests.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            payment_merchant_account_id="acc_fcra_test",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
            accepts_foreign_donations=True,
            fcra_status=CharityOrganization.FCRAStatus.REGISTERED,
            fcra_registration_number="FCRA-REG-001",
        )
        self.client.force_authenticate(user=self.donor)

    def foreign_payload(self, **extra):
        payload = {
            "donation_type": Donation.DonationType.CHARITY,
            "charity_id": self.charity.id,
            "amount": "100.00",
            "donor_country_code": "US",
            "fcra_declaration": "I declare that these funds are from a foreign source and the information is accurate.",
        }
        payload.update(extra)
        return payload

    @override_settings(
        DEBUG=False,
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    )
    def test_foreign_order_requires_review_before_gateway_order(self):
        response = self.client.post(
            reverse("donations:razorpay_order_create"),
            self.foreign_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertTrue(response.data["fcra_verification_required"])
        verification = FCRADonorVerification.objects.get()
        self.assertEqual(verification.status, FCRADonorVerification.Status.PENDING)
        self.assertEqual(verification.source_country_code, "US")
        self.assertFalse(hasattr(verification.donation, "transaction"))

    @override_settings(
        DEBUG=False,
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    )
    @patch("apps.donations.views.create_razorpay_order_for_donation")
    def test_charity_can_approve_and_donor_can_retry(self, create_order):
        create_order.return_value = {
            "id": "order_fcra_001",
            "amount": 10000,
            "currency": "INR",
            "receipt": "DON-FCRA",
            "status": "created",
        }
        response = self.client.post(
            reverse("donations:razorpay_order_create"),
            self.foreign_payload(),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        verification = FCRADonorVerification.objects.get()

        self.client.force_authenticate(user=self.charity_user)
        response = self.client.get(reverse("donations:fcra_verifications"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["pending"], 1)
        response = self.client.post(
            reverse(
                "donations:fcra_verification_review",
                kwargs={"pk": verification.id},
            ),
            {
                "action": "APPROVE",
                "document_reference": "passport-review-001",
                "review_note": "Declaration and donor document reviewed.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        verification.refresh_from_db()
        self.assertEqual(verification.status, FCRADonorVerification.Status.APPROVED)

        self.client.force_authenticate(user=self.donor)
        response = self.client.post(
            reverse(
                "donations:razorpay_payment_retry",
                kwargs={"pk": verification.donation_id},
            ),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        create_order.assert_called_once()

    @override_settings(
        DEBUG=False,
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    )
    def test_foreign_donation_requires_declaration(self):
        response = self.client.post(
            reverse("donations:razorpay_order_create"),
            self.foreign_payload(fcra_declaration=""),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("fcra_declaration", response.data)
        self.assertFalse(FCRADonorVerification.objects.exists())
