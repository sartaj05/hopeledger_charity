from datetime import timedelta
from types import SimpleNamespace

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.donations.payment_modes import PaymentModeError, validate_live_payment

from .models import CharityOrganization, CharityPayoutAccountChangeRequest


class PayoutChangeCooldownTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.charity_user = User.objects.create_user(
            email="cooldown-charity@example.com",
            username="cooldown-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.reviewer = User.objects.create_user(
            email="cooldown-reviewer@example.com",
            username="cooldown-reviewer",
            password="StrongPass123!",
            role=User.UserRole.SUPERADMIN,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Cooldown Foundation",
            registration_number="COOLDOWN-001",
            contact_person_name="Cooldown Contact",
            contact_email="cooldown-contact@example.com",
            contact_phone="9876543210",
            address="Cooldown office",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Cooldown testing",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            payment_merchant_account_id="acc_cooldown",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
            bank_account_verification_status=CharityOrganization.BankAccountVerificationStatus.VERIFIED,
        )

    @override_settings(PAYOUT_CHANGE_COOLDOWN_HOURS=24)
    def test_approved_payout_change_starts_cooldown_and_blocks_another_change(self):
        self.client.force_authenticate(user=self.charity_user)
        request = self.client.post(
            reverse("charities:payout_account_change_list"),
            {
                "proposed_merchant_account_id": "acc_cooldown_new",
                "proposed_account_last4": "4321",
                "reason": "A verified payout account needs replacement.",
            },
            format="json",
        )
        self.assertEqual(request.status_code, 201)

        self.client.force_authenticate(user=self.reviewer)
        review = self.client.post(
            reverse(
                "charities:payout_account_change_review",
                kwargs={"pk": request.data["id"]},
            ),
            {"status": "APPROVED", "review_note": "Verified independently."},
            format="json",
        )
        self.assertEqual(review.status_code, 200)
        self.charity.refresh_from_db()
        self.assertGreater(self.charity.payout_change_cooldown_until, timezone.now())

        self.client.force_authenticate(user=self.charity_user)
        blocked = self.client.post(
            reverse("charities:payout_account_change_list"),
            {
                "proposed_merchant_account_id": "acc_cooldown_again",
                "reason": "Another payout update should be blocked during cooldown.",
            },
            format="json",
        )
        self.assertEqual(blocked.status_code, 400)

    @override_settings(
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
        PAYMENT_BANK_VERIFICATION_REQUIRED=True,
    )
    def test_live_settlement_resumes_after_cooldown_expires(self):
        self.charity.payout_change_cooldown_until = timezone.now() + timedelta(hours=2)
        self.charity.save(update_fields=["payout_change_cooldown_until", "updated_at"])
        payment = SimpleNamespace(
            donation_type="CHARITY",
            charity=self.charity,
            campaign=None,
            donor_source_classification="DOMESTIC",
        )
        with self.assertRaisesMessage(PaymentModeError, "cooldown"):
            validate_live_payment(payment)

        self.charity.payout_change_cooldown_until = timezone.now() - timedelta(seconds=1)
        self.charity.save(update_fields=["payout_change_cooldown_until", "updated_at"])
        self.assertEqual(validate_live_payment(payment), self.charity)
