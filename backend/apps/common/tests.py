from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase, override_settings


class OperationalReadinessTests(TestCase):
    @override_settings(DEBUG=False, USE_S3=True)
    @patch(
        "apps.common.management.commands.check_operational_readiness.default_storage.exists",
        return_value=True,
    )
    def test_readiness_command_can_verify_database_storage_and_backup_marker(
        self,
        _mock_exists,
    ):
        output = StringIO()

        call_command(
            "check_operational_readiness",
            "--require-backup-marker",
            stdout=output,
        )

        self.assertIn("Operational readiness checks passed.", output.getvalue())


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

        self.assertEqual(call.call_count, 3)
        self.assertEqual(call.call_args_list[0].args[0], "dispatch_push_notifications")
        self.assertEqual(call.call_args_list[1].args[0], "dispatch_donation_reminders")
        self.assertEqual(call.call_args_list[2].args[0], "dispatch_tax_receipts")
        self.assertIn("Scheduled notification dispatch complete.", output.getvalue())
