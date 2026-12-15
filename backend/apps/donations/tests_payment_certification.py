from decimal import Decimal
import json
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.charities.models import CharityOrganization
from apps.fraud.models import FraudRiskProfile, SettlementHold

from .models import (
    Donation,
    DonationTransaction,
    PaymentReconciliationAlert,
    RazorpayWebhookEvent,
    RefundRequest,
    SettlementTransfer,
)


@override_settings(
    PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
    PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
)
class PaymentCertificationCommandTests(TestCase):
    def setUp(self):
        self.donor = User.objects.create_user(
            email="certification-donor@example.com",
            username="certification-donor",
            password="StrongPass123!",
            is_verified=True,
        )
        charity_user = User.objects.create_user(
            email="certification-charity@example.com",
            username="certification-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_verified=True,
        )
        charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Certification Charity",
            registration_number="CERT-001",
            payment_merchant_account_id="acc_certification",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            contact_person_name="Certification Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="1 Certification Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Payment certification testing.",
        )
        self.donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=charity,
            amount=Decimal("10.00"),
            status=Donation.DonationStatus.REFUNDED,
        )
        self.transaction = DonationTransaction.objects.create(
            donation=self.donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
            gateway_order_id="order_certification",
            gateway_payment_id="pay_certification",
            gateway_event_id="evt_certification",
            refund_reference="rfnd_certification",
            is_verified=True,
        )
        RazorpayWebhookEvent.objects.create(
            donation_transaction=self.transaction,
            event_id="evt_certification",
            event_name="payment.captured",
            processing_status=RazorpayWebhookEvent.ProcessingStatus.PROCESSED,
        )
        RefundRequest.objects.create(
            donation=self.donation,
            requester=self.donor,
            reason="Certification refund request.",
            status=RefundRequest.Status.COMPLETED,
            gateway_refund_id="rfnd_certification",
        )
        SettlementTransfer.objects.create(
            donation=self.donation,
            merchant_account_id="acc_certification",
            amount=Decimal("10.00"),
            status=SettlementTransfer.Status.SETTLED,
            gateway_transfer_id="tr_certification",
        )

        held_donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=charity,
            amount=Decimal("11.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        profile = FraudRiskProfile.objects.create(
            donor=self.donor,
            risk_score=95,
            status=FraudRiskProfile.Status.HOLD,
        )
        SettlementHold.objects.create(
            donation=held_donation,
            donor=self.donor,
            risk_profile=profile,
            risk_score=95,
            reason="Certification fraud hold.",
        )
        SettlementTransfer.objects.create(
            donation=held_donation,
            merchant_account_id="acc_certification",
            amount=Decimal("11.00"),
            status=SettlementTransfer.Status.BLOCKED,
        )
        self.held_donation = held_donation

    def test_certification_checks_payment_webhook_refund_settlement_hold_and_reconciliation(self):
        output = StringIO()

        call_command(
            "check_payment_certification",
            "--donation-id",
            self.donation.id,
            "--order-id",
            "order_certification",
            "--payment-id",
            "pay_certification",
            "--webhook-event-id",
            "evt_certification",
            "--operator",
            "ops@example.com",
            "--require-refund",
            "--refund-id",
            "rfnd_certification",
            "--require-settlement",
            "--transfer-id",
            "tr_certification",
            "--hold-donation-id",
            self.held_donation.id,
            "--format",
            "json",
            stdout=output,
        )

        self.assertTrue(json.loads(output.getvalue())["ready"])

    def test_certification_fails_when_reconciliation_alert_is_open(self):
        PaymentReconciliationAlert.objects.create(
            donation=self.donation,
            donation_transaction=self.transaction,
            alert_key="certification-open-alert",
            issue_code="amount_mismatch",
        )
        with self.assertRaisesMessage(
            CommandError,
            "Payment certification failed",
        ):
            call_command(
                "check_payment_certification",
                "--donation-id",
                self.donation.id,
                "--order-id",
                "order_certification",
                "--payment-id",
                "pay_certification",
                "--webhook-event-id",
                "evt_certification",
                "--operator",
                "ops@example.com",
            )
