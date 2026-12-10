from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import LegalDocument, User


class LegalDocumentTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="legal-admin@example.com",
            username="legal-admin",
            password="StrongPass123!",
        )

    def document_payload(self, version):
        return {
            "slug": "privacy",
            "version": version,
            "title": "Privacy notice",
            "summary": "A plain-language privacy notice.",
            "sections": [
                {"heading": "Data use", "body": "We use data to provide the service."},
            ],
        }

    def test_admin_can_publish_one_version_and_public_endpoint_resolves_it(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse("accounts:admin_legal_documents"),
            self.document_payload("2026-12"),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        document_id = response.data["id"]

        response = self.client.post(
            reverse(
                "accounts:admin_legal_document_publish",
                kwargs={"pk": document_id},
            ),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], LegalDocument.Status.PUBLISHED)

        self.client.force_authenticate(user=None)
        response = self.client.get(
            reverse("accounts:public_legal_document", kwargs={"slug": "privacy"}),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["version"], "2026-12")
        self.assertEqual(response.data["sections"][0]["heading"], "Data use")

    def test_publishing_new_version_archives_previous_version(self):
        first = LegalDocument.objects.create(
            **self.document_payload("2026-12"),
            status=LegalDocument.Status.PUBLISHED,
        )
        second = LegalDocument.objects.create(**self.document_payload("2027-01"))
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse(
                "accounts:admin_legal_document_publish",
                kwargs={"pk": second.id},
            ),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        first.refresh_from_db()
        self.assertEqual(first.status, LegalDocument.Status.ARCHIVED)
