from rest_framework import status
from rest_framework.test import APITestCase


class ApiV1ContractTests(APITestCase):
    def test_version_root_declares_stable_contract(self):
        response = self.client.get("/api/v1/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["version"], "v1")
        self.assertEqual(response.data["status"], "stable")
        self.assertEqual(response.data["base_path"], "/api/v1/")

    def test_versioned_public_routes_match_expected_shapes(self):
        health = self.client.get("/api/v1/health/")
        self.assertIn(health.status_code, {status.HTTP_200_OK, status.HTTP_503_SERVICE_UNAVAILABLE})
        self.assertTrue({"status", "database", "storage"}.issubset(health.data.keys()))

        campaigns = self.client.get("/api/v1/charities/campaigns/public/")
        self.assertEqual(campaigns.status_code, status.HTTP_200_OK)
        self.assertTrue(isinstance(campaigns.data, list) or isinstance(campaigns.data.get("results"), list))

        ledger = self.client.get("/api/v1/donations/ledger/")
        self.assertEqual(ledger.status_code, status.HTTP_200_OK)
        self.assertTrue(isinstance(ledger.data, list) or isinstance(ledger.data.get("results"), list))

    def test_legacy_public_routes_remain_compatible(self):
        legacy = self.client.get("/api/charities/campaigns/public/")
        versioned = self.client.get("/api/v1/charities/campaigns/public/")

        self.assertEqual(legacy.status_code, status.HTTP_200_OK)
        self.assertEqual(versioned.status_code, status.HTTP_200_OK)
        self.assertEqual(type(legacy.data), type(versioned.data))
