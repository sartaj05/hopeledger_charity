# Deployment guide

## Local verification

From `backend/`:

```powershell
$env:DEBUG = "true"
python manage.py check
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py runserver
```

From `frontend/`:

```powershell
npm ci
npm run lint
npm run build
npx playwright install chromium
npm run test:e2e
```

## Render deployment

The root `render.yaml` defines one Docker web service for Django, one Render
cron service for queued push delivery, and one static site for Vite. Create the
services from the repository blueprint, then provide the values marked
`sync: false` in the Render dashboard.

The production blueprint explicitly sets `DEBUG=False`,
`SECURE_SSL_REDIRECT=True`, and `RUN_MIGRATIONS_ON_START=True`. Keep the API
and cron service's migration and secret settings aligned; the cron service must
use the same database and deployment secret values as the API service.

### Staging environment

`render.staging.yaml` is a separate Render blueprint for a production-like
staging environment. Import it as a separate Render environment so staging has
different service names, domains, database credentials, storage, and secrets
from production. It keeps `DEBUG=False`, enables private durable storage, runs
the same migration-on-start container, and hard-codes `DEMO_ONLY` payments so a
staging test cannot accidentally create a live settlement.

Create a dedicated managed PostgreSQL database and a dedicated private
S3-compatible bucket for staging. Set the staging API's `DB_*`, `AWS_*`, SMTP,
monitoring, and legal-contact values in Render. Configure:

- `FRONTEND_BASE_URL`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` to the
  HTTPS staging web domain.
- `VITE_API_BASE_URL` to the HTTPS staging API URL ending in `/api`.
- `ALLOWED_HOSTS` to the staging API host.
- `STORAGE_HEALTHCHECK_KEY` and `BACKUP_VERIFICATION_OBJECT` to staging-only
  object paths.

The `.github/workflows/staging-deploy.yml` workflow triggers the approved Render
staging deploy hook and waits for both the staging web URL and `/api/health/` to
respond over HTTPS. Configure the staging environment secrets
`RENDER_STAGING_DEPLOY_HOOK_URL`, `HOPELEDGER_STAGING_API_BASE_URL`, and
`HOPELEDGER_STAGING_WEB_URL`, then run the existing `staging-smoke.yml` workflow
with the staging E2E account.

Validate the deployed API from its Render shell before running the smoke test:

```powershell
python manage.py check_environment_profile --profile staging --format json
python manage.py check_launch_gate --profile staging --format json
```

The staging profile is intentionally fail-closed for `DEBUG=True`, non-HTTPS
origins, local storage, non-JSON logging, and non-demo payment mode.

### CI/CD release pipeline

`.github/workflows/ci.yml` is the required validation pipeline. It checks Django
system/migration state and tests, React lint/build and browser smoke tests,
Flutter analysis/tests/web build, and Python/Node dependency vulnerabilities.
The `release_gate` job fails closed if any required check fails.

`.github/workflows/release.yml` is the production deployment pipeline. Run it
manually or push a `v*` tag. Configure a protected GitHub `production`
environment with required reviewers, add the `RENDER_DEPLOY_HOOK_URL` secret,
and set the `PRODUCTION_API_BASE_URL` and `PRODUCTION_WEB_URL` environment
variables for the release gate. The protected environment approval is required
before the deploy hook is called. The workflow checks both URLs for HTTPS, the
API `/api` suffix, and the production Render configuration contract without
printing secret values. It first calls the reusable CI workflow, then waits for
the deployed web/API health checks and runs the public Playwright smoke suite
against the production web URL.

Keep a tested `RENDER_ROLLBACK_DEPLOY_HOOK_URL` in the protected production
environment. The manual `.github/workflows/production-rollback.yml` workflow
triggers that known-good Render rollback target and waits for the same web/API
health checks before reporting recovery.

The backend container entrypoint runs `python manage.py migrate --noinput`
before the configured web or cron command. A migration failure prevents that
container from starting. Set `RUN_MIGRATIONS_ON_START=false` only for a
deliberate operator-managed migration process.

Use an external managed PostgreSQL provider for the database. Configure the
backend with `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`.
Configure the frontend `VITE_API_BASE_URL` to the deployed API URL ending in
`/api`.

### Push notification delivery

Push delivery is opt-in. Configure `PUSH_NOTIFICATIONS_ENABLED=True`, the
Firebase project ID, and the Firebase service-account JSON in the backend
environment. Keep the service-account JSON in the deployment secret store; do
not commit it.

The Render Blueprint schedules the combined command every five minutes in UTC:

```powershell
python manage.py dispatch_scheduled_notifications --limit 100
```

This runs both the push dispatcher and the donation-reminder dispatcher. The
cron service has its own environment variables, so copy the production
database, Razorpay, storage, and Firebase values into that service as well.
Keep `PUSH_NOTIFICATIONS_ENABLED=False` until the Firebase credentials and
Flutter platform configuration are ready on both the API and cron services.

Before enabling delivery, run the readiness check from the cron service:

```powershell
python manage.py check_push_notification_readiness --require-enabled
```

For a safe deployment smoke check while push remains disabled, omit
`--require-enabled`. The command validates the project ID, service-account
JSON, project ID inside the service account, and positive FCM request timeout.

The command retries transient provider failures with bounded backoff and
deactivates tokens that Firebase reports as invalid. Flutter Android/iOS builds
also need the Firebase native configuration files; web builds need the
`FIREBASE_*` and `FIREBASE_VAPID_KEY` `--dart-define` values documented in
`flutter_app/README.md`.

### Automated 80G/tax receipts

Successful donations to a charity marked `is_80g_eligible=True` with a
`tax_approval_number` receive a unique tax receipt number and enter the
durable delivery queue. The combined scheduler runs:

```powershell
python manage.py dispatch_tax_receipts --limit 100
```

The command emails a PDF receipt through the configured SMTP transport,
records sent/failed status and timestamps, and retries transient failures with
a bounded backoff. Keep `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`,
`EMAIL_HOST_PASSWORD`, and `EMAIL_USE_TLS` configured on the production API
and cron services. Receipt delivery is separate from the donor's protected
receipt download and never exposes the service-account or SMTP credentials.

The combined scheduler also backfills eligible successful donations that were
created before receipt automation was enabled. The backfill is idempotent and
supports a bounded dry run:

```powershell
python manage.py backfill_tax_receipts --limit 100 --dry-run
python manage.py backfill_tax_receipts --limit 100
```

Use `--financial-year 2026-27` when reconciling a single Indian financial year.
Only successful donations received by an 80G-eligible charity with a tax
approval number are selected; existing receipt numbers are never replaced.

The admin receipt-delivery endpoint exposes a failure dashboard with issued,
pending, sent, failed, missing-number, and sent-without-timestamp counts.
Operators can review the same data without the API through:

```powershell
python manage.py reconcile_tax_receipts --format json
```

Before accepting public donations, run the SMTP canary from the deployed API
shell with a controlled operator address:

```powershell
python manage.py check_email_delivery `
  --recipient <operator-email> `
  --receipt-donation-id <eligible-test-donation-id> `
  --format json
```

The command validates SMTP settings, sends one canary message, and verifies
that the selected eligible donation has a receipt number, `SENT` delivery
status, and delivery timestamp. Use `--dry-run` to validate configuration
without sending. Continue using `dispatch_tax_receipts` and
`reconcile_tax_receipts --format json` for the durable queue and discrepancy
dashboard; a configured SMTP server is not treated as proof of delivery.

Donors can request a resend at `/api/donations/my/<id>/receipt-delivery/retry/`;
SuperAdmins can queue one at `/api/donations/admin/receipt-delivery/<id>/retry/`.
These actions only reset the durable queue state. They do not send mail inline;
the scheduled SMTP dispatcher performs delivery and records each failure.

After the first deployment, run migrations from the service's deployment
command or a one-off administrative environment before creating demo data.

### Public charity impact report export

An approved, verified, unblocked charity can publish an aggregate CSV report
at `GET /api/charities/<id>/impact-report.csv`. The export includes successful
donation totals, campaign progress, published milestone updates, reported
public-update spend, and consented public-photo counts. It does not include
donor identities, private expense-proof files, or unapproved charity data.
Keep the endpoint behind the same public charity eligibility checks when adding
new clients or caching layers.

### Donor analytics segments and exports

Authenticated normal users can view their analytics at
`GET /api/donations/my/analytics/` and export a selected 30-, 90-, or 365-day
period at `GET /api/donations/my/analytics/export.csv?days=365`. The response
includes explainable segments such as new, repeat, high-value, recurring, and
recently active donor status. The export contains aggregate, monthly,
destination, and segment rows and never accepts another user's donor ID.

### Charity financial transparency statements

Charity users create and manage statements at
`/api/charities/financial-statements/` and publish one explicitly at
`/api/charities/financial-statements/<id>/publish/`. Public readers can list
published statements at `/api/charities/<id>/financial-statements/`; the API
returns aggregate received, spent, closing-balance, financial-year, and
narrative fields only after the charity passes the approved/verified/unblocked
eligibility checks. Apply the charity financial-statement migration before
using these endpoints in a deployed environment.

### Notification fallback channels and preferences

Users manage the matrix at `GET/PUT /api/notifications/preferences/`. Each
notification type can have in-app, push, email, and SMS enabled state plus a
fallback priority. In-app safety notifications cannot be disabled. Push
delivery still requires a registered device and Firebase readiness; email and
SMS preferences are configuration only until the corresponding SMTP or
provider worker is enabled. When push is disabled or unavailable, the durable
in-app notification remains available.

### Saved admin filters and operational presets

SuperAdmins can manage personal presets at
`/api/audit/saved-filters/` and filter them by `scope`. Supported scopes are
audit logs, review queue, donations, fraud alerts, receipt delivery, and
charities. The API stores only a bounded JSON filter object, isolates records
by owner, and records create/update/delete actions in the audit log. Clients
should apply the returned preset values to the corresponding server-side
search endpoint rather than implementing an unbounded client-side query.

### Campaign impact updates and proofs

Charity owners can publish milestone updates against active or completed
campaigns through `/api/charities/campaigns/<campaign_id>/impact-updates/`.
Each update may include a public photo or a private expense proof. Public
attachments are served only when the campaign and charity are still approved,
verified, public, and unblocked. Expense proofs remain available only to the
owning charity and authorized reviewers unless the charity explicitly marks
them public.

The impact-update migration must be applied before charities use the new
workspace controls. Keep uploaded photos and proofs on the configured durable
object storage backend; do not rely on a container filesystem for production
evidence.

Charity owners can view the consolidated impact dashboard at
`/api/charities/dashboard/`. The `impact_dashboard` payload is protected by
the charity role and summarizes successful donations, unique donors, received
amount, reported spend, published updates, completed milestones, consented
public photos, expense proofs, and campaign-level progress. It does not expose
donor identities or private expense files.

### Campaign update subscriptions

Authenticated normal users can follow active public campaigns through
`/api/charities/campaigns/<campaign_id>/subscription/` and manage all follows
from `/api/charities/subscriptions/`. Publishing a new impact update creates an
in-app notification for each subscriber and queues push delivery only when that
subscriber's `notify_push` preference is enabled. The existing push scheduler
and Firebase readiness requirements apply to these notifications.

### Public campaign sharing and social previews

Public campaign APIs include `share_url` and `share_image_url`. Social crawlers
can use `/api/charities/campaigns/<campaign_id>/share/`, which emits canonical,
Open Graph, and Twitter card metadata before redirecting browsers to the
frontend campaign route. Set `FRONTEND_BASE_URL` to the public HTTPS frontend
origin so canonical links and shared URLs do not point at an internal API host.

### Reviewer assignment and SLA queues

Verification staff can use `/api/audit/review-queue/` to list pending charity,
campaign, and help-request records. The queue creates a durable assignment
record with a 48-hour default due time, supports `target_type`, `status`,
`assigned_to`, and `overdue=true` filters, and exposes reviewer ownership,
priority, notes, and completion state. Use the queue detail endpoint to update
assignment state; overdue items should be included in operational review
reports and escalation alerts.

The bulk action endpoint is `/api/audit/review-queue/bulk-action/`. Send an
`APPROVE` or `REJECT` action with up to 50 `{target_type, target_id}` items.
Rejections require a reason for every item. The response reports successes and
failures separately; a failed item does not roll back other valid items, and
each successful item receives its own audit record, owner notification, and
completed review assignment.

### Fraud rules, case notes, and appeals

SuperAdmins can review and tune persisted fraud rules through
`/api/fraud/rules/` and `/api/fraud/rules/<id>/`. Rules expose enabled state,
amount/count thresholds, lookback windows, severity, and risk score. The
automatic scanner reads these values for future donation and refund scans;
rule edits are attributed to the updating reviewer and recorded in the audit
log. Apply `backend/apps/fraud/migrations/0003_fraudappeal_fraudcasenote_fraudrule.py`
before enabling this workspace in a deployed environment.

Reviewer notes are available at
`/api/fraud/alerts/<alert_id>/notes/` and are restricted to SuperAdmins. Alert
owners can submit an appeal at `/api/fraud/alerts/<alert_id>/appeals/`; only
the owner can submit or view their appeal, while SuperAdmins can review it at
`/api/fraud/appeals/<id>/` with `UNDER_REVIEW`, `UPHELD`, or `DISMISSED` status.
Appeal submissions and decisions create audit records and in-app/push
notifications. Keep notes and appeal responses free of unnecessary sensitive
personal data, and include these records in database backups and retention
reviews.

### Automated fraud-risk scoring

The scheduled dispatcher runs `scan_fraud_risk` after tax-receipt backfill. It
scans recent successful donations and completed refunds against the persisted
fraud rules, creates idempotent alerts, and records the configured risk score
and signal metadata for reviewer queues. The scanner is bounded to 500 records
per activity type and a 720-hour maximum lookback:

```powershell
python manage.py scan_fraud_risk --limit 100 --lookback-hours 24
python manage.py scan_fraud_risk --limit 100 --lookback-hours 24 --dry-run
```

Use the dry run before changing scheduler limits or replaying a time window; it
reports donation/refund candidates without creating alerts. Keep this command
in the same cron or worker schedule as `dispatch_scheduled_notifications`, and
monitor the resulting fraud alert queue for reviewer action. Manual
`POST /api/fraud/scan/` remains available for SuperAdmins and uses the same
idempotent scanner logic.

Every confirmed successful payment is also scored immediately before the
payment flow returns. Active/reviewed alert signals are combined into a durable
donor profile; scores of 80 or higher create a settlement hold for the affected
donation. The protected SuperAdmin endpoints are:

- `GET /api/fraud/risk-profiles/` for searchable/filterable composite profiles.
- `GET /api/fraud/risk-profiles/<id>/` for one donor profile.
- `POST /api/fraud/settlement-holds/<id>/review/` with `RELEASE` or `CONFIRM`
  and a reviewer note. This action requires the configured admin MFA step-up.

The charity payout ledger reports blocked rows as `FRAUD_HOLD`; a released hold
is not silently reopened by a later scheduled scan. Keep risk-profile and hold
records in backups and review them under the same retention and audit policy as
fraud alerts and settlement records.

### Combined launch gate

Run the same fail-closed gate in staging before promoting a release, then run
it again against the production environment after real secrets and external
services are provisioned:

```powershell
python manage.py check_launch_gate --profile staging --format json
python manage.py check_launch_gate --profile production --format json
```

The report combines environment-template/deployment parity with database,
migration, S3, backup-restore marker, HTTPS, SMTP, legal-contact, monitoring,
MFA, email-verification, and payment-mode checks. It never prints secret
values. A passing staging report with demo payments is not production
approval; production must pass without demo mode and with real provider,
storage, backup, email, and legal configuration.

### Guarded charity settlement execution

Preview eligible successful charity donations before running the settlement
worker:

```powershell
python manage.py settle_pending_donations --limit 50 --dry-run
python manage.py settle_pending_donations --limit 50
```

The worker is idempotent and records a `SettlementTransfer` for every attempt.
An active or confirmed fraud hold creates a durable `BLOCKED` transfer and the
Razorpay transfer API is not called. SuperAdmins can settle one eligible
donation through `POST /api/donations/admin/<id>/settle/`, subject to the same
MFA step-up, merchant onboarding, and payment-mode checks. Configure
`PAYMENT_OPERATING_MODE=CHARITY_MERCHANT`, live Razorpay credentials,
`PAYMENT_MERCHANT_SETTLEMENT_ENABLED=true`, and approved charity merchant
accounts only after the staging transfer, duplicate retry, failure, refund,
and hold-block tests have been signed off.

### Settlement-hold appeals and donor notifications

Donors can submit an appeal for their own hold at
`POST /api/fraud/settlement-holds/<id>/appeals/`. SuperAdmins review appeals at
`PATCH /api/fraud/settlement-hold-appeals/<id>/` with `UNDER_REVIEW`, `UPHELD`,
or `DISMISSED` and an optional response. Submission and review create audit
records and notify the relevant donor or reviewer queue. A submitted or upheld
appeal does not release funds by itself; a reviewer must still use the guarded
settlement-hold review action after validating evidence.

### Structured error monitoring and alert routing

Production should set `LOG_FORMAT=json` and keep `LOG_LEVEL=INFO` or a more
restrictive level. Each request receives an `X-Request-ID` response header,
and the same correlation ID is included in structured application and request
logs. Sensitive values matching passwords, secrets, tokens, authorization
headers, and API keys are redacted before logging.

Set `ERROR_ALERT_WEBHOOK_URL` to an operator-controlled incident or alerting
webhook. `ERROR_ALERT_WEBHOOK_AUTH_TOKEN` is optional and is sent as a Bearer
token when provided. Only `ERROR` and higher events are routed, with a local
fingerprint cooldown controlled by `ERROR_ALERT_COOLDOWN_SECONDS`; failed alert
delivery never breaks the user request. Configure timeout and traceback policy
with `ERROR_ALERT_TIMEOUT_SECONDS` and
`ERROR_MONITORING_INCLUDE_TRACEBACK`.

The production readiness gate requires JSON logs, a webhook URL, and valid
timeout/cooldown values. It does not send a live test alert or claim that the
third-party endpoint is reachable, so staging must include a controlled error
test and evidence that the alert was received before launch.

Run the controlled routing probe from the deployed API shell:

```powershell
python manage.py check_alert_webhook --format json
```

Use `--dry-run` for configuration-only validation. The scheduled
`.github/workflows/production-health-monitor.yml` workflow probes the public
production web URL and `/api/health/` every ten minutes and posts a redacted
critical alert when either probe fails. Configure the protected production
variables `PRODUCTION_API_BASE_URL` and `PRODUCTION_WEB_URL`, plus the
`ERROR_ALERT_WEBHOOK_URL` and optional auth-token secrets for the workflow.

### API rate limits and abuse protection

The API keeps the global anonymous and authenticated limits and adds scoped
DRF throttles for high-risk workflows. Authentication is limited to 10
requests per minute, password reset and OTP workflows to 5 per hour, payment
operations to 30 per minute, webhooks to 240 per minute, help-request
submissions to 10 per hour, document uploads to 20 per hour, and support
ticket creation to 10 per hour. Throttled responses return HTTP 429 with a
`Retry-After` header. Keep these limits under review using provider traffic
metrics and adjust the deployment settings only after testing legitimate
payment/webhook bursts.

The CI security job also runs `python ops/security_release_audit.py`. It scans
tracked files for high-confidence private keys, live Razorpay keys, AWS/SMTP
secret assignments, and tracked environment files, then verifies the ignore
rules and release security markers in both Render blueprints. Keep dependency
audits, MFA tests, email-verification tests, and throttling tests green before
promoting a release.

### Admin MFA and step-up authentication

Set `ADMIN_STEP_UP_REQUIRED=True` in staging and production. Internal admins
request a short-lived email code at `/api/accounts/admin/mfa/request/`, verify
it at `/api/accounts/admin/mfa/verify/`, and send the returned token in the
`X-Admin-Step-Up-Token` header for high-risk actions. The code expires after
10 minutes, allows five attempts, and is stored only as a password hash. The
step-up token expires after 15 minutes and is consumed on its first protected
mutation, preventing replay.

The protected workflow includes charity and campaign approvals/rejections,
admin account blocking/unblocking, refund decisions, and fraud-rule updates.
Email delivery must be tested in staging; local development may leave the
setting disabled, but the production readiness gate fails closed when it is
off.

### Email verification and recovery hardening

Set `EMAIL_VERIFICATION_REQUIRED=True` in staging and production. Normal-user
registration creates an active but unverified account and sends a signed
verification link through `/api/accounts/email-verification/request/`; the
client confirms it through `/api/accounts/email-verification/confirm/` before
the user can log in. Responses remain generic for resend requests so account
existence is not disclosed.

Password-reset links remain single-use through Django's password token
invalidating behavior, and password changes or resets blacklist all existing
refresh tokens. Keep SMTP delivery configured and test both verification and
recovery flows in staging before launch.

Uploaded media must use durable object storage before handling real documents.
The container filesystem is not a permanent file store.

Set `USE_S3=True` and provide `AWS_STORAGE_BUCKET_NAME` and
`AWS_S3_REGION_NAME` for S3-compatible durable media storage. The application
uses private, signed media URLs and never falls back to the container
filesystem when production mode is enabled. An IAM role can provide credentials;
`AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` are optional.
Keep `AWS_S3_QUERYSTRING_AUTH=True`. Run the private-storage check after
deployment:

```powershell
python manage.py check_private_storage --format json
```

It verifies the S3 backend, HTTPS signed URL shape, and storage health object
without printing the generated URL or credentials. Upload serializers also
inspect file signatures rather than trusting extensions, and keep the existing
PDF/image size limits.

The public health endpoint checks both PostgreSQL and the configured media
storage backend. Use the operational readiness command after deployment:

```powershell
python manage.py check_operational_readiness --require-backup-marker
```

Run that command from a scheduled job after a real PostgreSQL backup has been
restored and a small JSON verification marker has been uploaded to the object
named by `BACKUP_VERIFICATION_OBJECT`. The command fails if the database,
storage backend, or backup marker is unavailable, making it suitable for an
alerting check without exposing secrets.

The marker is evidence of a completed restore drill, not a backup trigger. It
must be a JSON object with these fields:

```json
{
  "backup_id": "provider-backup-id",
  "source_database": "hopeledger-production",
  "restored_at": "2026-12-14T08:00:00+00:00",
  "verified_at": "2026-12-14T08:30:00+00:00",
  "verified_by": "ops@example.com"
}
```

Both timestamps must include a timezone, `restored_at` cannot be later than
`verified_at`, and the default freshness window is seven days. Validate the
marker directly with:

```powershell
python manage.py check_backup_restore --max-age-days 7
```

Upload or replace the marker only after restoring a recent backup into an
isolated database, checking migrations and representative reads, and recording
the outcome in the operations log. The production launch gate and the
operational readiness command use the same validation rules, so an old or
malformed marker cannot satisfy either check.

The repository also includes `ops/verify_postgres_restore.py` and the scheduled
`.github/workflows/backup-restore-drill.yml` workflow. Configure the protected
production secret `BACKUP_RESTORE_DRILL_HOOK_URL` so it triggers the provider's
latest-backup restore into an isolated PostgreSQL target and returns JSON with
`backup_id`, `source_database`, and timezone-aware `restored_at`. Configure
`BACKUP_RESTORE_DATABASE_URL` for that target, plus the production comparison
DSN, private storage credentials, marker key, and operator identity. The
verifier performs read-only checks for PostgreSQL connectivity, applied
migrations, and representative user/donation tables; it refuses to validate a
target that matches production and publishes the marker only after success.
Use `--dry-run` to verify the database and marker metadata without updating
object storage.

### Production launch gate and live payment proof

For a local or internal demo environment, validate only the demo prerequisites
with:

```powershell
python manage.py check_demo_readiness
```

This checks database connectivity, applied migrations, and explicit
`PAYMENT_OPERATING_MODE=DEMO_ONLY`. It never checks or claims S3, backups,
SMTP, HTTPS, legal contacts, Firebase, or live payment settlement readiness.
Use `check_production_readiness` for any public launch decision.

Run the stricter launch gate from the production API environment:

```powershell
python manage.py check_production_readiness
```

For CI or deployment dashboards, request a machine-readable report:

```powershell
python manage.py check_production_readiness --format json
```

The JSON output contains `ready`, per-check `checks`, and a `failures` array.
The command still exits non-zero when any production requirement fails, so it
can be used as a release gate without parsing human-readable log lines.

Validate runtime profile expectations and template parity before deployment:

```powershell
python manage.py check_environment_profile --profile production
```

Use `--profile local` for the checked-in demo configuration or `--profile
staging` for a non-live payment environment. The command verifies that
`.env.example` and both Render API/scheduler services declare the supported
deployment controls, but it never validates or prints secret values.

For internal/staging demo mode only, use the explicit acknowledgement flag:

```powershell
python manage.py check_production_readiness --allow-demo
```

The Render blueprint intentionally leaves `PAYMENT_OPERATING_MODE`,
`PAYMENT_MERCHANT_SETTLEMENT_ENABLED`, and `PUSH_NOTIFICATIONS_ENABLED` as
operator-supplied values. Set `DEMO_ONLY` only on a staging service. A live
service must explicitly select the approved settlement model, enable its
settlement controls, and provide the corresponding Razorpay, Firebase, S3,
SMTP, and contact values through platform secrets.

The gate fails unless migrations are applied, private S3-compatible storage and
its health object are reachable, a restore-verification marker exists, HTTPS
origins and SMTP are configured, privacy/grievance/incident contacts are real,
and the selected payment mode has its required settlement controls. It does
not pretend that configuration is evidence of a successful provider or backup
operation.

Before India live launch, record evidence for each of these staging/live tests:

- one small one-time Razorpay payment reaches an approved, onboarded charity
  merchant and the webhook is reconciled exactly once;
- a duplicate webhook, a failed payment, and a refund are handled correctly;
- the SMTP receipt is delivered and the eligible-donee Form 10BD/10BE process
  is completed by the charity;
- a scheduled PostgreSQL backup is restored into an isolated database and the
  `BACKUP_VERIFICATION_OBJECT` marker is uploaded only after the restore check;
- recurring and help-request payment paths remain unavailable in the selected
  technology-platform model.

Keep the transaction IDs, webhook event IDs, refund IDs, receipt delivery
status, restore timestamp, and operator sign-off with the launch record.

After those controlled tests, run the read-only certification command from the
deployed API shell. It checks the stored Razorpay order/payment, processed
webhook, completed refund, settled transfer, fraud-hold block, and absence of an
open reconciliation alert. It never calls Razorpay and never creates a payment
or transfer:

```powershell
python manage.py check_payment_certification `
  --donation-id <certified-donation-id> `
  --order-id <razorpay-order-id> `
  --payment-id <razorpay-payment-id> `
  --webhook-event-id <webhook-event-id> `
  --operator <operator-email> `
  --require-refund --refund-id <refund-id> `
  --require-settlement --transfer-id <transfer-id> `
  --hold-donation-id <held-donation-id> `
  --format json
```

Store the resulting JSON report with the release record, alongside the
provider's payment, webhook, refund, and transfer evidence. Do not put gateway
secrets, card data, or webhook signatures in the report.

### Payment reconciliation dashboard and anomaly alerts

Run the scheduled reconciliation scan after webhook and settlement activity:

```powershell
python manage.py scan_payment_reconciliation --format json --limit 200
```

The scan persists deduplicated alerts for missing transactions, payment/order
or amount mismatches, missing or incorrect transfers, unprocessed webhooks,
and refund evidence gaps. Alerts retain severity, first/last seen timestamps,
sanitized gateway evidence, and an open/acknowledged/resolved lifecycle. A
transaction-missing anomaly is still recorded even when no transaction row is
available.

SuperAdmins can view the dashboard at
`/api/donations/admin/reconciliation-alerts/`. Acknowledging or resolving an
alert requires the admin MFA step-up token in
`X-Admin-Step-Up-Token` when production security is enabled. Alert counts and
the existing settlement report should be reviewed together; a clean scan is
not proof that provider settlement occurred beyond the evidence stored by the
application.

### Donation checkout idempotency

Clients should send a stable `Idempotency-Key` header (8–128 safe characters)
on every Razorpay order-creation request. HopeLedger stores only a hash of the
key and a fingerprint of the validated checkout payload. Retrying the same key
and payload returns the existing donation and Razorpay order without creating a
second donation. Reusing a key with changed amount or recipient data returns
HTTP 409 and requires a new key.

If a gateway order was not created, the original key is not silently reused for
a new attempt; the client must request a fresh key. Keep the returned donation
ID and order ID together in the client checkout state, and continue using the
existing order/payment matching and webhook idempotency checks during payment
verification.

### Flutter charity and help-request donation parity

The Flutter client now covers the public and protected direct-donation paths:

- `/charities/` and `/charities/<id>/` expose approved charity discovery and a
  protected charity checkout at `/charities/<id>/donate`.
- `/help-requests` and `/help-requests/<id>` expose verified public requests,
  funding progress, and a protected checkout at `/help-requests/<id>/donate`.
- The client reads `/api/donations/payment-capabilities/` before showing a
  payment action. Development mock recording uses `/api/donations/create/` and
  is available only when the backend reports `mock_enabled=true`.
- Native Android/iOS live checkout uses the existing Razorpay order and verify
  endpoints. Flutter web does not open native Razorpay checkout; use the web
  client for browser live payments.

The backend remains the settlement policy boundary. In the current production
payment modes, live charity and campaign donations are supported, while
help-request donations remain disabled because HopeLedger does not receive
funds for individuals. Do not treat a development mock donation as launch
evidence. Test a live charity payment, signature verification, webhook
reconciliation, and receipt delivery in staging before enabling production
traffic.

### Flutter payment recovery, refunds, and disputes

Flutter donation history exposes the existing payment recovery controls for
pending, failed, and cancelled donations: `Check payment status` calls the
reconciliation endpoint, and `Retry payment` creates a fresh Razorpay recovery
order on native Android/iOS. Browser users should use the web client for live
Razorpay checkout.

Successful donations can submit a refund request from the Flutter history page.
The client validates the same minimum ten-character reason enforced by the API,
then calls `/api/donations/my/<donation_id>/refund-request/`. Users can review
all request states and charity/administrator notes at the protected
`/user/refund-requests` route, backed by
`/api/donations/my/refund-requests/`. A rejected request can be submitted again;
an in-progress or completed request cannot be duplicated by the client.

Direct gateway refunds remain intentionally disabled. The backend workflow
requires charity and administrator approval before processing a gateway refund,
so a successful client submission is a review request, not proof that money has
already been returned. Staging must exercise rejection, approval, processing,
completed, and failed outcomes before launch.

### Flutter charity payout and settlement dashboard

Authenticated charity users can open `/charity/payouts` to view the settlement
report from `/api/donations/charity/payout-ledger/`. The dashboard shows the
charity merchant account and onboarding status, plus gross received amount,
fees, refunds, settled amount, pending amount, and per-donation transfer
evidence.

The payout report is read-only. A row marked `SETTLED` requires the backend's
merchant transfer evidence; `PENDING_SETTLEMENT`, `PAYMENT_PENDING`, and
`BLOCKED_MERCHANT` are operational follow-up states, not successful payout
claims. Keep Razorpay transfer evidence, merchant onboarding records, and the
database backup within the same launch audit trail. The Flutter dashboard does
not create transfers or bypass charity settlement controls.

### Campaign moderation and public content reporting

Public campaign pages expose a report action backed by
`POST /api/charities/campaigns/<campaign_id>/report/`. Reports accept a
controlled reason and a short explanation, are limited by the submission
throttle, and do not expose reporter identity to the public. Authenticated
users cannot create a second open or in-review report for the same campaign and
reason; anonymous reports remain available for accessibility and are still
throttled.

Verification officers and SuperAdmins review reports through
`GET /api/charities/admin/campaign-reports/`, filtered by `OPEN`,
`UNDER_REVIEW`, `ACTIONED`, or `DISMISSED`. Final decisions require a reviewer
note. The protected review endpoint is
`PATCH /api/charities/admin/campaign-reports/<report_id>/` and uses the existing
admin step-up MFA policy when enabled. An `ACTIONED` decision removes the
campaign from public results, rejects active or pending campaign records, logs
the decision, and notifies the owning charity. A report decision is moderation
evidence; it is not a substitute for the charity KYC, payment, or legal review
controls.

### Flutter privacy export and account-deletion self-service

The Flutter Privacy & Data Rights screen uses the authenticated
`GET /api/accounts/data-export/` contract to save a local
`hopeledger-personal-data.json` export. The export contains the user profile,
privacy preferences, donation records, and the user’s data-rights request
history; it is available only after the API authenticates the current account.

Account deletion remains a reviewed request, submitted through
`POST /api/accounts/data-rights/` with `request_type=DELETE_ACCOUNT`. The client
requires an explanation and confirms that deletion is not immediate. Operators
must preserve transaction, fraud, audit, tax, and other legally required records
according to the retention policy while resolving the request. A successful
client submission means that the request entered the review workflow, not that
the account or its legal records have already been removed.

### Beneficiary media consent and takedown workflow

Impact-update photos now carry a consent state. New photos default to
`PENDING` and remain private; the charity must select `CONFIRMED` and provide a
consent reference before the client can publish them. Expense proofs remain
private and use `NOT_REQUIRED` because they are not beneficiary-facing media.
The API also exposes the consent state without exposing the internal consent
reference.

Anyone can submit a privacy or consent concern for a public impact attachment
through `POST /api/charities/impact-attachments/<attachment_id>/takedown/`.
The endpoint is throttled and accepts only a bounded reason plus optional
contact email. Verification officers and SuperAdmins review the queue at
`GET /api/charities/admin/media-takedowns/` and use the step-up-protected
`PATCH /api/charities/admin/media-takedowns/<request_id>/` action. Final removal
requires a reviewer note, makes the attachment private, marks photo consent as
`WITHDRAWN`, records audit evidence, and notifies the owning charity. A
dismissal preserves the media and records the reason for that decision.

### Notification templates and delivery analytics

SuperAdmins can manage future notification copy from the Flutter
`/superadmin/notifications` operations page. The page uses
`GET /api/notifications/admin/templates/`, while create and update operations
are protected by the existing admin step-up policy. Supported placeholders are
`{recipient_email}`, `{target_url}`, and keys supplied in the notification
metadata. A malformed template falls back to the notification's dynamic copy,
so template editing cannot block payment or safety notifications.

The same page exposes the read-only
`GET /api/notifications/admin/delivery-analytics/?days=30` report for
verification officers and SuperAdmins. It summarizes queued, sent, failed,
deactivated, and skipped deliveries, including per-notification-type sent
counts and rates. Configure Firebase credentials and the delivery scheduler
before treating the sent rate as evidence of device delivery; it measures the
backend delivery pipeline only.

### Unified discovery search and pagination

Public discovery endpoints now apply filtering in the backend and return the
standard bounded page response (`count`, `next`, `previous`, and `results`).
This prevents Flutter and other clients from downloading a fixed first batch
and filtering it locally.

- `GET /api/charities/campaigns/public/` accepts `search` or `q`, `state`,
  `charity_id`, and `ordering` (`newest`, `oldest`, `progress`, or `goal`).
- `GET /api/charities/` accepts `search` or `q`, `state`, and `ordering`
  (`newest`, `oldest`, `name`, or `received`).
- `GET /api/help-requests/public/` accepts `search` or `q`, `category`,
  `state`, `urgent`, and `ordering` (`newest`, `oldest`, `urgent`, or
  `amount`).
- `GET /api/charities/campaigns/public/<id>/` retrieves a public campaign
  directly, so detail pages do not depend on the current list page.

Clients should keep `page_size` at or below the platform maximum of 50 and
follow `next`/`previous` rather than constructing page URLs themselves. The
Flutter campaigns, charities, and verified help-request pages use these
contracts with server-side search, filters, sorting, and previous/next page
controls.

### Operational health dashboard and escalation alerts

Verification Officers and SuperAdmins can read the protected
`GET /api/dashboard/operational-health/` endpoint. It performs safe live probes
for the database, object storage healthcheck object, recent backup restore
marker, SMTP configuration, Firebase push configuration, and payment
capability. It also reports non-sensitive queue metrics for pending approvals,
failed donations in the last 24 hours, and queued/failed push deliveries.

The Flutter `/superadmin/health` page is read-only and displays the service
status, metrics, thresholds, and derived escalation alerts. It does not expose
secrets, payment credentials, donor payloads, or automatically mutate queues.
Thresholds are configured through deployment environment variables:
`OPERATIONS_ALERT_PENDING_APPROVALS` (default 25),
`OPERATIONS_ALERT_FAILED_DONATIONS` (default 10), and
`OPERATIONS_ALERT_QUEUED_PUSH_DELIVERIES` (default 50). These dashboard alerts
complement the existing error webhook and scheduler monitoring; they are not a
replacement for external uptime checks or on-call escalation.

### Incident console, runbooks, and escalation tracking

Internal operators can manage incidents at `GET/POST
/api/dashboard/incidents/` and update lifecycle state at
`PATCH /api/dashboard/incidents/<id>/`. Each incident has a unique key,
severity, runbook URL/steps, owner, acknowledgement/resolution timestamps,
and resolution note. Escalations are recorded at
`/api/dashboard/incidents/<id>/escalations/` with level, channel, target, note,
and operator identity. These records are durable and audit logged; external
webhooks, email, or phone escalation still require the corresponding provider
configuration and operator runbook.

### Accessibility and language-coverage audit

The Flutter client now checks that every English catalog key has a non-empty
Hindi translation through `AppLocalizations.missingEnglishKeysFor`. This check
is covered by the localization tests and should remain part of CI when new
copy is added. The landing page and public campaign, charity, and verified
help-request discovery flows use the shared English/Hindi catalog for their
high-traffic controls, filters, page navigation, and public-support links.

Discovery cards expose concise semantic summaries for screen readers, including
the campaign or organization name, location, urgency, and funding progress.
Icon actions retain tooltips, and the existing responsive accessibility tests
continue to cover compact landing and login layouts. Keep semantic labels
short and do not include private donor or beneficiary details in them.

### Authenticated staging E2E and release smoke gates

The normal CI workflow keeps the authenticated Flutter Chrome smoke job
credential-aware for pull requests and pushes. A manually dispatched CI run
can set `run_authenticated_e2e=true`; in that mode missing E2E credentials fail
the job instead of silently skipping it, and the
`authenticated_release_smoke_gate` requires backend, frontend, Flutter,
security, and authenticated E2E jobs to pass. The smoke account role can be
selected with the workflow's `expected_role` input.

For a deployment-specific check, run `.github/workflows/staging-smoke.yml` in
the `staging` environment. Configure these environment secrets before running
it: `HOPELEDGER_STAGING_API_BASE_URL` (including `/api` and using HTTPS),
`HOPELEDGER_STAGING_E2E_LOGIN`, and
`HOPELEDGER_STAGING_E2E_PASSWORD`. Optionally set the staging environment
variable `HOPELEDGER_STAGING_E2E_ROLE` to `NORMAL_USER`, `CHARITY`,
`VERIFICATION_OFFICER`, or `SUPERADMIN`. The workflow first probes
`/api/health/`, then runs the authenticated Flutter Chrome test and verifies
the expected protected workspace. Credentials are passed only as masked CI
secrets and are not committed to the repository.

## Production checklist

- `DEBUG=False`
- `SECURE_SSL_REDIRECT=True`
- `RUN_MIGRATIONS_ON_START=True`
- a generated random `SECRET_KEY` with at least 50 characters
- exact API/frontend origins in `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS`
- real privacy, grievance, and incident contacts in backend settings plus the
  `VITE_PRIVACY_CONTACT_EMAIL`, `VITE_GRIEVANCE_CONTACT_EMAIL`, and
  `VITE_LEGAL_LAST_UPDATED` frontend build variables
- `python manage.py check_legal_readiness --format json` passes with the four
  required legal documents published at the current privacy-policy version
- Razorpay live credentials only in platform secrets
- Razorpay webhook URL configured as `/api/donations/razorpay/webhook/`
- database migrations applied
- object storage configured for uploads
- `python manage.py check_private_storage --format json` passes and the bucket
  blocks public access
- a managed PostgreSQL backup policy with a tested restore and a current
  `BACKUP_VERIFICATION_OBJECT` marker
- the scheduled backup restore drill is configured and has a recent successful
  workflow run
- `python manage.py check_operational_readiness --require-backup-marker` passes
- `python manage.py check_push_notification_readiness --require-enabled` passes
  before enabling the push dispatcher
- the SMTP transport is configured and a successful 80G-eligible donation
  reaches `tax_receipt_delivery_status=SENT`
- `python manage.py check_production_readiness` passes without `--allow-demo`
- request and application logs are collected from stdout by the hosting platform
- `python manage.py check_alert_webhook --format json` passes and the external
  production health monitor has a successful run
- `python ops/security_release_audit.py` passes in CI
- the release workflow's CI dependency, post-deploy health probes, public
  production smoke suite, and rollback workflow are tested before launch
- the current `PRIVACY_POLICY_VERSION` is accepted by users before production
  donation traffic
