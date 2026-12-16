from types import SimpleNamespace

from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.donations.payment_modes import PaymentModeError, validate_live_payment

from .models import CharityBankAccountVerification, CharityOrganization


class CharityBankAccountVerificationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.charity_user = User.objects.create_user(
            email="bank-charity@example.com",
            username="bank-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.reviewer = User.objects.create_user(
            email="bank-reviewer@example.com",
            username="bank-reviewer",
            password="StrongPass123!",
            role=User.UserRole.SUPERADMIN,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Bank Safety Foundation",
            registration_number="BANK-VERIFY-001",
            contact_person_name="Bank Contact",
            contact_email="bank-contact@example.com",
            contact_phone="9876543210",
            address="Bank office",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Bank verification testing",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            payment_merchant_account_id="acc_bank_test",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
        )

    def test_charity_submits_masked_bank_details_and_reviewer_verifies(self):
        self.client.force_authenticate(user=self.charity_user)
        submission = self.client.post(
            reverse("charities:bank_account_verification_list_create"),
            {
                "account_holder_name": "Bank Safety Foundation",
                "account_last4": "4321",
                "ifsc_code": "HDFC0001234",
                "provider_reference": "verification-ref-1",
            },
            format="json",
        )

        self.assertEqual(submission.status_code, status.HTTP_201_CREATED)
        verification_id = submission.data["id"]
        self.assertNotIn("account_number", submission.data)
        self.charity.refresh_from_db()
        self.assertEqual(
            self.charity.bank_account_verification_status,
            CharityOrganization.BankAccountVerificationStatus.PENDING,
        )

        self.client.force_authenticate(user=self.reviewer)
        review = self.client.post(
            reverse(
                "charities:bank_account_verification_review",
                kwargs={"pk": verification_id},
            ),
            {"status": "VERIFIED"},
            format="json",
        )

        self.assertEqual(review.status_code, status.HTTP_200_OK)
        verification = CharityBankAccountVerification.objects.get(id=verification_id)
        self.assertEqual(verification.status, CharityBankAccountVerification.Status.VERIFIED)
        self.charity.refresh_from_db()
        self.assertEqual(
            self.charity.bank_account_verification_status,
            CharityOrganization.BankAccountVerificationStatus.VERIFIED,
        )
        self.assertIsNotNone(self.charity.bank_account_verified_at)

    def test_invalid_ifsc_and_duplicate_pending_request_are_rejected(self):
        self.client.force_authenticate(user=self.charity_user)
        invalid = self.client.post(
            reverse("charities:bank_account_verification_list_create"),
            {
                "account_holder_name": "Bank Safety Foundation",
                "account_last4": "4321",
                "ifsc_code": "invalid",
            },
            format="json",
        )
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)

        payload = {
            "account_holder_name": "Bank Safety Foundation",
            "account_last4": "4321",
            "ifsc_code": "HDFC0001234",
        }
        first = self.client.post(
            reverse("charities:bank_account_verification_list_create"),
            payload,
            format="json",
        )
        second = self.client.post(
            reverse("charities:bank_account_verification_list_create"),
            payload,
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)

    @override_settings(
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
        PAYMENT_BANK_VERIFICATION_REQUIRED=True,
    )
    def test_live_merchant_settlement_requires_verified_bank_account(self):
        payment = SimpleNamespace(
            donation_type="CHARITY",
            charity=self.charity,
            campaign=None,
            donor_source_classification="DOMESTIC",
        )
        with self.assertRaisesMessage(
            PaymentModeError,
            "payout bank account has not been verified",
        ):
            validate_live_payment(payment)

        self.charity.bank_account_verification_status = (
            CharityOrganization.BankAccountVerificationStatus.VERIFIED
        )
        self.charity.save(update_fields=["bank_account_verification_status", "updated_at"])
        self.assertEqual(validate_live_payment(payment), self.charity)
