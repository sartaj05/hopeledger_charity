from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile

from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import HelpRequest, HelpRequestDocument


class HelpRequestApiTests(APITestCase):
    def test_normal_user_can_create_livelihood_request(self):
        user = User.objects.create_user(
            email="livelihood-user@example.com",
            username="livelihood-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
            role=User.UserRole.NORMAL_USER,
        )
        self.client.force_authenticate(user=user)

        response = self.client.post(
            reverse("help_requests:my_help_requests"),
            {
                "full_name": "Asha Verma",
                "beneficiary_relationship": "Neighbour",
                "phone_number": "9876543210",
                "city": "Noida",
                "state": "Uttar Pradesh",
                "pincode": "201301",
                "category": HelpRequest.RequestCategory.LIVELIHOOD,
                "title": "Support for a tailoring shop",
                "reason": (
                    "Requesting a sewing machine and starter materials to open "
                    "a small tailoring shop and earn a stable income."
                ),
                "required_amount": "45000.00",
                "is_urgent": False,
                "business_type": "Tailoring shop",
                "business_plan": "Open a tailoring shop serving the local community.",
                "equipment_needed": "Sewing machine and starter materials",
                "beneficiary_skills": "Tailoring and garment repair",
                "beneficiary_consent": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        help_request = HelpRequest.objects.get(id=response.data["id"])
        self.assertEqual(
            help_request.category,
            HelpRequest.RequestCategory.LIVELIHOOD,
        )

    def test_superadmin_must_verify_documents_before_approving_request(self):
        requester = User.objects.create_user(
            email="beneficiary-user@example.com",
            username="beneficiary-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        help_request = HelpRequest.objects.create(
            requester=requester,
            full_name="Ravi Kumar",
            beneficiary_relationship="Brother",
            phone_number="9876543210",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            category=HelpRequest.RequestCategory.MEDICAL,
            title="Medical treatment support",
            reason="Support is needed for hospital treatment.",
            required_amount="25000.00",
        )
        document = HelpRequestDocument.objects.create(
            help_request=help_request,
            document_type=HelpRequestDocument.DocumentType.MEDICAL_BILL,
            title="Hospital bill",
            file=SimpleUploadedFile("hospital-bill.pdf", b"medical proof"),
            uploaded_by=requester,
        )
        admin = User.objects.create_superuser(
            email="help-review-admin@example.com",
            username="help-review-admin",
            password="StrongPass123!",
        )
        self.client.force_authenticate(user=admin)

        blocked_approval = self.client.post(
            reverse("help_requests:verify_help_request", kwargs={"pk": help_request.id}),
            {"note": "Reviewed"},
            format="json",
        )
        self.assertEqual(blocked_approval.status_code, status.HTTP_400_BAD_REQUEST)

        verify_document = self.client.post(
            reverse(
                "help_requests:verify_help_request_document",
                kwargs={"pk": help_request.id, "document_id": document.id},
            ),
            format="json",
        )
        self.assertEqual(verify_document.status_code, status.HTTP_200_OK)

        approval = self.client.post(
            reverse("help_requests:verify_help_request", kwargs={"pk": help_request.id}),
            {"note": "Documents verified and approved."},
            format="json",
        )
        self.assertEqual(approval.status_code, status.HTTP_200_OK)
        help_request.refresh_from_db()
        self.assertEqual(
            help_request.verification_status,
            HelpRequest.VerificationStatus.VERIFIED,
        )

    def test_verification_officer_can_verify_documents_and_help_request(self):
        requester = User.objects.create_user(
            email="officer-beneficiary@example.com",
            username="officer-beneficiary",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        help_request = HelpRequest.objects.create(
            requester=requester,
            full_name="Meena Devi",
            beneficiary_relationship="Mother",
            phone_number="9876543210",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            category=HelpRequest.RequestCategory.MEDICAL,
            title="Medical support review",
            reason="Medical treatment support is required.",
            required_amount="12000.00",
        )
        document = HelpRequestDocument.objects.create(
            help_request=help_request,
            document_type=HelpRequestDocument.DocumentType.MEDICAL_BILL,
            title="Medical bill",
            file=SimpleUploadedFile("officer-medical-bill.pdf", b"medical proof"),
            uploaded_by=requester,
        )
        officer = User.objects.create_user(
            email="verification-officer@example.com",
            username="verification-officer",
            password="StrongPass123!",
            role=User.UserRole.VERIFICATION_OFFICER,
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=officer)

        verify_document = self.client.post(
            reverse(
                "help_requests:verify_help_request_document",
                kwargs={"pk": help_request.id, "document_id": document.id},
            ),
            format="json",
        )
        self.assertEqual(verify_document.status_code, status.HTTP_200_OK)

        approval = self.client.post(
            reverse("help_requests:verify_help_request", kwargs={"pk": help_request.id}),
            {"note": "Evidence reviewed by Verification Officer."},
            format="json",
        )
        self.assertEqual(approval.status_code, status.HTTP_200_OK)

    def test_document_download_requires_owner_or_reviewer(self):
        requester = User.objects.create_user(
            email="document-owner@example.com",
            username="document-owner",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        other_user = User.objects.create_user(
            email="document-other@example.com",
            username="document-other",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        help_request = HelpRequest.objects.create(
            requester=requester,
            full_name="Document Owner",
            phone_number="9876543210",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            category=HelpRequest.RequestCategory.OTHER,
            title="Private document request",
            reason="Private supporting document.",
            required_amount="1000.00",
        )
        document = HelpRequestDocument.objects.create(
            help_request=help_request,
            title="Private proof",
            file=SimpleUploadedFile("private-proof.pdf", b"private content"),
            uploaded_by=requester,
        )
        endpoint = reverse(
            "help_requests:download_help_request_document",
            kwargs={"pk": help_request.id, "document_id": document.id},
        )

        self.client.force_authenticate(user=other_user)
        denied = self.client.get(endpoint)
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=requester)
        allowed = self.client.get(endpoint)
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)
        self.assertEqual(b"".join(allowed.streaming_content), b"private content")
