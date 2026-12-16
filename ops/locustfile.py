"""Repeatable public API load profile for HopeLedger.

Run from the repository root, for example:

    locust -f ops/locustfile.py --host https://staging.example.com \
        --headless -u 10 -r 2 -t 60s

The profile intentionally exercises only read-only public endpoints. Payment
creation, webhook delivery, and authenticated mutation flows must be tested
with dedicated staging fixtures and are not safe to generate here.
"""

from locust import HttpUser, between, task


class HopeLedgerPublicUser(HttpUser):
    """Anonymous traffic pattern used for smoke-level capacity checks."""

    wait_time = between(1, 3)

    @task(3)
    def health_check(self):
        self.client.get("/api/health/", name="GET /api/health/")

    @task(2)
    def public_campaigns(self):
        self.client.get(
            "/api/charities/campaigns/public/?page_size=10",
            name="GET /api/charities/campaigns/public/",
        )

    @task(1)
    def public_ledger(self):
        self.client.get(
            "/api/donations/ledger/?page_size=10",
            name="GET /api/donations/ledger/",
        )
