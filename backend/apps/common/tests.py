from io import StringIO
import json
from datetime import timedelta
import logging
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.common.backup_verification import (
    BackupMarkerValidationError,
    verify_backup_marker,
)
from apps.common.logging import AlertWebhookHandler, StructuredJSONFormatter
from apps.common.storage_security import private_storage_failures


class OperationalReadinessTests(TestCase):
    @override_settings(AWS_S3_QUERYSTRING_AUTH=True)
    def test_private_storage_requires_https_signed_urls(self):
        class SignedS3Storage:
            querystring_auth = True
            __module__ = "storages.backends.s3"

            def url(self, _key):
                return "https://bucket.example/object?X-Amz-Signature=test"

        self.assertEqual(private_storage_failures(SignedS3Storage(), "probe.txt"), [])

    def test_private_storage_rejects_unsigned_urls(self):
        class PublicStorage:
            querystring_auth = False
            __module__ = "django.core.files.storage"

            def url(self, _key):
                return "http://public.example/object"

        failures = private_storage_failures(PublicStorage(), "probe.txt")
        self.assertIn("storage backend must be django-storages S3", failures)
        self.assertIn("storage query-string authentication is disabled", failures)
        self.assertIn("storage signed URL must use HTTPS", failures)
        self.assertIn("storage URL is not signed", failures)

    @override_settings(PAYMENT_OPERATING_MODE="DEMO_ONLY")
    def test_demo_readiness_checks_database_migrations_and_payment_mode(self):
        output = StringIO()

        call_command("check_demo_readiness", stdout=output)

        self.assertIn("Demo readiness checks passed.", output.getvalue())

    @override_settings(DEBUG=False, USE_S3=True)
    @patch(
        "apps.common.management.commands.check_operational_readiness.default_storage.exists",
        return_value=True,
    )
    @patch(
        "apps.common.management.commands.check_operational_readiness.verify_backup_marker",
        return_value={"backup_id": "test-backup"},
    )
    def test_readiness_command_can_verify_database_storage_and_backup_marker(
        self,
        _mock_marker,
        _mock_exists,
    ):
        output = StringIO()

        call_command(
            "check_operational_readiness",
            "--require-backup-marker",
            stdout=output,
        )

        self.assertIn("Operational readiness checks passed.", output.getvalue())

    @override_settings(
        DEBUG=False,
        USE_S3=True,
        AWS_STORAGE_BUCKET_NAME="hopeledger-test",
        AWS_S3_REGION_NAME="ap-south-1",
        FRONTEND_BASE_URL="https://app.example.com",
        CORS_ALLOWED_ORIGINS=["https://app.example.com"],
        CSRF_TRUSTED_ORIGINS=["https://app.example.com"],
        EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
        EMAIL_HOST="smtp.example.com",
        EMAIL_HOST_USER="receipts@example.com",
        EMAIL_HOST_PASSWORD="secret",
        PRIVACY_CONTACT_EMAIL="privacy@example.com",
        GRIEVANCE_OFFICER_EMAIL="grievance@example.com",
        INCIDENT_CONTACT_EMAIL="ops@example.com",
        LOG_LEVEL="INFO",
        LOG_FORMAT="json",
        ERROR_ALERT_WEBHOOK_URL="https://alerts.example.com/hook",
        ERROR_ALERT_WEBHOOK_AUTH_TOKEN="test-token",
        ERROR_ALERT_TIMEOUT_SECONDS=5,
        ERROR_ALERT_COOLDOWN_SECONDS=300,
        ADMIN_STEP_UP_REQUIRED=True,
        EMAIL_VERIFICATION_REQUIRED=True,
        PAYMENT_OPERATING_MODE="DEMO_ONLY",
    )
    @patch(
        "apps.common.management.commands.check_production_readiness.private_storage_failures",
        return_value=[],
    )
    @patch(
        "apps.common.management.commands.check_production_readiness.default_storage.exists",
        return_value=True,
    )
    @patch(
        "apps.common.management.commands.check_production_readiness.verify_backup_marker",
        return_value={"backup_id": "test-backup"},
    )
    def test_production_readiness_allows_demo_staging_mode(
        self,
        _mock_marker,
        _mock_exists,
        _mock_private_storage,
    ):
        output = StringIO()

        call_command("check_production_readiness", "--allow-demo", stdout=output)

        self.assertIn("Production readiness checks passed.", output.getvalue())

    @override_settings(
        DEBUG=False,
        USE_S3=True,
        AWS_STORAGE_BUCKET_NAME="hopeledger-test",
        AWS_S3_REGION_NAME="ap-south-1",
        FRONTEND_BASE_URL="https://app.example.com",
        CORS_ALLOWED_ORIGINS=["https://app.example.com"],
        CSRF_TRUSTED_ORIGINS=["https://app.example.com"],
        EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
        EMAIL_HOST="smtp.example.com",
        EMAIL_HOST_USER="receipts@example.com",
        EMAIL_HOST_PASSWORD="secret",
        PRIVACY_CONTACT_EMAIL="privacy@example.com",
        GRIEVANCE_OFFICER_EMAIL="grievance@example.com",
        INCIDENT_CONTACT_EMAIL="ops@example.com",
        LOG_LEVEL="INFO",
        LOG_FORMAT="json",
        ERROR_ALERT_WEBHOOK_URL="https://alerts.example.com/hook",
        ERROR_ALERT_WEBHOOK_AUTH_TOKEN="test-token",
        ERROR_ALERT_TIMEOUT_SECONDS=5,
        ERROR_ALERT_COOLDOWN_SECONDS=300,
        ADMIN_STEP_UP_REQUIRED=True,
        EMAIL_VERIFICATION_REQUIRED=True,
        PAYMENT_OPERATING_MODE="DEMO_ONLY",
    )
    @patch(
        "apps.common.management.commands.check_production_readiness.private_storage_failures",
        return_value=[],
    )
    @patch(
        "apps.common.management.commands.check_production_readiness.default_storage.exists",
        return_value=True,
    )
    @patch(
        "apps.common.management.commands.check_production_readiness.verify_backup_marker",
        return_value={"backup_id": "test-backup"},
    )
    def test_production_readiness_json_report_is_machine_readable(
        self,
        _mock_marker,
        _mock_exists,
        _mock_private_storage,
    ):
        output = StringIO()

        call_command(
            "check_production_readiness",
            "--allow-demo",
            "--format",
            "json",
            stdout=output,
        )

        report = json.loads(output.getvalue())
        self.assertTrue(report["ready"])
        self.assertTrue(report["checks"]["storage"]["ok"])
        self.assertTrue(report["checks"]["payments"]["ok"])
        self.assertEqual(report["failures"], [])

    @override_settings(DEBUG=True, PAYMENT_OPERATING_MODE="DEMO_ONLY")
    def test_local_environment_profile_matches_deployment_templates(self):
        output = StringIO()

        call_command(
            "check_environment_profile",
            "--profile",
            "local",
            stdout=output,
        )

        self.assertIn("template parity is valid", output.getvalue())

    @override_settings(
        DEBUG=False,
        SECRET_KEY="production-secret-key-with-more-than-fifty-characters-123456789",
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        USE_S3=True,
        SECURE_SSL_REDIRECT=True,
        AWS_STORAGE_BUCKET_NAME="hopeledger-production",
        AWS_S3_REGION_NAME="ap-south-1",
        FRONTEND_BASE_URL="https://app.hopeledger.example",
        CORS_ALLOWED_ORIGINS=["https://app.hopeledger.example"],
        CSRF_TRUSTED_ORIGINS=["https://app.hopeledger.example"],
        LOG_LEVEL="INFO",
        LOG_FORMAT="json",
        ERROR_ALERT_WEBHOOK_URL="https://alerts.example/hook",
        ADMIN_STEP_UP_REQUIRED=True,
        EMAIL_VERIFICATION_REQUIRED=True,
    )
    def test_production_environment_profile_accepts_exact_frontend_origins(self):
        output = StringIO()

        call_command(
            "check_environment_profile",
            "--profile",
            "production",
            "--format",
            "json",
            stdout=output,
        )

        report = json.loads(output.getvalue())
        self.assertTrue(report["checks"]["runtime_profile"]["ok"])
        self.assertEqual(report["failures"], [])

    @override_settings(
        DEBUG=False,
        SECRET_KEY="production-secret-key-with-more-than-fifty-characters-123456789",
        PAYMENT_OPERATING_MODE="CHARITY_MERCHANT",
        USE_S3=True,
        SECURE_SSL_REDIRECT=True,
        AWS_STORAGE_BUCKET_NAME="hopeledger-production",
        AWS_S3_REGION_NAME="ap-south-1",
        FRONTEND_BASE_URL="https://app.hopeledger.example",
        CORS_ALLOWED_ORIGINS=["https://unapproved.example"],
        CSRF_TRUSTED_ORIGINS=["https://app.hopeledger.example"],
        LOG_LEVEL="INFO",
        LOG_FORMAT="json",
        ERROR_ALERT_WEBHOOK_URL="https://alerts.example/hook",
        ADMIN_STEP_UP_REQUIRED=True,
        EMAIL_VERIFICATION_REQUIRED=True,
    )
    def test_production_environment_profile_rejects_origin_drift(self):
        output = StringIO()

        with self.assertRaises(CommandError):
            call_command(
                "check_environment_profile",
                "--profile",
                "production",
                "--format",
                "json",
                stdout=output,
            )

        report = json.loads(output.getvalue())
        self.assertIn(
            "CORS_ALLOWED_ORIGINS must exactly match FRONTEND_BASE_URL",
            report["failures"],
        )

    @override_settings(
        DEBUG=False,
        PAYMENT_OPERATING_MODE="DEMO_ONLY",
        USE_S3=True,
        SECURE_SSL_REDIRECT=True,
        AWS_STORAGE_BUCKET_NAME="hopeledger-test",
        AWS_S3_REGION_NAME="ap-south-1",
        FRONTEND_BASE_URL="https://staging.example.com",
        CORS_ALLOWED_ORIGINS=["https://staging.example.com"],
        CSRF_TRUSTED_ORIGINS=["https://staging.example.com"],
        EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
        EMAIL_HOST="smtp.example.com",
        EMAIL_HOST_USER="receipts@example.com",
        EMAIL_HOST_PASSWORD="secret",
        PRIVACY_CONTACT_EMAIL="privacy@example.com",
        GRIEVANCE_OFFICER_EMAIL="grievance@example.com",
        INCIDENT_CONTACT_EMAIL="ops@example.com",
        LOG_LEVEL="INFO",
        LOG_FORMAT="json",
        ERROR_ALERT_WEBHOOK_URL="https://alerts.example.com/hook",
        ERROR_ALERT_TIMEOUT_SECONDS=5,
        ERROR_ALERT_COOLDOWN_SECONDS=300,
        ADMIN_STEP_UP_REQUIRED=True,
        EMAIL_VERIFICATION_REQUIRED=True,
    )
    @patch(
        "apps.common.management.commands.check_production_readiness.private_storage_failures",
        return_value=[],
    )
    @patch(
        "apps.common.management.commands.check_production_readiness.default_storage.exists",
        return_value=True,
    )
    @patch(
        "apps.common.management.commands.check_production_readiness.verify_backup_marker",
        return_value={"backup_id": "test-backup"},
    )
    def test_staging_launch_gate_combines_reports(
        self,
        _mock_marker,
        _mock_exists,
        _mock_private_storage,
    ):
        output = StringIO()

        call_command(
            "check_launch_gate",
            "--profile",
            "staging",
            "--format",
            "json",
            stdout=output,
        )

        report = json.loads(output.getvalue())
        self.assertTrue(report["ready"])
        self.assertTrue(report["checks"]["environment_profile"]["ready"])
        self.assertTrue(report["checks"]["production_readiness"]["ready"])

    @override_settings(USE_S3=True)
    @patch(
        "apps.common.management.commands.check_backup_restore.verify_backup_marker",
        return_value={
            "backup_id": "test-backup",
            "source_database": "hopeledger",
            "restored_at": "2026-12-14T08:00:00+00:00",
            "verified_at": "2026-12-14T08:30:00+00:00",
            "verified_by": "ops@example.com",
            "age_days": 0,
        },
    )
    def test_backup_restore_command_reports_verified_marker(self, _mock_marker):
        output = StringIO()

        call_command("check_backup_restore", "--format", "json", stdout=output)

        report = json.loads(output.getvalue())
        self.assertTrue(report["ready"])
        self.assertEqual(report["marker"]["backup_id"], "test-backup")

    def test_backup_marker_rejects_stale_verification(self):
        class StaleStorage:
            def exists(self, _key):
                return True

            def open(self, _key, mode="rb"):
                marker = {
                    "backup_id": "old-backup",
                    "source_database": "hopeledger",
                    "restored_at": (timezone.now() - timedelta(days=9)).isoformat(),
                    "verified_at": (timezone.now() - timedelta(days=8)).isoformat(),
                    "verified_by": "ops@example.com",
                }
                return StringIO(json.dumps(marker))

        with self.assertRaisesMessage(
            BackupMarkerValidationError,
            "backup restore marker is older than 7 days",
        ):
            verify_backup_marker(StaleStorage(), "marker.json")

    def test_structured_formatter_redacts_sensitive_values(self):
        record = logging.LogRecord(
            "apps.donations",
            logging.ERROR,
            __file__,
            1,
            "payment token=%s password=%s",
            ("abc123", "dont-log-me"),
            None,
        )

        report = json.loads(StructuredJSONFormatter().format(record))

        self.assertEqual(report["level"], "ERROR")
        self.assertNotIn("abc123", report["message"])
        self.assertNotIn("dont-log-me", report["message"])
        self.assertIn("[REDACTED]", report["message"])

    @override_settings(
        ERROR_ALERT_WEBHOOK_URL="https://alerts.example.com/hook",
        ERROR_ALERT_WEBHOOK_AUTH_TOKEN="test-token",
        ERROR_ALERT_COOLDOWN_SECONDS=0,
    )
    @patch("apps.common.logging.urllib.request.urlopen")
    def test_alert_handler_routes_redacted_error_payload(self, urlopen):
        record = logging.LogRecord(
            "apps.donations",
            logging.ERROR,
            __file__,
            1,
            "payment token=%s",
            ("abc123",),
            None,
        )

        AlertWebhookHandler().emit(record)

        request = urlopen.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["event"], "application_error")
        self.assertNotIn("abc123", payload["message"])
        self.assertEqual(request.headers["Authorization"], "Bearer test-token")


class ScheduledNotificationDispatchTests(TestCase):
    @patch("apps.common.management.commands.dispatch_scheduled_notifications.call_command")
    def test_scheduler_runs_push_and_donation_reminder_dispatchers(self, call):
        output = StringIO()

        call_command(
            "dispatch_scheduled_notifications",
            "--limit",
            "25",
            stdout=output,
        )

        self.assertEqual(call.call_count, 5)
        self.assertEqual(call.call_args_list[0].args[0], "dispatch_push_notifications")
        self.assertEqual(call.call_args_list[1].args[0], "dispatch_donation_reminders")
        self.assertEqual(call.call_args_list[2].args[0], "backfill_tax_receipts")
        self.assertEqual(call.call_args_list[3].args[0], "scan_fraud_risk")
        self.assertEqual(call.call_args_list[4].args[0], "dispatch_tax_receipts")
        self.assertIn("Scheduled notification dispatch complete.", output.getvalue())
