import json
from unittest import TestCase
from unittest.mock import patch

from ops.deployment_smoke import (
    normalize_api_health_url,
    probe_once,
    validate_health_payload,
)


class FakeResponse:
    def __init__(self, status, body):
        self.status = status
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return self.body


class DeploymentSmokeTests(TestCase):
    def test_api_health_url_uses_v1_contract(self):
        self.assertEqual(
            normalize_api_health_url("https://api.example/api"),
            "https://api.example/api/v1/health/",
        )
        self.assertEqual(
            normalize_api_health_url("https://api.example/api/v1/"),
            "https://api.example/api/v1/health/",
        )

    def test_valid_health_payload(self):
        self.assertIsNone(
            validate_health_payload(
                {"status": "ok", "database": "ok", "storage": "ok"}
            )
        )


    def test_degraded_health_payload_is_reported(self):
        failure = validate_health_payload(
            {"status": "degraded", "database": "ok", "storage": "unavailable"}
        )
        self.assertIn("status='degraded'", failure)
        self.assertIn("storage='unavailable'", failure)


    @patch("ops.deployment_smoke.fetch")
    def test_probe_requires_healthy_api_and_nonempty_web(self, mock_fetch):
        mock_fetch.side_effect = [
            (
                200,
                json.dumps(
                    {"status": "ok", "database": "ok", "storage": "ok"}
                ).encode(),
            ),
            (200, b"<html>HopeLedger</html>"),
        ]

        self.assertEqual(
            probe_once("https://api.example/health/", "https://web.example/", 5),
            [],
        )


    @patch("ops.deployment_smoke.fetch")
    def test_probe_reports_degraded_api(self, mock_fetch):
        mock_fetch.side_effect = [
            (
                200,
                b'{"status":"degraded","database":"ok","storage":"unavailable"}',
            ),
            (200, b"<html>HopeLedger</html>"),
        ]

        failures = probe_once("https://api.example/health/", "https://web.example/", 5)
        self.assertEqual(
            failures,
            [
                "API health is not fully ready: status='degraded'; storage='unavailable'"
            ],
        )
