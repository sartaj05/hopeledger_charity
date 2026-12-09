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
