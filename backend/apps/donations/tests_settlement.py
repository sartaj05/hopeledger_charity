from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.charities.models import CharityOrganization
from apps.fraud.models import FraudRiskProfile, SettlementHold

from .models import Donation, DonationTransaction, SettlementTransfer
from .settlement import SettlementExecutionError, execute_charity_settlement


@override_settings(
    PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
    PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
    PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    RAZORPAY_CURRENCY="INR",
)
class CharitySettlementTests(TestCase):
    def setUp(self):
        donor = User.objects.create_user(
            email="settlement-donor@example.com",
            username="settlement-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        charity_user = User.objects.create_user(
            email="settlement-charity@example.com",
            username="settlement-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Settlement Charity",
            registration_number="SETTLEMENT-001",
            contact_person_name="Settlement Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="1 Settlement Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Testing provider settlement.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            payment_merchant_account_id="acc_settlement_test",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
        )
        self.donation = Donation.objects.create(
            donor=donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=self.charity,
            amount=Decimal("250.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        DonationTransaction.objects.create(
            donation=self.donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
            gateway_payment_id="pay_settlement_test",
            is_verified=True,
        )

    @patch("apps.donations.settlement.get_razorpay_client")
    def test_settlement_executes_once_and_is_idempotent(self, get_client):
        get_client.return_value.payment.transfer.return_value = {
            "items": [{"id": "tr_settlement_1", "status": "processed"}],
        }

        transfer = execute_charity_settlement(donation=self.donation)
        retry = execute_charity_settlement(donation=self.donation)

        self.assertEqual(transfer.status, SettlementTransfer.Status.SETTLED)
        self.assertEqual(retry.id, transfer.id)
        self.assertEqual(transfer.gateway_transfer_id, "tr_settlement_1")
        get_client.return_value.payment.transfer.assert_called_once()

    @patch("apps.donations.settlement.get_razorpay_client")
    def test_active_fraud_hold_blocks_provider_transfer(self, get_client):
        profile = FraudRiskProfile.objects.create(
            donor=self.donation.donor,
            risk_score=95,
            status=FraudRiskProfile.Status.HOLD,
        )
        SettlementHold.objects.create(
            donation=self.donation,
            donor=self.donation.donor,
            risk_profile=profile,
            risk_score=95,
            reason="Review required before settlement.",
        )

        with self.assertRaisesMessage(
            SettlementExecutionError,
            "requires reviewer approval",
        ):
            execute_charity_settlement(donation=self.donation)

        transfer = SettlementTransfer.objects.get(donation=self.donation)
        self.assertEqual(transfer.status, SettlementTransfer.Status.BLOCKED)
        get_client.assert_not_called()
