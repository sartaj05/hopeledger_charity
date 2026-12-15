from io import StringIO
import json
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase, override_settings


class MonitoringProbeTests(TestCase):
    @override_settings(ERROR_ALERT_WEBHOOK_URL="https://alerts.example/hook")
    def test_alert_webhook_dry_run_does_not_send(self):
        output = StringIO()

        with patch("apps.common.management.commands.check_alert_webhook.urllib.request.urlopen") as urlopen:
            call_command(
                "check_alert_webhook",
                "--dry-run",
                "--format",
                "json",
                stdout=output,
            )

        self.assertTrue(json.loads(output.getvalue())["ready"])
        urlopen.assert_not_called()

    @override_settings(
        ERROR_ALERT_WEBHOOK_URL="https://alerts.example/hook",
        ERROR_ALERT_WEBHOOK_AUTH_TOKEN="probe-token",
    )
    @patch("apps.common.management.commands.check_alert_webhook.urllib.request.urlopen")
    def test_alert_webhook_probe_posts_without_printing_endpoint(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.status = 204
        output = StringIO()

        call_command("check_alert_webhook", "--format", "json", stdout=output)

        report = json.loads(output.getvalue())
        self.assertTrue(report["ready"])
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("Authorization"), "Bearer probe-token")
        self.assertNotIn("alerts.example", output.getvalue())
