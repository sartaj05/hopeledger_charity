from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import CharityOrganization


class CharityPrivacyApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="charity-reviewer@example.com",
            username="charity-reviewer",
            password="StrongPass123!",
        )
        self.charity_user = User.objects.create_user(
            email="public-charity@example.com",
            username="public-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Seva Foundation",
            registration_number="NGO-PRIVACY-001",
            pan_number="ABCDE1234F",
            ngo_darpan_id="DARPAN-PRIVATE-001",
            tax_approval_number="80G-PRIVATE-001",
            contact_person_name="Private Contact",
            contact_email="private-contact@example.com",
            contact_phone="9876543210",
            address="Private office address",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="Public mission",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            certificate_document=SimpleUploadedFile(
                "certificate.pdf", b"private certificate", content_type="application/pdf"
            ),
        )

    def test_public_charity_detail_does_not_expose_private_kyc(self):
        response = self.client.get(
            reverse("charities:charity_detail", kwargs={"pk": self.charity.id})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("pan_number", response.data)
        self.assertNotIn("ngo_darpan_id", response.data)
        self.assertNotIn("tax_approval_number", response.data)
        self.assertNotIn("contact_email", response.data)
        self.assertNotIn("certificate_document", response.data)
        self.assertNotIn("certificate_download_url", response.data)

    def test_certificate_download_requires_owner_or_reviewer(self):
        response = self.client.get(
            reverse(
                "charities:charity_certificate_download",
                kwargs={"pk": self.charity.id},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.admin)
        response = self.client.get(
            reverse(
                "charities:charity_certificate_download",
                kwargs={"pk": self.charity.id},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(b"".join(response.streaming_content), b"private certificate")
