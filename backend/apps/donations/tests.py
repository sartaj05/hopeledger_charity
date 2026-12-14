from decimal import Decimal
from datetime import timedelta
from io import StringIO

from django.conf import settings
from django.urls import reverse
from django.test import override_settings
from django.core.management import call_command
from django.utils import timezone
from unittest.mock import patch
import hashlib
import hmac
import json
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.charities.models import CharityOrganization
from apps.notifications.models import Notification

from .models import (
    Donation,
    DonationTransaction,
    DonationReminderPreference,
    PublicLedgerEntry,
    RazorpayWebhookEvent,
    RecurringDonation,
)
from .services import (
    mark_donation_successful_after_payment,
    refund_donation,
    reconcile_razorpay_payment,
    issue_tax_receipt_if_eligible,
    verify_razorpay_webhook_signature,
    verify_razorpay_signature,
)


@override_settings(PAYMENT_OPERATING_MODE="CHARITY_MERCHANT")
class RazorpayPaymentTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="donor@example.com",
            username="donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        charity_user = User.objects.create_user(
            email="payment-test-charity@example.com",
            username="payment-test-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Payment Test Charity",
            registration_number="PAYMENT-TEST-001",
            contact_person_name="Payment Test Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="1 Payment Test Road",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="Testing charity merchant payments.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            payment_merchant_account_id="acc_payment_test",
            payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
        )
        self.donation = Donation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.CHARITY,
            charity=self.charity,
            amount=Decimal("250.00"),
            status=Donation.DonationStatus.PENDING,
        )
        self.transaction = DonationTransaction.objects.create(
            donation=self.donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
            gateway_order_id="order_test_123",
        )
        self.client.force_authenticate(user=self.user)

    @override_settings(DEBUG=False)
    def test_mock_donation_endpoint_is_disabled_in_production(self):
        response = self.client.post(
            reverse("donations:donation_create"),
            {},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            response.data["message"],
            "Mock donations are disabled outside development.",
        )
        self.assertFalse(
            Donation.objects.filter(
                donor=self.user,
                status=Donation.DonationStatus.SUCCESS,
            ).exists()
        )

    @override_settings(
        DEBUG=False,
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    )
    def test_payment_capabilities_disable_recurring_and_help_request_donations(self):
        response = self.client.get(reverse("donations:payment_capabilities"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["supported_one_time_types"], ["CHARITY", "CAMPAIGN"])
        self.assertFalse(response.data["recurring_enabled"])

        response = self.client.post(
            reverse("donations:recurring_donations"),
            {
                "donation_type": "CHARITY",
                "charity_id": self.charity.id,
                "amount": "100.00",
                "frequency": "MONTHLY",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(
        DEBUG=False,
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    )
    def test_foreign_source_donation_requires_fcra_enabled_charity(self):
        response = self.client.post(
            reverse("donations:razorpay_order_create"),
            {
                "donation_type": Donation.DonationType.CHARITY,
                "charity_id": self.charity.id,
                "amount": "100.00",
                "donor_country_code": "US",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("FCRA-enabled", str(response.data))
        self.assertFalse(
            Donation.objects.filter(
                donor=self.user,
                donor_source_classification=Donation.SourceClassification.FOREIGN,
            ).exists()
        )

        response = self.client.post(
            reverse("donations:razorpay_order_create"),
            {
                "donation_type": "HELP_REQUEST",
                "help_request_id": 999999,
                "amount": "100.00",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(RAZORPAY_KEY_SECRET="test-secret")
    def test_signature_verification_accepts_only_matching_signature(self):
        import hashlib
        import hmac

        expected = hmac.new(
            b"test-secret",
            b"order_test_123|pay_test_123",
            hashlib.sha256,
        ).hexdigest()

        self.assertTrue(
            verify_razorpay_signature(
                order_id="order_test_123",
                payment_id="pay_test_123",
                signature=expected,
            )
        )
        self.assertFalse(
            verify_razorpay_signature(
                order_id="order_test_123",
                payment_id="pay_test_123",
                signature="invalid",
            )
        )

    @override_settings(RAZORPAY_KEY_ID="test-key", RAZORPAY_KEY_SECRET="test-secret")
    @patch("apps.donations.services.get_razorpay_client")
    def test_reconciliation_checks_gateway_order_amount_and_capture_status(self, get_client):
        get_client.return_value.payment.fetch.return_value = {
            "id": "pay_test_123",
            "order_id": "order_test_123",
            "amount": 25000,
            "status": "captured",
        }

        payment = reconcile_razorpay_payment(
            payment_id="pay_test_123",
            expected_order_id="order_test_123",
            expected_amount=Decimal("250.00"),
        )

        self.assertEqual(payment["status"], "captured")

    @patch(
        "apps.donations.views.create_razorpay_order_for_donation",
        side_effect=RuntimeError("gateway unavailable"),
    )
    def test_gateway_order_failure_marks_pending_donation_failed(self, create_order):
        charity_user = User.objects.create_user(
            email="order-failure-charity@example.com",
            username="order-failure-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Order Failure Charity",
            registration_number="ORDER-FAILURE-001",
            contact_person_name="Order Failure Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="1 Payment Road",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="Testing payment order failures.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )

        response = self.client.post(
            reverse("donations:razorpay_order_create"),
            {
                "donation_type": Donation.DonationType.CHARITY,
                "charity_id": charity.id,
                "amount": "50.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        failed_donation = Donation.objects.filter(donor=self.user).exclude(
            pk=self.donation.pk
        ).get()
        self.assertEqual(failed_donation.status, Donation.DonationStatus.FAILED)
        create_order.assert_called_once()

    @override_settings(RAZORPAY_WEBHOOK_SECRET="webhook-secret")
    def test_captured_webhook_reconciles_once_by_event_id(self):
        payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_webhook_123",
                        "order_id": "order_test_123",
                        "amount": 25000,
                        "status": "captured",
                    }
                }
            },
        }
        raw_payload = json.dumps(payload).encode("utf-8")
        signature = hmac.new(
            b"webhook-secret",
            raw_payload,
            hashlib.sha256,
        ).hexdigest()

        response = self.client.post(
            reverse("donations:razorpay_webhook"),
            data=raw_payload,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature,
            HTTP_X_RAZORPAY_EVENT_ID="evt_webhook_123",
        )
        duplicate = self.client.post(
            reverse("donations:razorpay_webhook"),
            data=raw_payload,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature,
            HTTP_X_RAZORPAY_EVENT_ID="evt_webhook_123",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(duplicate.status_code, status.HTTP_200_OK)
        self.donation.refresh_from_db()
        self.transaction.refresh_from_db()
        self.assertEqual(self.donation.status, Donation.DonationStatus.SUCCESS)
        self.assertEqual(self.transaction.gateway_event_id, "evt_webhook_123")
        self.assertEqual(
            RazorpayWebhookEvent.objects.filter(event_id="evt_webhook_123").count(),
            1,
        )

    @override_settings(RAZORPAY_WEBHOOK_SECRET="webhook-secret")
    def test_captured_webhook_rejects_a_mismatched_amount(self):
        payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_webhook_bad_amount",
                        "order_id": "order_test_123",
                        "amount": 1,
                        "status": "captured",
                    }
                }
            },
        }
        raw_payload = json.dumps(payload).encode("utf-8")
        signature = hmac.new(
            b"webhook-secret",
            raw_payload,
            hashlib.sha256,
        ).hexdigest()

        response = self.client.post(
            reverse("donations:razorpay_webhook"),
            data=raw_payload,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature,
            HTTP_X_RAZORPAY_EVENT_ID="evt_webhook_bad_amount",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.donation.refresh_from_db()
        self.assertEqual(self.donation.status, Donation.DonationStatus.PENDING)
        self.assertEqual(
            RazorpayWebhookEvent.objects.get(
                event_id="evt_webhook_bad_amount"
            ).processing_status,
            RazorpayWebhookEvent.ProcessingStatus.REJECTED,
        )

    @override_settings(RAZORPAY_WEBHOOK_SECRET="webhook-secret")
    def test_webhook_requires_an_event_id_for_idempotent_processing(self):
        payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_webhook_without_event_id",
                        "order_id": "order_test_123",
                        "amount": 25000,
                        "status": "captured",
                    }
                }
            },
        }
        raw_payload = json.dumps(payload).encode("utf-8")
        signature = hmac.new(
            b"webhook-secret",
            raw_payload,
            hashlib.sha256,
        ).hexdigest()

        response = self.client.post(
            reverse("donations:razorpay_webhook"),
            data=raw_payload,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature,
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(RazorpayWebhookEvent.objects.count(), 0)

    @override_settings(
        RAZORPAY_KEY_ID="test-key",
        RAZORPAY_KEY_SECRET="test-secret",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    )
    @patch("apps.donations.services.get_razorpay_client")
    def test_charity_merchant_order_includes_recipient_transfer(self, get_client):
        get_client.return_value.order.create.return_value = {
            "id": "order_merchant_123",
            "amount": 25000,
            "currency": "INR",
            "receipt": self.donation.transaction_id,
            "status": "created",
        }

        response = self.client.post(
            reverse("donations:razorpay_order_create"),
            {
                "donation_type": Donation.DonationType.CHARITY,
                "charity_id": self.charity.id,
                "amount": "250.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        order_data = get_client.return_value.order.create.call_args.kwargs["data"]
        self.assertEqual(
            order_data["transfers"],
            [{"account": "acc_payment_test", "amount": 25000, "currency": "INR"}],
        )

    @override_settings(
        PAYMENT_OPERATING_MODE="HOPELEDGER_AGGREGATOR",
        PAYMENT_AGGREGATOR_COMPLIANCE_APPROVED=True,
        PAYMENT_AGGREGATOR_SETTLEMENT_ENABLED=True,
        PAYMENT_AGGREGATOR_ESCROW_ACCOUNT_REFERENCE="escrow-test-123",
        PAYMENT_AGGREGATOR_AUTHORIZATION_REFERENCE="pa-approval-test-123",
        RAZORPAY_KEY_ID="test-key",
        RAZORPAY_KEY_SECRET="test-secret",
    )
    @patch("apps.donations.services.get_razorpay_client")
    def test_aggregator_order_records_escrow_references(self, get_client):
        get_client.return_value.order.create.return_value = {
            "id": "order_aggregator_123",
            "amount": 25000,
            "currency": "INR",
            "receipt": self.donation.transaction_id,
            "status": "created",
        }

        response = self.client.post(
            reverse("donations:razorpay_order_create"),
            {
                "donation_type": Donation.DonationType.CHARITY,
                "charity_id": self.charity.id,
                "amount": "250.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        order_data = get_client.return_value.order.create.call_args.kwargs["data"]
        self.assertEqual(order_data["notes"]["settlement_model"], "HOPELEDGER_AGGREGATOR")
        self.assertEqual(
            order_data["notes"]["escrow_account_reference"],
            "escrow-test-123",
        )

    def test_aggregator_order_is_blocked_without_compliance_controls(self):
        with self.settings(
            PAYMENT_OPERATING_MODE="HOPELEDGER_AGGREGATOR",
            PAYMENT_AGGREGATOR_COMPLIANCE_APPROVED=False,
            PAYMENT_AGGREGATOR_SETTLEMENT_ENABLED=False,
        ):
            self.assertEqual(settings.PAYMENT_OPERATING_MODE, "HOPELEDGER_AGGREGATOR")
            response = self.client.post(
                reverse("donations:razorpay_order_create"),
                {
                    "donation_type": Donation.DonationType.CHARITY,
                    "charity_id": self.charity.id,
                    "amount": "250.00",
                },
                format="json",
            )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("not fully configured", response.data["message"])

    @patch("apps.donations.services.get_razorpay_client")
    def test_demo_only_blocks_real_payment_order_creation(self, get_client):
        with self.settings(PAYMENT_OPERATING_MODE="DEMO_ONLY"):
            response = self.client.post(
                reverse("donations:razorpay_order_create"),
                {
                    "donation_type": Donation.DonationType.CHARITY,
                    "charity_id": self.charity.id,
                    "amount": "250.00",
                },
                format="json",
            )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            response.data["message"],
            "Real donations are disabled in demo-only mode.",
        )
        get_client.assert_not_called()

    def test_demo_only_blocks_recurring_authorization(self):
        with self.settings(PAYMENT_OPERATING_MODE="DEMO_ONLY"):
            response = self.client.post(
                reverse("donations:recurring_donations"),
                {
                    "donation_type": Donation.DonationType.CHARITY,
                    "charity_id": self.charity.id,
                    "amount": "125.00",
                    "frequency": RecurringDonation.Frequency.MONTHLY,
                    "is_anonymous": False,
                    "is_public": True,
                },
                format="json",
            )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            response.data["message"],
            "Real donations are disabled in demo-only mode.",
        )
        recurring = RecurringDonation.objects.get(donor=self.user)
        self.assertEqual(recurring.status, RecurringDonation.Status.CANCELLED)

    @override_settings(
        RAZORPAY_KEY_ID="test-key",
        RAZORPAY_KEY_SECRET="test-secret",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    )
    @patch("apps.donations.services.get_razorpay_client")
    def test_donor_can_retry_a_failed_payment_with_a_fresh_order(self, get_client):
        self.donation.status = Donation.DonationStatus.FAILED
        self.donation.save(update_fields=["status", "updated_at"])
        get_client.return_value.order.create.return_value = {
            "id": "order_recovery_123",
            "amount": 25000,
            "currency": "INR",
            "receipt": self.donation.transaction_id,
            "status": "created",
        }

        response = self.client.post(
            reverse(
                "donations:razorpay_payment_retry",
                kwargs={"pk": self.donation.id},
            ),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.donation.refresh_from_db()
        self.transaction.refresh_from_db()
        self.assertEqual(self.donation.status, Donation.DonationStatus.PENDING)
        self.assertEqual(self.transaction.gateway_order_id, "order_recovery_123")
        self.assertFalse(self.transaction.is_verified)

    @override_settings(RAZORPAY_KEY_ID="test-key", RAZORPAY_KEY_SECRET="test-secret")
    @patch("apps.donations.services.get_razorpay_client")
    def test_donor_can_reconcile_a_captured_payment_after_callback_loss(self, get_client):
        self.transaction.gateway_payment_id = "pay_reconcile_123"
        self.transaction.save(update_fields=["gateway_payment_id", "updated_at"])
        get_client.return_value.payment.fetch.return_value = {
            "id": "pay_reconcile_123",
            "order_id": "order_test_123",
            "amount": 25000,
            "status": "captured",
        }

        response = self.client.post(
            reverse(
                "donations:razorpay_payment_reconcile",
                kwargs={"pk": self.donation.id},
            ),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.donation.refresh_from_db()
        self.assertEqual(self.donation.status, Donation.DonationStatus.SUCCESS)
        self.assertTrue(
            PublicLedgerEntry.objects.filter(donation=self.donation).exists()
        )

    @override_settings(RAZORPAY_KEY_SECRET="test-secret")
    def test_invalid_payment_signature_marks_donation_failed(self):
        response = self.client.post(
            reverse("donations:razorpay_payment_verify"),
            {
                "donation_id": self.donation.id,
                "razorpay_order_id": "order_test_123",
                "razorpay_payment_id": "pay_test_123",
                "razorpay_signature": "invalid",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.donation.refresh_from_db()
        self.assertEqual(self.donation.status, Donation.DonationStatus.FAILED)
        self.assertTrue(
            AuditLog.objects.filter(
                action_type=AuditLog.ActionType.PAYMENT_FAILED,
                target_id=str(self.donation.id),
            ).exists()
        )

    def test_successful_payment_updates_transaction_and_public_ledger(self):
        mark_donation_successful_after_payment(
            donation=self.donation,
            gateway_payment_id="pay_test_123",
            gateway_signature="signature",
            raw_response={"id": "pay_test_123"},
        )

        self.donation.refresh_from_db()
        self.transaction.refresh_from_db()
        self.assertEqual(self.donation.status, Donation.DonationStatus.SUCCESS)
        self.assertTrue(self.transaction.is_verified)
        self.assertEqual(
            PublicLedgerEntry.objects.get(donation=self.donation).amount,
            Decimal("250.00"),
        )

    def test_payment_settlement_is_idempotent_for_receiver_totals(self):
        charity_user = User.objects.create_user(
            email="settlement-charity@example.com",
            username="settlement-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Settlement Charity",
            registration_number="SETTLEMENT-001",
            contact_person_name="Settlement Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="1 Settlement Road",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="Testing settlement integrity.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )
        self.donation.charity = charity
        self.donation.save(update_fields=["charity"])

        mark_donation_successful_after_payment(
            donation=self.donation,
            gateway_payment_id="pay_idempotent",
            gateway_signature="signature",
        )
        mark_donation_successful_after_payment(
            donation=self.donation,
            gateway_payment_id="pay_idempotent",
            gateway_signature="signature",
        )

        charity.refresh_from_db()
        self.assertEqual(charity.total_received_amount, Decimal("250.00"))
        self.assertEqual(
            PublicLedgerEntry.objects.filter(donation=self.donation).count(),
            1,
        )

    def test_mock_donation_can_be_refunded_and_removed_from_public_ledger(self):
        donation = Donation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("100.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        transaction = DonationTransaction.objects.create(
            donation=donation,
            gateway_provider=DonationTransaction.GatewayProvider.MOCK,
            gateway_payment_id="MOCK-PAYMENT",
            is_verified=True,
        )
        PublicLedgerEntry.objects.create(
            donation=donation,
            transaction_id=donation.transaction_id,
            donor_display_name="Donor",
            receiver_display_name="Charity",
            donation_type=donation.donation_type,
            amount=donation.amount,
            donated_at=donation.donated_at,
        )

        refund_donation(donation=donation, requested_by=self.user)

        donation.refresh_from_db()
        transaction.refresh_from_db()
        self.assertEqual(donation.status, Donation.DonationStatus.REFUNDED)
        self.assertIsNotNone(transaction.refunded_at)
        self.assertFalse(PublicLedgerEntry.objects.get(donation=donation).is_public)

    def test_donor_can_download_receipt_for_successful_donation(self):
        mark_donation_successful_after_payment(
            donation=self.donation,
            gateway_payment_id="pay_receipt",
            gateway_signature="signature",
        )

        response = self.client.get(
            reverse(
                "donations:my_donation_receipt",
                kwargs={"pk": self.donation.id},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("Charity Trust Donation Receipt", response.content.decode())
        self.assertIn(self.donation.transaction_id, response.content.decode())

    def test_donor_can_export_own_donation_history(self):
        response = self.client.get(reverse("donations:my_donation_export"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "text/csv")
        content = response.content.decode()
        self.assertIn("Transaction ID", content)
        self.assertIn(self.donation.transaction_id, content)

    def test_charity_can_export_received_donations(self):
        charity_user = User.objects.create_user(
            email="export-charity@example.com",
            username="export-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Export Charity",
            registration_number="EXPORT-001",
            contact_person_name="Export Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="1 Export Road",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="Testing charity exports.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )
        donation = Donation.objects.create(
            donor=self.user,
            charity=charity,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("75.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        self.client.force_authenticate(user=charity_user)

        response = self.client.get(reverse("donations:charity_donation_export"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        content = response.content.decode()
        self.assertIn("Transaction ID", content)
        self.assertIn(donation.transaction_id, content)
        self.assertIn(self.user.email, content)

    def test_public_ledger_can_be_exported(self):
        PublicLedgerEntry.objects.create(
            donation=self.donation,
            transaction_id=self.donation.transaction_id,
            donor_display_name="Public Donor",
            receiver_display_name="Public Charity",
            donation_type=self.donation.donation_type,
            amount=self.donation.amount,
            donated_at=self.donation.created_at,
            is_public=True,
        )

        response = self.client.get(reverse("donations:public_ledger_export"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        content = response.content.decode()
        self.assertIn("Donor Display Name", content)
        self.assertIn("Public Donor", content)
        self.assertIn(self.donation.transaction_id, content)

    def test_donor_can_download_pdf_receipt(self):
        mark_donation_successful_after_payment(
            donation=self.donation,
            gateway_payment_id="pay_pdf_receipt",
            gateway_signature="signature",
        )

        response = self.client.get(
            reverse(
                "donations:my_donation_receipt_pdf",
                kwargs={"pk": self.donation.id},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))

    @override_settings(
        RAZORPAY_KEY_ID="test-key",
        RAZORPAY_KEY_SECRET="test-secret",
        PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True,
        PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True,
    )
    def test_recurring_donations_are_blocked_without_a_settlement_route(self):
        response = self.client.post(
            reverse("donations:recurring_donations"),
            {
                "donation_type": Donation.DonationType.CHARITY,
                "charity_id": self.charity.id,
                "amount": "125.00",
                "frequency": RecurringDonation.Frequency.MONTHLY,
                "is_anonymous": False,
                "is_public": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("settlement route", response.data["message"])
        recurring = RecurringDonation.objects.get(donor=self.user)
        self.assertEqual(recurring.status, RecurringDonation.Status.CANCELLED)

    @patch("apps.donations.services.get_razorpay_client")
    def test_donor_can_pause_resume_and_cancel_recurring_donation(self, get_client):
        recurring = RecurringDonation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("40.00"),
            frequency=RecurringDonation.Frequency.MONTHLY,
            status=RecurringDonation.Status.ACTIVE,
            gateway_subscription_id="sub_lifecycle_123",
        )
        get_client.return_value.subscription.pause.return_value = {
            "id": "sub_lifecycle_123",
            "status": "paused",
        }
        get_client.return_value.subscription.resume.return_value = {
            "id": "sub_lifecycle_123",
            "status": "active",
        }
        get_client.return_value.subscription.cancel.return_value = {
            "id": "sub_lifecycle_123",
            "status": "cancelled",
        }

        pause = self.client.post(
            reverse("donations:recurring_donation_pause", kwargs={"pk": recurring.id})
        )
        resume = self.client.post(
            reverse("donations:recurring_donation_resume", kwargs={"pk": recurring.id})
        )
        cancel = self.client.post(
            reverse("donations:recurring_donation_cancel", kwargs={"pk": recurring.id})
        )

        self.assertEqual(pause.status_code, status.HTTP_200_OK)
        self.assertEqual(resume.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel.status_code, status.HTTP_200_OK)
        recurring.refresh_from_db()
        self.assertEqual(recurring.status, RecurringDonation.Status.CANCELLED)
        get_client.return_value.subscription.pause.assert_called_once()
        get_client.return_value.subscription.resume.assert_called_once()
        get_client.return_value.subscription.cancel.assert_called_once()

    @override_settings(RAZORPAY_WEBHOOK_SECRET="webhook-secret")
    def test_recurring_charge_webhook_creates_one_installment(self):
        recurring = RecurringDonation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("35.00"),
            frequency=RecurringDonation.Frequency.MONTHLY,
            status=RecurringDonation.Status.ACTIVE,
            gateway_subscription_id="sub_webhook_123",
        )
        payload = {
            "event": "subscription.charged",
            "payload": {
                "subscription": {"entity": {"id": "sub_webhook_123"}},
                "payment": {
                    "entity": {
                        "id": "pay_subscription_123",
                        "subscription_id": "sub_webhook_123",
                        "amount": 3500,
                        "status": "captured",
                    }
                },
            },
        }
        raw_payload = json.dumps(payload).encode("utf-8")
        signature = hmac.new(
            b"webhook-secret",
            raw_payload,
            hashlib.sha256,
        ).hexdigest()

        response = self.client.post(
            reverse("donations:razorpay_webhook"),
            data=raw_payload,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature,
            HTTP_X_RAZORPAY_EVENT_ID="evt_subscription_123",
        )
        duplicate = self.client.post(
            reverse("donations:razorpay_webhook"),
            data=raw_payload,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature,
            HTTP_X_RAZORPAY_EVENT_ID="evt_subscription_123",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(duplicate.status_code, status.HTTP_200_OK)
        recurring.refresh_from_db()
        self.assertEqual(recurring.successful_charge_count, 1)
        self.assertEqual(
            recurring.installment_donations.filter(
                status=Donation.DonationStatus.SUCCESS
            ).count(),
            1,
        )
        self.assertEqual(
            RazorpayWebhookEvent.objects.get(
                event_id="evt_subscription_123"
            ).processing_status,
            RazorpayWebhookEvent.ProcessingStatus.PROCESSED,
        )


class DonationReminderPreferenceTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="reminder-donor@example.com",
            username="reminder-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=self.user)

    def test_donor_can_read_and_update_reminder_preferences(self):
        initial = self.client.get(
            reverse("donations:donation_reminder_preferences")
        )
        self.assertEqual(initial.status_code, status.HTTP_200_OK)
        self.assertFalse(initial.data["enabled"])
        self.assertIsNone(initial.data["next_reminder_at"])

        response = self.client.patch(
            reverse("donations:donation_reminder_preferences"),
            {
                "enabled": True,
                "cadence": "QUARTERLY",
                "reminder_day": 15,
                "push_enabled": False,
                "email_enabled": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["cadence"], "QUARTERLY")
        self.assertEqual(response.data["reminder_day"], 15)
        self.assertFalse(response.data["push_enabled"])
        self.assertTrue(response.data["email_enabled"])
        self.assertIsNotNone(response.data["next_reminder_at"])

    def test_reminder_day_is_bounded_to_28(self):
        response = self.client.patch(
            reverse("donations:donation_reminder_preferences"),
            {"enabled": True, "reminder_day": 31},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reminder_day", response.data)

    @override_settings(PUSH_NOTIFICATIONS_ENABLED=False)
    @patch("apps.donations.management.commands.dispatch_donation_reminders.send_mail")
    def test_dispatch_command_creates_notification_and_advances_schedule(
        self,
        send_mail,
    ):
        preference = DonationReminderPreference.objects.create(
            donor=self.user,
            enabled=True,
            cadence=DonationReminderPreference.Cadence.MONTHLY,
            reminder_day=1,
            email_enabled=True,
            next_reminder_at=timezone.now() - timedelta(minutes=5),
        )
        output = StringIO()

        call_command("dispatch_donation_reminders", stdout=output)

        preference.refresh_from_db()
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.user,
                notification_type=Notification.NotificationType.DONATION_REMINDER,
            ).count(),
            1,
        )
        self.assertIsNotNone(preference.last_reminded_at)
        self.assertGreater(preference.next_reminder_at, timezone.now())
        send_mail.assert_called_once()
        self.assertIn("processed=1", output.getvalue())


class TaxReceiptDeliveryTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="tax-admin@example.com",
            username="tax-admin",
            password="StrongPass123!",
        )
        self.user = User.objects.create_user(
            email="tax-donor@example.com",
            username="tax-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.charity_user = User.objects.create_user(
            email="tax-charity@example.com",
            username="tax-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Tax Support Foundation",
            registration_number="NGO-TAX-001",
            pan_number="ABCDE1234F",
            tax_approval_number="80G-TAX-001",
            is_80g_eligible=True,
            contact_person_name="Tax Contact",
            contact_email="tax-charity@example.com",
            contact_phone="9876543210",
            address="Tax office",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Tax-supported education",
        )

    def test_form_10bd_export_and_form_10be_download_follow_filing_record(self):
        donation = Donation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.CHARITY,
            charity=self.charity,
            amount=Decimal("500.00"),
            donor_pan_number="QWERT1234Z",
            status=Donation.DonationStatus.SUCCESS,
            donated_at=timezone.now(),
        )
        self.assertTrue(issue_tax_receipt_if_eligible(donation))

        self.client.force_authenticate(user=self.admin)
        export_response = self.client.get(
            reverse("donations:admin_form_10bd_export")
        )
        self.assertEqual(export_response.status_code, status.HTTP_200_OK)
        self.assertIn(b"QWERT1234Z", export_response.content)

        issue_response = self.client.post(
            reverse(
                "donations:admin_issue_form_10be",
                kwargs={"pk": donation.id},
            ),
            {
                "form_10bd_reference": "10BD-FY26-0001",
                "form_10be_number": "10BE-FY26-0001",
            },
            format="json",
        )
        self.assertEqual(issue_response.status_code, status.HTTP_200_OK)
        self.assertEqual(issue_response.data["form_10be_status"], "ISSUED")

        self.client.force_authenticate(user=self.user)
        form_response = self.client.get(
            reverse(
                "donations:my_donation_form_10be",
                kwargs={"pk": donation.id},
            )
        )
        self.assertEqual(form_response.status_code, status.HTTP_200_OK)
        self.assertIn(b"10BE-FY26-0001", form_response.content)

    @patch("apps.donations.management.commands.dispatch_tax_receipts.EmailMessage.attach")
    @patch("apps.donations.management.commands.dispatch_tax_receipts.EmailMessage.send")
    def test_eligible_successful_donation_is_issued_and_emailed_once(
        self,
        send,
        attach,
    ):
        donation = Donation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.CHARITY,
            charity=self.charity,
            amount=Decimal("500.00"),
            status=Donation.DonationStatus.SUCCESS,
            donated_at=timezone.now(),
        )
        self.assertTrue(issue_tax_receipt_if_eligible(donation))
        donation.refresh_from_db()
        self.assertTrue(donation.tax_receipt_number.startswith("HL-"))
        self.assertEqual(
            donation.tax_receipt_delivery_status,
            Donation.TaxReceiptDeliveryStatus.PENDING,
        )

        output = StringIO()
        call_command("dispatch_tax_receipts", stdout=output)

        donation.refresh_from_db()
        self.assertEqual(
            donation.tax_receipt_delivery_status,
            Donation.TaxReceiptDeliveryStatus.SENT,
        )
        self.assertIsNotNone(donation.tax_receipt_delivered_at)
        self.assertEqual(donation.tax_receipt_delivery_attempts, 1)
        send.assert_called_once()
        attach.assert_called_once()
        attachment = attach.call_args.args
        self.assertTrue(attachment[0].endswith(".pdf"))
        self.assertTrue(attachment[1].startswith(b"%PDF"))
        self.assertEqual(attachment[2], "application/pdf")
        self.assertIn("sent=1", output.getvalue())

    def test_non_80g_charity_does_not_create_tax_receipt(self):
        self.charity.is_80g_eligible = False
        self.charity.save(update_fields=["is_80g_eligible", "updated_at"])
        donation = Donation.objects.create(
            donor=self.user,
            donation_type=Donation.DonationType.CHARITY,
            charity=self.charity,
            amount=Decimal("100.00"),
            status=Donation.DonationStatus.SUCCESS,
        )

        self.assertFalse(issue_tax_receipt_if_eligible(donation))
        donation.refresh_from_db()
        self.assertIsNone(donation.tax_receipt_number)
        self.assertEqual(
            donation.tax_receipt_delivery_status,
            Donation.TaxReceiptDeliveryStatus.NOT_APPLICABLE,
        )
