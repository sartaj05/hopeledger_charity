import json
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.urls import reverse
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Donation, DonationTransaction, PaymentReconciliationAlert


class PaymentReconciliationAlertTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="reconciliation-admin@example.com",
            username="reconciliation-admin",
            password="StrongPass123!",
        )
        donor = User.objects.create_user(
            email="reconciliation-donor@example.com",
            username="reconciliation-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        donation = Donation.objects.create(
            donor=donor,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("250.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        DonationTransaction.objects.create(
            donation=donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
            gateway_order_id="order_anomaly_123",
        )

    def test_scan_persists_and_deduplicates_payment_anomalies(self):
        first_output = StringIO()
        call_command(
            "scan_payment_reconciliation",
            "--format",
            "json",
            stdout=first_output,
        )
        first_report = json.loads(first_output.getvalue())

        second_output = StringIO()
        call_command(
            "scan_payment_reconciliation",
            "--format",
            "json",
            stdout=second_output,
        )
        second_report = json.loads(second_output.getvalue())

        self.assertGreater(first_report["created"], 0)
        self.assertEqual(second_report["created"], 0)
        self.assertGreater(
            PaymentReconciliationAlert.objects.filter(status="OPEN").count(),
            0,
        )

    def test_admin_alert_dashboard_lists_and_updates_alerts(self):
        call_command("scan_payment_reconciliation")
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(reverse("donations:admin_reconciliation_alerts"))

        self.assertEqual(response.status_code, 200)
        self.assertGreater(response.data["summary"]["open"], 0)
        alert_id = response.data["results"][0]["id"]

        update = self.client.patch(
            reverse(
                "donations:admin_reconciliation_alert_update",
                kwargs={"pk": alert_id},
            ),
            {"status": "ACKNOWLEDGED", "review_note": "Investigating gateway evidence."},
            format="json",
        )

        self.assertEqual(update.status_code, 200)
        self.assertEqual(update.data["status"], "ACKNOWLEDGED")
        self.assertEqual(
            PaymentReconciliationAlert.objects.get(pk=alert_id).review_note,
            "Investigating gateway evidence.",
        )

    def test_scan_records_transaction_missing_anomaly(self):
        donor = User.objects.create_user(
            email="missing-transaction-donor@example.com",
            username="missing-transaction-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        donation = Donation.objects.create(
            donor=donor,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("75.00"),
            status=Donation.DonationStatus.SUCCESS,
        )

        call_command("scan_payment_reconciliation")

        self.assertTrue(
            PaymentReconciliationAlert.objects.filter(
                donation=donation,
                issue_code="transaction_missing",
            ).exists()
        )
