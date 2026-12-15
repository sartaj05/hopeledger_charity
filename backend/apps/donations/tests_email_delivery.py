from io import StringIO
import json
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase, override_settings


class EmailDeliveryCommandTests(TestCase):
    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
        EMAIL_HOST="smtp.example.com",
        EMAIL_PORT=587,
        EMAIL_HOST_USER="receipts@example.com",
        EMAIL_HOST_PASSWORD="smtp-secret",
        DEFAULT_FROM_EMAIL="no-reply@example.com",
    )
    def test_dry_run_validates_smtp_without_sending(self):
        output = StringIO()

        call_command(
            "check_email_delivery",
            "--recipient",
            "ops@example.com",
            "--dry-run",
            "--format",
            "json",
            stdout=output,
        )

        report = json.loads(output.getvalue())
        self.assertTrue(report["ready"])
        self.assertEqual(report["checks"]["smtp_canary"]["recipient_count"], 1)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
        EMAIL_HOST="smtp.example.com",
        EMAIL_PORT=587,
        EMAIL_HOST_USER="receipts@example.com",
        EMAIL_HOST_PASSWORD="smtp-secret",
        DEFAULT_FROM_EMAIL="no-reply@example.com",
    )
    @patch("apps.donations.management.commands.check_email_delivery.send_mail", return_value=1)
    def test_canary_uses_controlled_recipient(self, send_mail):
        call_command(
            "check_email_delivery",
            "--recipient",
            "ops@example.com",
            stdout=StringIO(),
        )

        send_mail.assert_called_once()
        self.assertEqual(send_mail.call_args.kwargs["recipient_list"], ["ops@example.com"])
