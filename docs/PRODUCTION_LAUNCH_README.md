# HopeLedger production launch configuration

This document is the go-live checklist for HopeLedger. It records the
configuration, provider setup, operational evidence, and release checks that
must be completed before accepting real public donations.

## Current status

- Demo and portfolio environment: ready.
- Production environment: pending configuration and evidence.
- Core code checks: backend 262/262 tests pass, frontend lint/build pass, and
  Dart analysis pass.
- API enum schema collisions: fixed with explicit enum names.
- API operation-ID collisions: still reported for backward-compatible `/api`
  and `/api/v1` aliases and duplicate list/detail paths; they are documentation
  naming warnings, not runtime failures. Keep the aliases stable unless the API
  contract is versioned deliberately.
- Live Razorpay payment/refund/webhook evidence: pending. Automated payment
  certification tests pass, but a real provider transaction still requires
  protected live credentials, an approved merchant, and an operator sign-off.
- Go-live rule: do not accept real donor traffic until
  `check_production_readiness --format json` returns `ready: true` without
  `--allow-demo`.

Keep all secrets in Render, GitHub Environments, or the relevant provider
secret manager. Do not commit credentials, Firebase private service-account
JSON, keystores, `key.properties`, or provider backup data.

## 1. Flutter mobile release configuration

### Android

- Confirm the production package ID before the first store release:
  `com.hopeledger.hopeledger_app`.
- Create a private production Android upload/release keystore.
- Copy `flutter_app/android/key.properties.example` to
  `flutter_app/android/key.properties` locally or provide the equivalent
  protected build variables.
- Set the real `storeFile`, `storePassword`, `keyAlias`, and `keyPassword`.
- Verify a signed release build:

```powershell
cd flutter_app
flutter pub get
flutter build appbundle --release --no-pub
```

The release Gradle configuration intentionally fails if `key.properties` is
missing; it must never fall back to the Android debug key.

### iOS

- Confirm the production iOS bundle identifier in Xcode/App Store Connect.
- Create the Apple distribution certificate and App Store provisioning profile.
- Configure signing in the `Runner` target and test on a physical iPhone.
- Verify the archive/export process:

```powershell
cd flutter_app
flutter build ipa --release --no-pub
```

### Firebase and push notifications

- Add the correct, private `google-services.json` for Android.
- Add the correct, private `GoogleService-Info.plist` for iOS.
- Configure the backend FCM project ID and service-account JSON on both the
  API and scheduler services.
- Keep `PUSH_NOTIFICATIONS_ENABLED=False` until native Firebase configuration
  and a real device delivery test are complete.
- For Flutter web, provide the `FIREBASE_*` and `FIREBASE_VAPID_KEY` defines
  documented in [`flutter_app/README.md`](../flutter_app/README.md).
- Run:

```powershell
cd backend
python manage.py check_push_notification_readiness --require-enabled
```

## 2. Production backend environment

Configure these values on both the Render API service and the scheduled cron
service. The API and cron services must use the same database, secret, payment,
storage, email, and Firebase settings.

Required baseline settings:

```text
DEBUG=False
SECURE_SSL_REDIRECT=True
RUN_MIGRATIONS_ON_START=True
SECRET_KEY=<random secret of at least 50 characters>
ALLOWED_HOSTS=<api hostname>
CORS_ALLOWED_ORIGINS=https://<web hostname>
CSRF_TRUSTED_ORIGINS=https://<web hostname>
FRONTEND_BASE_URL=https://<web hostname>
```

Use a managed PostgreSQL database and provide `DB_NAME`, `DB_USER`,
`DB_PASSWORD`, `DB_HOST`, and `DB_PORT`. Never use the local development
database credentials in production.

Validate the deployment profile from the deployed API shell:

```powershell
python manage.py check_environment_profile --profile production --format json
python manage.py migrate --check
```

## 3. Private storage and backup evidence

Uploaded identity documents, receipts, and beneficiary materials must not live
on the container filesystem.

Configure:

```text
USE_S3=True
AWS_STORAGE_BUCKET_NAME=<private bucket>
AWS_S3_REGION_NAME=<bucket region>
AWS_S3_QUERYSTRING_AUTH=True
STORAGE_HEALTHCHECK_KEY=.healthcheck/hopeledger.txt
BACKUP_VERIFICATION_OBJECT=.ops/backup-verification.json
```

Use an IAM role where the hosting provider supports it. Otherwise store
`AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` only in the provider secret
manager. The bucket must block public access.

Run after deployment:

```powershell
python manage.py check_private_storage --format json
python manage.py check_backup_restore --max-age-days 7
python manage.py check_operational_readiness --require-backup-marker
```

Before uploading the backup marker, restore a recent PostgreSQL backup into an
isolated database and verify migrations plus representative user, donation,
and ledger reads. The marker is evidence of that restore drill; it is not a
replacement for a backup policy.

## 4. SMTP, verification, receipts, and legal contacts

Configure on both API and cron services:

```text
DEFAULT_FROM_EMAIL=<verified sender>
EMAIL_HOST=<SMTP host>
EMAIL_PORT=<SMTP port>
EMAIL_HOST_USER=<SMTP username>
EMAIL_HOST_PASSWORD=<SMTP password>
EMAIL_USE_TLS=True
EMAIL_VERIFICATION_REQUIRED=True
PRIVACY_CONTACT_EMAIL=<real privacy contact>
GRIEVANCE_OFFICER_EMAIL=<real grievance contact>
INCIDENT_CONTACT_EMAIL=<real incident contact>
```

Also configure the matching frontend build values:

```text
VITE_PRIVACY_CONTACT_EMAIL=<real privacy contact>
VITE_GRIEVANCE_CONTACT_EMAIL=<real grievance contact>
VITE_LEGAL_LAST_UPDATED=<date>
```

Publish the required legal documents for the current `PRIVACY_POLICY_VERSION`
and verify that users accept the current policy before donation traffic.

Run the checks with controlled operator/test addresses:

```powershell
python manage.py check_email_delivery --recipient <operator-email> --format json
python manage.py check_legal_readiness --format json
python manage.py reconcile_tax_receipts --format json
```

The staging test must prove email verification, password recovery, receipt
delivery, and the eligible 80G receipt workflow.

## 5. Razorpay and charity settlement

For live settlement, configure only in protected production secrets:

```text
PAYMENT_OPERATING_MODE=CHARITY_MERCHANT
PAYMENT_MERCHANT_SETTLEMENT_ENABLED=True
PAYMENT_MERCHANT_ONBOARDING_REQUIRED=True
RAZORPAY_KEY_ID=<live key id>
RAZORPAY_KEY_SECRET=<live key secret>
RAZORPAY_WEBHOOK_SECRET=<webhook secret>
```

Configure the Razorpay webhook URL as:

```text
https://<api hostname>/api/donations/razorpay/webhook/
```

Before launch, complete and record evidence for:

- one small one-time payment to an approved, onboarded charity merchant;
- exactly-once webhook reconciliation;
- duplicate webhook handling;
- failed payment recovery;
- refund processing;
- recurring payment authorization/cancellation, if the feature is enabled;
- fraud-hold blocking before settlement;
- settlement retry and failure handling.

Never use live keys or real donor money in the normal `DEMO_ONLY` staging
environment. Use an approved, isolated payment-certification process for live
provider verification.

## 6. MFA, structured logs, monitoring, and alerts

Configure:

```text
ADMIN_STEP_UP_REQUIRED=True
LOG_LEVEL=INFO
LOG_FORMAT=json
ERROR_ALERT_WEBHOOK_URL=<incident webhook>
ERROR_ALERT_WEBHOOK_AUTH_TOKEN=<optional bearer token>
ERROR_ALERT_TIMEOUT_SECONDS=5
ERROR_ALERT_COOLDOWN_SECONDS=300
ERROR_MONITORING_INCLUDE_TRACEBACK=False
```

Verify:

```powershell
python manage.py check_alert_webhook --format json
python ops/security_release_audit.py
```

The controlled alert test must be received by the incident system. The
production health monitor must probe the web URL and `/api/health/` and have a
successful workflow run. Confirm that logs contain request correlation IDs and
do not expose passwords, tokens, API keys, or private documents.

## 7. Staging deployment and release testing

Create staging as a separate Render environment with:

- a separate PostgreSQL database;
- a separate private S3 bucket;
- separate HTTPS API and web domains;
- separate Firebase and monitoring configuration;
- `PAYMENT_OPERATING_MODE=DEMO_ONLY`;
- no production donor data or production credentials.

Run from the staging API shell:

```powershell
python manage.py check_environment_profile --profile staging --format json
python manage.py check_launch_gate --profile staging --format json
python manage.py check_demo_readiness
```

Then run the deployment smoke workflow from
`.github/workflows/staging-smoke.yml` with the staging API URL, web URL, and a
dedicated E2E account. Cover registration, email verification, login, protected
role dashboards, help-request submission, charity review, campaign approval,
demo donation, ledger visibility, refund flow, notifications, and logout.

The required CI workflow must be green for backend tests, frontend lint/build
and browser smoke tests, Flutter analysis/tests/web build, and security audit.

## 8. Final production gate

Run these checks from the actual production API environment, not from the local
developer database:

```powershell
python manage.py check_private_storage --format json
python manage.py check_backup_restore --max-age-days 7
python manage.py check_operational_readiness --require-backup-marker
python manage.py check_email_delivery --recipient <operator-email> --format json
python manage.py check_alert_webhook --format json
python manage.py check_legal_readiness --format json
python manage.py check_production_readiness --format json
```

The final command must report:

```json
{"ready": true}
```

Do not approve the production release if any check is false, if the restore
marker is stale, if a provider test lacks evidence, or if the selected payment
mode is still `DEMO_ONLY`.

## Release evidence record

Complete this record in the operations ticket or release record before the
protected production workflow is approved:

| Evidence | Owner | Date | Link or reference | Status |
| --- | --- | --- | --- | --- |
| Android signed release build |  |  |  | Pending |
| iOS signed archive/TestFlight build |  |  |  | Pending |
| Firebase device notification test |  |  |  | Pending |
| Staging launch gate and smoke test |  |  |  | Pending |
| Razorpay payment/webhook/refund test |  |  |  | Pending |
| SMTP verification and receipt test |  |  |  | Pending |
| Backup restore drill and marker |  |  |  | Pending |
| S3 private-storage check |  |  |  | Pending |
| Alert webhook and health monitor test |  |  |  | Pending |
| Final production readiness JSON |  |  |  | Pending |

Related references:

- [`DEPLOYMENT.md`](../DEPLOYMENT.md) — full deployment and operational runbook
- [`render.yaml`](../render.yaml) — production service contract
- [`render.staging.yaml`](../render.staging.yaml) — staging service contract
- [`ci.yml`](../.github/workflows/ci.yml) — required validation pipeline
- [`release.yml`](../.github/workflows/release.yml) — protected production release
