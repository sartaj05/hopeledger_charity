from unittest.mock import patch

from django.db.utils import OperationalError
from django.test import TestCase
from rest_framework.test import APIClient


class HealthCheckTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_check_reports_api_and_database_ready(self):
        response = self.client.get("/api/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "database": "ok", "storage": "ok"},
        )
        self.assertRegex(response["X-Request-ID"], r"^[a-f0-9]{32}$")

    @patch("config.urls.connection.cursor", side_effect=OperationalError)
    def test_health_check_reports_database_unavailable(self, _mock_cursor):
        response = self.client.get("/api/health/")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {
                "status": "degraded",
                "database": "unavailable",
                "storage": "ok",
            },
        )

    @patch("config.urls.default_storage.exists", side_effect=OSError)
    def test_health_check_reports_storage_unavailable(self, _mock_exists):
        response = self.client.get("/api/health/")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {
                "status": "degraded",
                "database": "ok",
                "storage": "unavailable",
            },
        )
