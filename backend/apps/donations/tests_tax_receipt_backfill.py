from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityOrganization

from .models import Donation


class TaxReceiptBackfillTests(APITestCase):
    def setUp(self):
        self.donor = User.objects.create_user(
            email="backfill-donor@example.com",
            username="backfill-donor",
            password="StrongPass123!",
        )
        charity_user = User.objects.create_user(
            email="backfill-charity@example.com",
            username="backfill-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
        )
        self.charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Backfill Charity",
            registration_number="BACKFILL-001",
            pan_number="AAACT1234A",
            tax_approval_number="80G-BACKFILL-001",
            is_80g_eligible=True,
            contact_person_name="Backfill Owner",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="Backfill Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Testing tax receipt backfill.",
        )

    def _donation(self):
        return Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=self.charity,
            amount=Decimal("500.00"),
            status=Donation.DonationStatus.SUCCESS,
            donated_at=timezone.now(),
        )

    def test_backfill_issues_missing_receipt_once(self):
        donation = self._donation()

        first_output = StringIO()
        call_command("backfill_tax_receipts", stdout=first_output)
        donation.refresh_from_db()

        self.assertTrue(donation.tax_receipt_number.startswith("HL-"))
        self.assertEqual(
            donation.tax_receipt_delivery_status,
            Donation.TaxReceiptDeliveryStatus.PENDING,
        )
        self.assertIn("issued=1", first_output.getvalue())

        second_output = StringIO()
        call_command("backfill_tax_receipts", stdout=second_output)
        self.assertIn("issued=0", second_output.getvalue())

    def test_dry_run_does_not_issue_receipt(self):
        donation = self._donation()

        output = StringIO()
        call_command("backfill_tax_receipts", "--dry-run", stdout=output)
        donation.refresh_from_db()

        self.assertIsNone(donation.tax_receipt_number)
        self.assertIn("mode=dry-run", output.getvalue())
