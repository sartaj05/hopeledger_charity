from datetime import datetime
from decimal import Decimal
from io import BytesIO
from zipfile import ZipFile

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityOrganization

from .models import Donation
from .services import issue_tax_receipt_if_eligible


class TaxReceiptBundleTests(APITestCase):
    def setUp(self):
        self.donor = User.objects.create_user(
            email="bundle-donor@example.com",
            username="bundle-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        charity_user = User.objects.create_user(
            email="bundle-charity@example.com",
            username="bundle-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=charity_user,
            organization_name="Bundle Support Foundation",
            registration_number="BUNDLE-001",
            pan_number="ABCDE1234F",
            tax_approval_number="80G-BUNDLE-001",
            is_80g_eligible=True,
            contact_person_name="Bundle Contact",
            contact_email=charity_user.email,
            contact_phone="9876543210",
            address="Bundle Road",
            city="Jaipur",
            state="Rajasthan",
            pincode="302001",
            mission="Testing receipt bundles.",
        )

    def _donation(self, donation_date):
        donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=self.charity,
            amount=Decimal("500.00"),
            status=Donation.DonationStatus.SUCCESS,
            donated_at=timezone.make_aware(donation_date),
        )
        self.assertTrue(issue_tax_receipt_if_eligible(donation))
        return donation

    def test_donor_can_download_only_the_requested_financial_year_bundle(self):
        included = self._donation(datetime(2025, 5, 12, 10, 0))
        self._donation(datetime(2025, 3, 12, 10, 0))

        self.client.force_authenticate(user=self.donor)
        response = self.client.get(
            reverse(
                "donations:my_tax_receipt_bundle",
                kwargs={"financial_year": "2025-26"},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/zip")
        with ZipFile(BytesIO(response.content)) as archive:
            names = archive.namelist()
            self.assertIn("manifest.csv", names)
            self.assertEqual(len([name for name in names if name.endswith(".pdf")]), 1)
            self.assertIn(included.tax_receipt_number.encode(), archive.read("manifest.csv"))

    def test_bundle_requires_a_valid_year_and_issued_receipt(self):
        self.client.force_authenticate(user=self.donor)
        invalid = self.client.get(
            reverse(
                "donations:my_tax_receipt_bundle",
                kwargs={"financial_year": "2025-27"},
            )
        )
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)

        missing = self.client.get(
            reverse(
                "donations:my_tax_receipt_bundle",
                kwargs={"financial_year": "2025-26"},
            )
        )
        self.assertEqual(missing.status_code, status.HTTP_404_NOT_FOUND)

    def test_bundle_is_private_to_the_authenticated_donor(self):
        donation = self._donation(datetime(2025, 5, 12, 10, 0))
        other_donor = User.objects.create_user(
            email="other-bundle-donor@example.com",
            username="other-bundle-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=other_donor)

        response = self.client.get(
            reverse(
                "donations:my_tax_receipt_bundle",
                kwargs={"financial_year": "2025-26"},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(donation.tax_receipt_number)
