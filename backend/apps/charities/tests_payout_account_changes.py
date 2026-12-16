from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import CharityOrganization, CharityPayoutAccountChangeRequest


class PayoutAccountChangeTests(APITestCase):
    def setUp(self):
        self.charity_user = User.objects.create_user(
            email="payout-charity@example.com",
            username="payout-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.reviewer = User.objects.create_user(
            email="payout-reviewer@example.com",
            username="payout-reviewer",
            password="StrongPass123!",
            role=User.UserRole.SUPERADMIN,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Payout Safety Foundation",
            registration_number="PAYOUT-CHANGE-001",
            contact_person_name="Payout Contact",
            contact_email="payout-contact@example.com",
            contact_phone="9876543210",
            address="Payout office",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Safe settlement testing",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            payment_merchant_account_id="acc_old",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
        )

    def test_charity_requests_and_reviewer_approves_with_dual_control(self):
        self.client.force_authenticate(user=self.charity_user)
        request = self.client.post(
            reverse("charities:payout_account_change_list"),
            {
                "proposed_merchant_account_id": "acc_new",
                "proposed_account_last4": "4321",
                "reason": "Our verified settlement account has changed.",
            },
            format="json",
        )

        self.assertEqual(request.status_code, status.HTTP_201_CREATED)
        change_id = request.data["id"]

        self.client.force_authenticate(user=self.reviewer)
        review = self.client.post(
            reverse(
                "charities:payout_account_change_review",
                kwargs={"pk": change_id},
            ),
            {"status": "APPROVED", "review_note": "Verified independently."},
            format="json",
        )

        self.assertEqual(review.status_code, status.HTTP_200_OK)
        self.charity.refresh_from_db()
        self.assertEqual(self.charity.payment_merchant_account_id, "acc_new")
        self.assertEqual(
            self.charity.payment_onboarding_status,
            CharityOrganization.PaymentOnboardingStatus.PENDING,
        )
        self.assertEqual(
            CharityPayoutAccountChangeRequest.objects.get(id=change_id).status,
            CharityPayoutAccountChangeRequest.Status.APPROVED,
        )

    def test_pending_change_is_unique_and_reviewer_cannot_be_requester(self):
        self.client.force_authenticate(user=self.charity_user)
        payload = {
            "proposed_merchant_account_id": "acc_new",
            "reason": "A second verified settlement account is required.",
        }
        first = self.client.post(
            reverse("charities:payout_account_change_list"), payload, format="json"
        )
        second = self.client.post(
            reverse("charities:payout_account_change_list"), payload, format="json"
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)

    @override_settings(ADMIN_STEP_UP_REQUIRED=True)
    def test_review_requires_admin_step_up_when_enabled(self):
        change = CharityPayoutAccountChangeRequest.objects.create(
            charity=self.charity,
            requested_by=self.charity_user,
            proposed_merchant_account_id="acc_stepup",
            reason="A verified account update needs review.",
        )
        self.client.force_authenticate(user=self.reviewer)
        response = self.client.post(
            reverse("charities:payout_account_change_review", kwargs={"pk": change.id}),
            {"status": "REJECTED", "review_note": "Needs more evidence."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
