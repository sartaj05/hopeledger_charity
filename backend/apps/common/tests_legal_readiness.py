from io import StringIO
import json

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import LegalDocument


@override_settings(
    PRIVACY_CONTACT_EMAIL="privacy@example.com",
    GRIEVANCE_OFFICER_EMAIL="grievance@example.com",
    INCIDENT_CONTACT_EMAIL="ops@example.com",
    DEFAULT_FROM_EMAIL="no-reply@example.com",
    PRIVACY_POLICY_VERSION="2026-12",
    LEGAL_LAST_UPDATED="2026-12-10",
    DATA_RETENTION_DAYS=2555,
    EMAIL_VERIFICATION_REQUIRED=True,
)
class LegalReadinessTests(TestCase):
    def test_legal_readiness_requires_published_current_documents(self):
        for slug in ("privacy", "terms", "refunds", "grievance"):
            LegalDocument.objects.create(
                slug=slug,
                version="2026-12",
                title=f"{slug.title()} notice",
                summary="Published legal notice.",
                sections=[{"heading": "Notice", "body": "Reviewed content."}],
                status=LegalDocument.Status.PUBLISHED,
                published_at=timezone.now(),
            )
        output = StringIO()

        call_command("check_legal_readiness", "--format", "json", stdout=output)

        report = json.loads(output.getvalue())
        self.assertTrue(report["ready"])
        self.assertTrue(report["checks"]["published_documents"]["ok"])

    @override_settings(PRIVACY_CONTACT_EMAIL="privacy@hopeledger.local")
    def test_legal_readiness_rejects_placeholder_contacts(self):
        output = StringIO()

        with self.assertRaises(CommandError):
            call_command(
                "check_legal_readiness",
                "--skip-database",
                "--format",
                "json",
                stdout=output,
            )

        report = json.loads(output.getvalue())
        self.assertIn("PRIVACY_CONTACT_EMAIL cannot use a .local domain", report["failures"])
