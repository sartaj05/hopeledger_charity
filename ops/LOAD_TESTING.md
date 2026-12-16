# Backend load testing

The repository includes a read-only Locust profile for repeatable staging
capacity checks. It does not create donations, payments, webhooks, or other
mutable records.

## Install

From the repository root:

```bash
python -m pip install -r ops/requirements-load.txt
```

## Run a headless smoke load

Replace the host with a staging URL. Do not point this profile at production
until the traffic limits and monitoring thresholds have been approved.

```bash
locust -f ops/locustfile.py \
  --host https://staging.example.com \
  --headless \
  --users 10 \
  --spawn-rate 2 \
  --run-time 60s \
  --csv reports/hopeledger-public
```

The profile checks the API health endpoint, public campaign pagination, and
public ledger pagination. HTTP 429 responses are reported by Locust so the
team can distinguish capacity from rate-limit behavior.

For payment, webhook, or authenticated-user testing, use dedicated staging
fixtures and the authenticated E2E workflow instead of generating anonymous
load against mutating endpoints.
