from decimal import Decimal

from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityOrganization

from .models import Donation, DonationTransaction, RazorpayWebhookEvent


class SettlementReconciliationTests(APITestCase):
    @override_settings(
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    )
    def test_superadmin_report_matches_payment_transfer_refund_and_webhook_evidence(self):
        admin = User.objects.create_superuser(
            email="settlement-admin@example.com",
            username="settlement-admin",
            password="StrongPass123!",
        )
        donor = User.objects.create_user(
            email="settlement-donor@example.com",
            username="settlement-donor",
            password="StrongPass123!",
        )
        charity_user = User.objects.create_user(
            email="settlement-charity@example.com",
            username="settlement-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
        )
        charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Settlement Charity",
            registration_number="SETTLEMENT-001",
            payment_merchant_account_id="acc_settlement",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            contact_person_name="Settlement Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="Settlement Road",
            city="Delhi",
            state="Delhi",
            pincode="110001",
            mission="Settlement testing.",
        )
        donation = Donation.objects.create(
            donor=donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=charity,
            amount=Decimal("250.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        transaction = DonationTransaction.objects.create(
            donation=donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
            gateway_order_id="order_settlement",
            gateway_payment_id="pay_settlement",
            gateway_event_id="evt_settlement",
            refund_reference="rfnd_settlement",
            is_verified=True,
            raw_response={
                "gateway_payment": {
                    "id": "pay_settlement",
                    "order_id": "order_settlement",
                    "amount": 25000,
                    "status": "captured",
                    "transfers": [{"recipient": "acc_settlement", "amount": 25000}],
                },
                "refund": {"id": "rfnd_settlement", "status": "processed"},
            },
        )
        RazorpayWebhookEvent.objects.create(
            donation_transaction=transaction,
            event_id="evt_settlement",
            event_name="payment.captured",
            processing_status=RazorpayWebhookEvent.ProcessingStatus.PROCESSED,
            raw_payload={"event": "payment.captured"},
        )

        self.client.force_authenticate(user=admin)
        response = self.client.get(reverse("donations:admin_settlement_reconciliation"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["matched"], 1)
        self.assertEqual(response.data["summary"]["exceptions"], 0)
        self.assertEqual(response.data["results"][0]["merchant_account_id"], "acc_settlement")
