from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import LaunchReadinessEvidence


class LaunchReadinessEvidenceTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="evidence-admin@example.com",
            username="evidence-admin",
            password="StrongPass123!",
        )
        self.user = User.objects.create_user(
            email="evidence-user@example.com",
            username="evidence-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )

    def test_issued_evidence_has_a_verifiable_signature(self):
        evidence = LaunchReadinessEvidence.issue(
            environment=LaunchReadinessEvidence.Environment.STAGING,
            status=LaunchReadinessEvidence.Status.READY,
            report={"ready": True, "checks": {"database": {"ok": True}}},
            git_revision="abc123",
            recorded_by=self.admin,
        )

        self.assertTrue(evidence.has_valid_signature())
        evidence.report = {"ready": False}
        evidence.save(update_fields=["report"])
        self.assertFalse(evidence.has_valid_signature())

    def test_superadmin_can_record_and_list_evidence(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse("dashboard:launch_evidence"),
            {
                "environment": "PRODUCTION",
                "status": "NOT_READY",
                "report": {"ready": False, "failures": ["SMTP missing"]},
                "git_revision": "release-2026-12-16",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["signature_valid"])
        self.assertEqual(LaunchReadinessEvidence.objects.count(), 1)

        listing = self.client.get(reverse("dashboard:launch_evidence"))
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(listing.data["count"], 1)

    def test_non_admin_cannot_read_evidence(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("dashboard:launch_evidence"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(ADMIN_STEP_UP_REQUIRED=True)
    def test_recording_requires_step_up_when_enabled(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse("dashboard:launch_evidence"),
            {
                "environment": "STAGING",
                "status": "READY",
                "report": {"ready": True},
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
