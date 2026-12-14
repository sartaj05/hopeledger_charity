from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityOrganization

from .models import Donation


class TaxReceiptReconciliationTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="tax-reconcile-admin@example.com",
            username="tax-reconcile-admin",
            password="StrongPass123!",
        )
        donor = User.objects.create_user(
            email="tax-reconcile-donor@example.com",
            username="tax-reconcile-donor",
            password="StrongPass123!",
        )
        charity = CharityOrganization.objects.create(
            user=self.admin,
            organization_name="Tax Reconcile Charity",
            registration_number="TAX-RECON-001",
            contact_person_name="Tax Contact",
            contact_email="tax-reconcile-charity@example.com",
            contact_phone="9876543210",
            address="1 Tax Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Testing tax reconciliation",
            is_80g_eligible=True,
            tax_approval_number="80G-RECON-001",
        )
        self.missing = Donation.objects.create(
            donor=donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=charity,
            amount=Decimal("500.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        self.failed = Donation.objects.create(
            donor=donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=charity,
            amount=Decimal("700.00"),
            status=Donation.DonationStatus.SUCCESS,
            tax_receipt_number="HL-RECON-FAILED",
            tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.FAILED,
            tax_receipt_delivery_error="SMTP unavailable",
        )

    def test_admin_receipt_dashboard_exposes_reconciliation_counts(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.get(reverse("donations:admin_receipt_delivery"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["issued"], 1)
        self.assertEqual(response.data["summary"]["missing_receipt_number"], 1)
        self.assertEqual(response.data["summary"]["failed"], 1)

    def test_reconciliation_command_supports_json_output(self):
        output = StringIO()
        call_command("reconcile_tax_receipts", "--format", "json", stdout=output)

        self.assertIn('"failed": 1', output.getvalue())
        self.assertIn('"missing_receipt_number": 1', output.getvalue())
