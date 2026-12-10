from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityOrganization

from .models import Donation, TaxComplianceRecord


class CharityTaxDashboardTests(APITestCase):
    def setUp(self):
        self.charity_user = User.objects.create_user(
            email="tax-charity@example.com",
            username="tax-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
        )
        self.donor = User.objects.create_user(
            email="tax-donor@example.com",
            username="tax-donor",
            password="StrongPass123!",
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Tax Charity",
            registration_number="TAX-001",
            pan_number="AAACT1234A",
            tax_approval_number="80G-APPROVAL-001",
            is_80g_eligible=True,
            contact_person_name="Tax Owner",
            contact_email=self.charity_user.email,
            contact_phone="9876543210",
            address="Tax Road",
            city="Bengaluru",
            state="Karnataka",
            pincode="560001",
            mission="Tax dashboard testing.",
        )
        self.donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=self.charity,
            amount=Decimal("750.00"),
            donor_pan_number="ABCDE1234F",
            status=Donation.DonationStatus.SUCCESS,
        )

    def test_charity_can_prepare_and_file_10bd_10be(self):
        self.client.force_authenticate(user=self.charity_user)
        response = self.client.get(reverse("donations:charity_tax_compliance"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["form_10bd_status"], TaxComplianceRecord.Form10BDStatus.READY)

        response = self.client.post(
            reverse("donations:charity_tax_compliance_file", kwargs={"pk": self.donation.id}),
            {"form_10bd_reference": "10BD-FY26-001", "form_10be_number": "10BE-001"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["form_10bd_status"], TaxComplianceRecord.Form10BDStatus.REPORTED)
        self.assertEqual(response.data["form_10be_status"], TaxComplianceRecord.Form10BEStatus.ISSUED)

        response = self.client.get(reverse("donations:charity_tax_compliance_export"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("10BD-FY26-001", response.content.decode("utf-8"))
