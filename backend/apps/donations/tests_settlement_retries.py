from decimal import Decimal
from unittest.mock import patch
from io import StringIO

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.charities.models import CharityOrganization

from .models import Donation, DonationTransaction, SettlementTransfer
from .settlement import SettlementExecutionError, execute_charity_settlement


@override_settings(
    PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
    PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
    PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    PAYMENT_BANK_VERIFICATION_REQUIRED=False,
    RAZORPAY_CURRENCY="INR",
    SETTLEMENT_MAX_RETRIES=2,
    SETTLEMENT_RETRY_BASE_DELAY_SECONDS=60,
)
class SettlementRetryTests(TestCase):
    def setUp(self):
        donor = User.objects.create_user(
            email="retry-donor@example.com",
            username="retry-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        charity_user = User.objects.create_user(
            email="retry-charity@example.com",
            username="retry-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Retry Charity",
            registration_number="RETRY-001",
            contact_person_name="Retry Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="1 Retry Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Testing payout retries.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            payment_merchant_account_id="acc_retry_test",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
        )
        self.donation = Donation.objects.create(
            donor=donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=charity,
            amount=Decimal("250.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        DonationTransaction.objects.create(
            donation=self.donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
            gateway_payment_id="pay_retry_test",
            is_verified=True,
        )

    @patch("apps.donations.settlement.get_razorpay_client")
    def test_failed_provider_call_schedules_backoff_and_blocks_early_retry(self, get_client):
        get_client.return_value.payment.transfer.side_effect = RuntimeError("provider timeout")

        with self.assertRaisesMessage(SettlementExecutionError, "provider timeout"):
            execute_charity_settlement(donation=self.donation)
        transfer = SettlementTransfer.objects.get(donation=self.donation)
        self.assertEqual(transfer.status, SettlementTransfer.Status.FAILED)
        self.assertEqual(transfer.retry_count, 1)
        self.assertGreater(transfer.next_retry_at, timezone.now())

        with self.assertRaisesMessage(SettlementExecutionError, "scheduled"):
            execute_charity_settlement(donation=self.donation)
        get_client.return_value.payment.transfer.assert_called_once()

    @patch("apps.donations.settlement.get_razorpay_client")
    def test_retry_succeeds_after_backoff_and_exhausted_limit_is_enforced(self, get_client):
        get_client.return_value.payment.transfer.side_effect = [
            RuntimeError("temporary failure"),
            {"items": [{"id": "tr_retry_1", "status": "processed"}]},
        ]

        with self.assertRaises(SettlementExecutionError):
            execute_charity_settlement(donation=self.donation)
        transfer = SettlementTransfer.objects.get(donation=self.donation)
        transfer.next_retry_at = timezone.now()
        transfer.save(update_fields=["next_retry_at", "updated_at"])

        retry = execute_charity_settlement(donation=self.donation)
        self.assertEqual(retry.status, SettlementTransfer.Status.SETTLED)
        self.assertEqual(retry.retry_count, 2)
        self.assertIsNone(retry.next_retry_at)
        self.assertEqual(get_client.return_value.payment.transfer.call_count, 2)

    @override_settings(SETTLEMENT_MAX_RETRIES=1, SETTLEMENT_RETRY_BASE_DELAY_SECONDS=0)
    @patch("apps.donations.settlement.get_razorpay_client")
    def test_retry_limit_blocks_manual_replay_after_final_failure(self, get_client):
        get_client.return_value.payment.transfer.side_effect = RuntimeError("permanent failure")

        with self.assertRaises(SettlementExecutionError):
            execute_charity_settlement(donation=self.donation)
        with self.assertRaisesMessage(SettlementExecutionError, "retry limit"):
            execute_charity_settlement(donation=self.donation)
        get_client.return_value.payment.transfer.assert_called_once()

    def test_retry_management_command_supports_dry_run(self):
        output = StringIO()
        call_command(
            "retry_failed_settlements",
            "--dry-run",
            "--limit",
            "1",
            stdout=output,
        )
        self.assertIn("Failed settlement retry run complete: mode=dry-run", output.getvalue())
