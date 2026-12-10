from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.donations.models import (
    Donation,
    FCRADonorVerification,
    RefundRequest,
    TaxComplianceRecord,
)


class AdvancedReportingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser(
            email="reports-admin@example.com",
            username="reports-admin",
            password="StrongPass123!",
        )
        self.donor = User.objects.create_user(
            email="reports-donor@example.com",
            username="reports-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("250.00"),
            status=Donation.DonationStatus.SUCCESS,
            donor_pan_number="ABCDE1234F",
            donor_source_classification=Donation.SourceClassification.DOMESTIC,
            tax_receipt_number="HL-REPORT-001",
        )
        TaxComplianceRecord.objects.create(
            donation=self.donation,
            financial_year="2026-27",
            donor_name="Report Donor",
            donor_email=self.donor.email,
            donor_pan_number="ABCDE1234F",
            donee_name="Report Donee",
            donee_pan_number="AAACR1234K",
            donee_registration_number="REG-REPORT",
            donee_80g_approval_number="80G-REPORT",
            donation_amount=Decimal("250.00"),
            donation_date=self.donation.donated_at,
            form_10bd_status=TaxComplianceRecord.Form10BDStatus.READY,
        )
        RefundRequest.objects.create(
            donation=self.donation,
            requester=self.donor,
            reason="Reporting workflow test.",
            status=RefundRequest.Status.REQUESTED,
        )
        foreign_donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("100.00"),
            status=Donation.DonationStatus.SUCCESS,
            donor_country_code="US",
            donor_source_classification=Donation.SourceClassification.FOREIGN,
        )
        FCRADonorVerification.objects.create(
            donation=foreign_donation,
            source_country_code="US",
            donor_declaration="I declare the source of funds.",
            status=FCRADonorVerification.Status.PENDING,
        )
        self.client.force_authenticate(user=self.admin)

    def test_summary_combines_operational_domains(self):
        response = self.client.get("/api/dashboard/reports/?report=SUMMARY")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["summary"]["donations"]["successful"], 2)
        self.assertEqual(response.data["summary"]["tax"]["form_10bd_ready"], 1)
        self.assertEqual(response.data["summary"]["fcra"]["pending"], 1)
        self.assertEqual(response.data["summary"]["refunds"]["records"], 1)

    def test_csv_and_pdf_exports_are_available_for_each_controlled_report(self):
        csv_response = self.client.get(
            "/api/dashboard/reports/?report=DONATIONS&download=csv"
        )
        pdf_response = self.client.get(
            "/api/dashboard/reports/?report=TAX&download=pdf"
        )

        self.assertEqual(csv_response.status_code, 200)
        self.assertEqual(csv_response["Content-Type"], "text/csv")
        self.assertIn("transaction_id", csv_response.content.decode())
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response["Content-Type"], "application/pdf")
        self.assertTrue(pdf_response.content.startswith(b"%PDF"))

    def test_invalid_date_range_is_rejected(self):
        response = self.client.get(
            "/api/dashboard/reports/?date_from=2026-12-10&date_to=not-a-date"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("date_to", response.data["errors"])
