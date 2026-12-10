# HopeLedger architecture

## System overview

```text
React + Vite
    |
    | HTTPS JSON API with JWT bearer tokens
    v
Django + Django REST Framework
    |
    +-- Accounts and role-based permissions
    +-- Help requests and protected documents
    +-- Charity KYC and campaigns
    +-- Razorpay orders, signatures, webhooks, refunds
    +-- Public ledger and PDF receipts
    +-- Fraud alerts, notifications, support tickets
    +-- Audit log for sensitive business actions
    |
    v
PostgreSQL
```

## Roles

- `NORMAL_USER`: creates help requests and makes donations.
- `CHARITY`: submits KYC information, creates campaigns, and views received donations.
- `VERIFICATION_OFFICER`: reviews verification work when enabled by the platform.
- `SUPERADMIN`: approves organizations, requests, campaigns, refunds, fraud alerts, and support tickets.

Permissions are enforced in the API. React route guards improve user experience,
but they are not treated as a security boundary.

## Important business flows

### Help request verification

1. A normal user submits a request.
2. Supporting files are uploaded through an authenticated endpoint.
3. A reviewer verifies each document.
4. SuperAdmin approves or rejects the request.
5. Only approved and public requests appear in public APIs.

Document files are not exposed as public media URLs. An authenticated owner or
reviewer receives the file through a permission-checked download endpoint, and the
download is audited.

### Donation payment

1. The API validates the receiver and amount.
2. A Razorpay order is created and stored as pending.
3. The client completes payment with Razorpay.
4. The API verifies the payment signature.
5. Razorpay webhooks reconcile captured or failed payments.
6. Gateway event IDs prevent duplicate webhook processing.
7. A successful donation creates a public ledger entry and downloadable receipt.

The webhook is the final reconciliation authority; the browser callback alone is
not trusted as proof of settlement.

### Payment operating modes

The deployment selects exactly one payment operating mode with
`PAYMENT_OPERATING_MODE`:

- `CHARITY_MERCHANT`: each approved charity is onboarded as the receiving
  merchant. Production requires `PAYMENT_MERCHANT_SETTLEMENT_ENABLED=true`, an
  active merchant account on the charity record, and a Razorpay Route/linked
  account agreement. One-time orders include the recipient transfer metadata.
- `HOPELEDGER_AGGREGATOR`: HopeLedger may create orders only after a licensed
  PA/escrow arrangement is approved and configured with
  `PAYMENT_AGGREGATOR_COMPLIANCE_APPROVED=true`,
  `PAYMENT_AGGREGATOR_SETTLEMENT_ENABLED=true`, and non-empty escrow and
  authorization references. The configuration is an integration gate, not a
  substitute for RBI authorization, contracts, or operational settlement
  controls.
- `DEMO_ONLY`: real payment order and recurring authorization creation is
  disabled. This is the default when `DEBUG=False` unless another mode is
  explicitly configured and passes its production checks. The Render service
  template sets this mode explicitly; local mock donations remain available
  only while `DEBUG=True`.

Super-admin payment onboarding is recorded at
`/api/charities/admin/<id>/payment-onboarding/`. Recurring payments remain
disabled in charity-merchant mode until their settlement route is implemented;
this prevents an authorization on the platform account from being mistaken for
recipient settlement.

### Foreign-source donation controls

Foreign-source donations are classified from the donor country code and are
blocked unless the receiving charity is approved, verified, unblocked, marked
as FCRA-enabled, and has either an FCRA registration number or documented prior
permission. Individual help-request donations are never eligible for a foreign
source. Reviewers manage the evidence and acceptance flag through
`/api/charities/admin/<id>/fcra/`; the web admin exposes the same controls.

### Auditability

Business events such as registration, authentication, approvals, payment changes,
document verification, refunds, and support actions are recorded with actor,
target, severity, IP address, and metadata. Low-risk repeated read events may be
deduplicated for a short interval to avoid filling the database on page refresh.

## Deployment boundary

- React is deployed as a static site.
- Django runs behind Gunicorn in the backend container.
- PostgreSQL is managed separately from the application container.
- Uploaded files must use durable object storage before real document processing.
- Secrets are platform environment variables and are never committed.
- `/api/health/` checks both the API process and PostgreSQL availability.

See [`DEPLOYMENT.md`](../DEPLOYMENT.md) for local and Render deployment steps.

## Testing strategy

- Django unit/API tests cover authentication, permissions, payment verification,
  webhooks, support tickets, document verification, and health checks.
- React ESLint and production build run in CI.
- Playwright smoke tests cover public rendering, login form accessibility, and
  unauthenticated route protection.
- Load testing should be run against a staging database, never against live
  Razorpay or real beneficiary documents.

## Known production boundaries

The free deployment profile is appropriate for a portfolio or interview demo,
not for storing real beneficiary documents or processing unrestricted donations.
Before public launch, add durable private object storage, tested backups, privacy
retention rules, operational alerting, and a legal review of Indian donation/tax
requirements.
