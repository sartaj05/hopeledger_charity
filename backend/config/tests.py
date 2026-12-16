from unittest.mock import patch

from django.core.cache import cache
from django.db.utils import OperationalError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle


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

    @patch.object(AnonRateThrottle, "THROTTLE_RATES", {"anon": "1/minute"})
    def test_health_endpoint_rate_limit_returns_retry_signal(self):
        cache.clear()

        first = self.client.get("/api/health/")
        second = self.client.get("/api/health/")

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 429)
        self.assertIn("Retry-After", second.headers)

    @patch.object(ScopedRateThrottle, "THROTTLE_RATES", {"auth": "1/minute"})
    def test_login_has_a_dedicated_authentication_throttle_scope(self):
        cache.clear()

        first = self.client.post(
            "/api/accounts/login/",
            {"login": "missing@example.com", "password": "wrong"},
            format="json",
        )
        second = self.client.post(
            "/api/accounts/login/",
            {"login": "missing@example.com", "password": "wrong"},
            format="json",
        )

        self.assertEqual(first.status_code, 400)
        self.assertEqual(second.status_code, 429)
        self.assertIn("Retry-After", second.headers)
