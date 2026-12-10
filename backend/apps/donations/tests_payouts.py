from decimal import Decimal

from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityOrganization

from .models import Donation, DonationTransaction


class CharityPayoutLedgerTests(APITestCase):
    @override_settings(PAYMENT_PLATFORM_FEE_PERCENT="2.5")
    def test_charity_can_view_gross_fees_transfer_refund_and_status(self):
        charity_user = User.objects.create_user(
            email="payout-charity@example.com",
            username="payout-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
        )
        donor = User.objects.create_user(
            email="payout-donor@example.com",
            username="payout-donor",
            password="StrongPass123!",
        )
        charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Payout Charity",
            registration_number="PAYOUT-001",
            payment_merchant_account_id="acc_payout",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
            contact_person_name="Payout Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="Payout Road",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
            mission="Payout testing.",
        )
        donation = Donation.objects.create(
            donor=donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=charity,
            amount=Decimal("1000.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        DonationTransaction.objects.create(
            donation=donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
            gateway_payment_id="pay_payout",
            raw_response={
                "gateway_payment": {
                    "id": "pay_payout",
                    "status": "captured",
                    "fee": 250,
                    "transfers": [{"recipient": "acc_payout", "amount": 97050}],
                }
            },
        )

        self.client.force_authenticate(user=charity_user)
        response = self.client.get(reverse("donations:charity_payout_ledger"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["gross_amount"], "1000.00")
        self.assertEqual(response.data["summary"]["fees"], "27.50")
        self.assertEqual(response.data["summary"]["settled_amount"], "970.50")
        self.assertEqual(response.data["results"][0]["settlement_status"], "SETTLED")

    def test_non_charity_cannot_view_payout_ledger(self):
        user = User.objects.create_user(
            email="payout-normal@example.com",
            username="payout-normal",
            password="StrongPass123!",
        )
        self.client.force_authenticate(user=user)
        response = self.client.get(reverse("donations:charity_payout_ledger"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
