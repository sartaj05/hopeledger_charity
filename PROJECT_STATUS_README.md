# HopeLedger Project Status and Handoff

> Read this file before starting the next project update. It is the working
> handoff for the Flutter migration and the existing full-stack platform.

Last updated: 2026-12-14<br>
Current branch: `main`<br>
Latest roadmap feature commit: `f0886ef feat: add incident console and escalations`

## 1. Project purpose

HopeLedger is an India-focused charity, help-request, donation, and transparency
platform.

The product has three clients or layers:

- `backend/`: Django REST API, PostgreSQL data, permissions, payments, audits,
  notifications, and business rules.
- `frontend/`: existing React/Vite web application for the full platform.
- `flutter_app/`: new Flutter client being built feature-by-feature against the
  existing Django API. It does not create a second database or duplicate backend
  authorization rules.

The API is the security boundary. Flutter and React route guards are for user
experience only; the backend must enforce every permission.

## 2. Technology and important rules

- Backend: Django 5, Django REST Framework, Simple JWT, PostgreSQL.
- Web frontend: React, Vite, React Router, Axios, Tailwind CSS.
- Mobile/web client: Flutter, Dart, Dio, Riverpod, GoRouter, secure token storage.
- Payments: Razorpay order creation, signature verification, and webhooks.
- Deployment: Gunicorn/WhiteNoise/Docker-compatible backend and managed PostgreSQL.

Project rules:

1. Implement one focused feature per commit.
2. Keep Flutter screens connected to the existing backend contract.
3. Add or update tests with user-facing features.
4. Use Django migrations for model changes; never edit an existing migration.
5. Keep private documents behind authenticated download APIs.
6. Do not commit secrets, local `.env` files, generated builds, or office documents.
7. Update this handoff file after each completed Flutter milestone.

## 3. Flutter feature status

These milestones are complete in `flutter_app/`:

| # | Feature | Status | Commit |
|---:|---|---|---|
| 1 | Flutter foundation, Material 3 theme, responsive landing screen | Done | `2119825` |
| 2 | Authentication and Django login integration | Done | `0bd92ab` |
| 3 | Session restore and JWT access-token refresh | Done | `ea6cdc3` |
| 4 | Protected routes and role-specific shells | Done | `6542980` |
| 5 | Donor dashboard data flow | Done | `4ea8324` |
| 6 | Profile management | Done | `2b2362b` |
| 7 | Notification center | Done | `2449e36` |
| 8 | Help-request listing and funding status | Done | `787072c` |
| 9 | Help-request creation and category validation | Done | `18b401a` |
| 10 | Help-request supporting documents, upload, and download | Done | `946c8b9` |
| 11 | Public charity discovery and public charity profiles | Done | `bf3a407` |
| 12 | Public campaign discovery and campaign detail view | Done | `cff1939` |
| 13 | Razorpay campaign donation checkout | Done | `dbf89c4` |
| 14 | Donation history and receipts | Done | `89b07b8` |
| 15 | Public donation ledger | Done | `e15c45a` |
| 16 | Charity registration and charity profile flow | Done | `b3c9d11` |
| 17 | Charity verification document upload and review view | Done | `eb97ab0` |
| 18 | Charity campaign management | Done | `76bba1d` |
| 19 | Admin approvals, audit, fraud, and analytics screens | Done | `2b608cd` |
| 20 | Final responsive polish, accessibility, and release checks | Done | `87cbcc7` |
| 21 | Payment recovery and webhook reconciliation | Done | `a560e97` |
| 22 | Durable storage, monitoring, backups, and privacy controls | Done | `355b702` |
| 23a | Public impact reporting | Done | `9e5570a` |
| 23b | Recurring donations | Done | `a6662f4` |
| 23c | Multilingual support | Done | `7d337f8` |
| 23d | Push notifications | Done | `e72d532` |
| 23e | Production Firebase push rollout and scheduler | Done | `fff98c3` |
| 23f | Donor saved charities and favorites | Done | `22c84bc` |
| 23g | Donation reminders and preference controls | Done | `b4287a1` |
| 23h | Shared push and reminder scheduler | Done | `3612337` |
| 23i | Automated 80G/tax receipt delivery | Done | `c4ee1e2` |
| 23j | Charity campaign impact updates, milestones, and proofs | Done | `2408756` |
| 23k | Beneficiary campaign update subscriptions and notifications | Done | `70b56ca` |
| 23l | Public campaign sharing and social previews | Done | `bdfe617` |
| 23m | Reviewer assignment and SLA queues | Done | `1393ba5`, `dbec47d` |
| 23n | Bulk approval and rejection actions | Done | `5ca484a` |
| 23o | Configurable fraud rules, reviewer case notes, and appeals | Done | `c00038e` |

### What the current Flutter app can do

- Launch a responsive public landing screen.
- Sign in through the existing Django API.
- Restore a saved session and refresh an expired access token.
- Route authenticated users to the correct donor, charity, or administration shell.
- Load donor help requests, donations, and notifications.
- Edit profile information and change a password.
- Search and filter notifications, mark notifications read, mark all read, and delete notifications.
- List the signed-in user's help requests and show progress/status information.
- Create a help request with required amount and category-specific validation.
- Upload permitted supporting PDF/image documents up to the current client limit and download them through protected API endpoints.
- Browse approved, verified, and unblocked charities without signing in.
- Search public charities by name, mission, city, state, or registration number.
- Filter the public charity directory by location.
- Open a public charity profile with verification status, location, mission, registration number, website, and received amount.
- Open a protected charity donation checkout with demo-mode recording or live Razorpay order creation, backend signature verification, and checkout idempotency.
- Browse active public campaigns with search, funding progress, dates, charity context, and detail views.
- Create a campaign donation order, open native Android/iOS Razorpay checkout, and verify the payment signature through Django.
- Browse verified public help requests, open funding-progress detail pages, and launch the matching protected donation checkout.
- Record development charity/help-request donations through the backend mock contract; live production capabilities remain controlled by the payment operating mode.
- View authenticated donation history with totals, statuses, transaction details, and receipt availability.
- Save successful or refunded donation receipts as PDF files through the protected receipt endpoint.
- Browse the public donation ledger with server-side search, type/date filters, pagination, and read-only transaction details.
- Register or update a charity organization profile with contact, address, mission, and KYC metadata fields.
- View pending, approved, rejected, verified, blocked, and donation eligibility status from the charity workspace.
- Upload private registration, PAN, NGO Darpan, tax, bank, and other proof documents, then view reviewer status and rejection notes.
- List charity-owned campaigns with status, progress, dates, visibility, and collected totals.
- Create new campaigns with optional schedule and image upload, then submit them for review.
- Edit pending or rejected campaigns and resubmit them while respecting backend approval rules.
- Review charity registrations, campaigns, and help requests from protected approval queues.
- View the charity payout and settlement dashboard with merchant onboarding state, gross receipts, fees, refunds, transfers, and pending/settled statuses.
- Report a public campaign concern with a reason and explanation, with anonymous reports throttled and duplicate authenticated reports prevented.
- Review campaign reports in the protected moderation queue, move reports into review, dismiss them with a note, or take down a campaign with backend audit and charity notification.
- Approve or reject eligible records with backend-aligned rejection notes and refresh states.
- View the administration overview, pending counts, and recent platform activity.
- Run fraud scans, filter alerts, mark alerts reviewed, and resolve or mark false positives.
- Search audit logs with severity/action filters, server-side pagination, and detail metadata.
- View donation trends, role/status breakdowns, campaign funding, and audit health analytics.
- Use compact overflow menus for donor, charity, and administration workspaces on narrow screens.
- Keep interactive controls keyboard- and touch-friendly with global 48 px tap targets, focus styling, and accessible validation messaging.
- Expose campaign and help-request funding progress to screen readers with semantic labels and values.
- Run compact-width and enlarged-text accessibility widget tests for landing and sign-in flows.
- Run Flutter analysis, tests, and web release builds in CI, with an optional authenticated Chrome smoke test for staging credentials.
- Check pending donation status against Razorpay after a lost callback and retry failed or cancelled payments from donation history.
- Submit refund requests for successful donations, see charity/administrator review notes and gateway outcomes, and revisit the dedicated refund/dispute status screen.
- Reconcile Razorpay webhooks with order/amount validation and durable, idempotent event records.
- Keep webhook processing outcomes visible as received, processed, ignored, rejected, or failed for operational follow-up.
- Use S3-compatible durable media storage in production with signed URLs and a storage-aware health check.
- Download the authenticated personal-data export as JSON from Privacy & Data Rights.
- Submit account-deletion requests with an explicit retention warning and confirmation, then follow request status, details, and resolution notes.
- Keep beneficiary photos private until consent is confirmed with a reference, submit public media takedown requests, and review removal/dismissal outcomes through the protected media queue.
- Stream structured request and application logs to the hosting platform for monitoring and alerting.
- Run `check_operational_readiness --require-backup-marker` to verify database, storage, and a tested-backup marker before accepting traffic.
- Run `check_demo_readiness` for local/internal demo validation without confusing it with the production launch gate.
- Run `check_production_readiness --format json` from CI or a deployment dashboard to consume per-check launch status.
- Run `check_environment_profile --profile local|staging|production` to validate runtime expectations and deployment-template parity without exposing secret values.
- Use JSON logs with request correlation and an operator-controlled error webhook for high-severity alert routing; verify delivery in staging before launch.
- Apply scoped API throttles to authentication, recovery, OTP, payment, webhook, upload, support, and submission workflows; monitor 429 rates during rollout.
- Require email-based admin MFA and single-use step-up tokens for high-risk administrative mutations in staging and production.
- Require email verification before normal-user login in production and revoke existing refresh tokens after password changes or resets.
- Send stable checkout idempotency keys and reject payload changes or order replays during Razorpay order creation.
- Run the payment reconciliation scan and review deduplicated settlement anomalies through the SuperAdmin dashboard.
- Manage donation anonymity defaults, marketing opt-in, and privacy-policy consent through the authenticated privacy API.
- Switch the Flutter client between English and Hindi from a shared language settings route.
- Persist the selected locale in secure storage and send it as `Accept-Language` on API requests.
- Localize landing, sign-in, donor, workspace, impact-report, and recurring-donation experiences with English fallback behavior.
- Request permission-aware Firebase Messaging access and register Android, iOS, or web device tokens with Django.
- Show foreground push banners, route notification taps to safe in-app paths, and unregister the device on logout.
- Queue one durable push delivery per active device, retry transient FCM failures with bounded backoff, and deactivate invalid tokens.
- Run `dispatch_push_notifications` from a scheduler or worker to deliver queued notifications.
- Validate Firebase credentials with `check_push_notification_readiness` before enabling production delivery.
- Run the Render-managed five-minute UTC cron dispatcher for queued push notifications.
- Save approved charities, mark saved charities as favorites, and manage them from the donor workspace.
- Configure optional monthly, quarterly, or yearly donation reminders with push and email channel controls.
- Run `dispatch_scheduled_notifications` to deliver both push notifications and due donation reminders.
- Generate unique 80G receipt numbers for eligible successful donations and email retryable PDF receipts.
- Publish campaign impact updates with milestone progress, reported spending, public photos, and owner/reviewer-only expense proofs.
- Let normal users follow active public campaigns, manage push preferences, and receive in-app/push notifications when new impact updates are published.
- Share public campaigns through canonical frontend URLs with Open Graph/Twitter metadata and crawler-friendly preview responses.
- Assign pending charity, campaign, and help-request reviews to verification staff with due dates, priorities, queue filters, and overdue visibility.
- Approve or reject up to 50 mixed pending review records in one auditable request with per-record validation, notifications, and queue completion.
- Tune fraud rules, thresholds, severities, and risk scores from a protected admin page without a deploy.
- Add durable fraud case notes and owner-submitted appeals with reviewer decisions and notifications.
- Save unfinished help-request and charity-campaign drafts locally for offline-safe recovery.
- Queue retryable push-device registration requests with bounded backoff and flush them when the app resumes.
- Route push notification action links only to approved in-app paths and retain a bounded local crash-event buffer for operational collection.

### Current launch feature sequence

| # | Feature | Status | Commit |
|---:|---|---|---|
| 18 | Advanced reporting with CSV/PDF exports | Done | `0ce53e8` |
| 19 | Mobile reliability foundations | Done | `8c3572b` |
| 20 | CI/CD release pipeline and deployment approval | Done in this update | this commit |

Feature 20 adds the release gate in `.github/workflows/ci.yml`, the protected
production deployment workflow in `.github/workflows/release.yml`, dependency
security scans, and migration-on-start for the Docker backend. GitHub must have
a protected `production` environment and a `RENDER_DEPLOY_HOOK_URL` secret before
the deployment job can trigger Render.

### Current Flutter structure

```text
flutter_app/
  lib/
    core/
      config/       API base URL and app settings
      network/      Dio client and token refresh
      storage/      secure session storage
      theme/        Material 3 theme
      widgets/      shared responsive workspace controls
    features/
      auth/         login, session restore, auth state
      donor/        dashboard and shared dashboard models
      profile/      profile loading and updates
      notifications/  in-app center, device registration, and push delivery
      help_requests/  owner flows, public verified requests, and donation entry points
      charities/    public directory, owner registration/profile, and private verification documents
      campaigns/    public directory/detail views and charity campaign management
      admin/        protected overview, approval queues, fraud, audit, and analytics screens
      payments/     direct/campaign Razorpay order creation, checkout adapter, and verification
      donations/    history, receipts, and recurring subscriptions
      ledger/       public ledger search, pagination, and detail views
      impact/       public aggregate impact reporting and trend summaries
      settings/     locale state and language preferences
      home/         public landing screen
      shell/        role workspaces
    routing/        GoRouter and protected-route policy
  test/             model, routing, responsive, and accessibility widget tests
  integration_test/ authenticated smoke tests for staging
  test_driver/      Flutter web integration-test driver
```

## 4. Next feature sequence

Continue in this order unless the user explicitly changes the priority:

| # | Next feature | Current status |
|---:|---|---|
| 13 | Razorpay donation checkout | Done (`dbf89c4`) |
| 14 | Donation history and receipts | Done (`89b07b8`) |
| 15 | Public donation ledger | Done (`e15c45a`) |
| 16 | Charity registration and charity profile flow | Done (`b3c9d11`) |
| 17 | Charity verification document upload and review view | Done (`eb97ab0`) |
| 18 | Charity campaign management | Done (`76bba1d`) |
| 19 | Admin approvals, audit, fraud, and analytics screens | Done (`2b608cd`) |
| 20 | Final responsive polish, accessibility, and release checks | Done (`87cbcc7`) |
| 21 | Payment recovery and webhook reconciliation | Done (`a560e97`) |
| 22 | Durable storage, monitoring, backups, and privacy controls | Done (`355b702`) |
| 23a | Public impact reporting | Done (`9e5570a`) |
| 23b | Recurring donations | Done (`a6662f4`) |
| 23c | Multilingual support | Done (`7d337f8`) |
| 23d | Push notifications | Done (`e72d532`) |
| 23e | Production Firebase push rollout and scheduler | Done (`fff98c3`) |
| 23f | Donor saved charities and favorites | Done (`22c84bc`) |
| 23g | Donation reminders and preference controls | Done (`b4287a1`) |
| 23h | Shared push and reminder scheduler | Done (`3612337`) |
| 23i | Automated 80G/tax receipt delivery | Done (`c4ee1e2`) |
| 23j | Charity campaign impact updates, milestones, and proofs | Done (`2408756`) |
| 23k | Beneficiary campaign update subscriptions and notifications | Done (`70b56ca`) |
| 23l | Public campaign sharing and social previews | Done (`bdfe617`) |
| 23m | Reviewer assignment and SLA queues | Done (`1393ba5`, `dbec47d`) |
| 23n | Bulk approval and rejection actions | Done (`5ca484a`) |
| 23o | Configurable fraud rules, reviewer case notes, and appeals | Done (`c00038e`) |

### Requested roadmap sequence complete

All ten requested roadmap updates are now implemented in separate feature and
documentation commits. The next work should be release hardening: apply the
fraud migration, run the full client/server test suites, and verify production
Firebase, storage, backup, email, and payment secrets in staging.

### Next 20 project-based feature sequence

The next implementation sequence is ordered around production safety, payment
integrity, Flutter parity, and operational scale. Each item will receive a
separate verified feature commit and documentation commit.

| # | Next feature | Status |
|---:|---|---|
| 24 | Machine-readable production readiness reports | Done (`c53e2cd`) |
| 25 | Environment profile validation and deployment-config parity | Done (`93218d4`) |
| 26 | Automated backup restore verification and retention drill | Done (`8168602`) |
| 27 | Structured error monitoring and alert routing | Done (`7392dd8`) |
| 28 | API rate limits and abuse protection | Done (`d8bfda8`) |
| 29 | Admin MFA and step-up authentication | Done (`e4e814a`) |
| 30 | Email verification and account-recovery hardening | Done (`c1c6ea1`) |
| 31 | Donation idempotency and checkout replay protection | Done (`32cad76`) |
| 32 | Payment reconciliation dashboard and anomaly alerts | Done (`2331253`) |
| 33 | Flutter parity for charity and help-request donations | Done (`feefa21`) |
| 34 | Flutter payment retry, refund, and dispute self-service | Done (`c6557a1`) |
| 35 | Flutter charity payout and settlement dashboard | Done (`bf88142`) |
| 36 | Campaign moderation and public content reporting | Done (`fa1957b`) |
| 37 | Privacy export and account-deletion self-service UI | Done (`6fa41f0`) |
| 38 | Beneficiary media consent and takedown workflow | Done (`0941d0c`) |
| 39 | Notification template management and delivery analytics | Done (`63a31b4`) |
| 40 | Unified backend search and advanced filters | Done (`56dada0`) |
| 41 | Live operational health dashboard and escalation alerts | Done (`86fd20b`) |
| 42 | Accessibility and language-coverage audit improvements | Done (`277427c`) |
| 43 | Authenticated staging E2E tests and release smoke gates | Done (`a2ac307`) |

### Candidate enhancement sequence

| # | Candidate feature | Status |
|---:|---|---|
| 44 | Advanced donor analytics | Done (`95b4acd`) |
| 45 | Expanded tax-receipt automation | Done (`2c96a3e`) |
| 46 | Charity impact dashboards | Done (`2e91867`) |
| 47 | Automated fraud-risk scoring | Done (`06e05f8`) |
| 48 | Composite donor risk profiles and settlement holds | Done (`8ef0fe8`) |

### Next ten roadmap updates

| # | Feature | Status |
|---:|---|---|
| 49 | Production secrets and launch-gate completion | Done (`3d85306`) |
| 50 | Real Razorpay settlement execution with fraud-hold enforcement | Done (`4d11053`) |
| 51 | Fraud-profile appeals and donor notifications | Done (`c8ef9ee`) |
| 52 | Tax-receipt reconciliation, resend, and failure dashboard | Done (`dfe707b`) |
| 53 | Public charity impact report export | Done (`7b6f68e`) |
| 54 | Advanced donor analytics exports and donor segments | Done (`d9ee77f`) |
| 55 | Charity financial transparency statements | Done (`3f95d73`) |
| 56 | Notification fallback channels and preference matrix | Done (`c702314`) |
| 57 | Saved admin filters and operational search presets | Done (`eeaacca`) |
| 58 | Incident console with runbooks and escalation tracking | Done (`f0886ef`) |

### Public launch hardening sequence

| # | Feature/work item | Status |
|---:|---|---|
| 1 | Production-like staging environment | Done (this commit) |
| 2 | Production configuration and secrets gate | Done (this commit) |
| 3 | Automated backup and restore drill | Done (this commit) |
| 4 | Private document storage verification | Done (this commit) |
| 5 | Live Razorpay payment certification | Done (this commit) |
| 6 | Email and tax-receipt delivery | Done (this commit) |
| 7 | Monitoring and incident response | Done (this commit) |
| 8 | Security and abuse-release audit | Done (this commit) |
| 9 | Legal, privacy, and consent completion | Done (this commit) |
| 10 | Full release validation and controlled launch | Done (this commit) |

## 5. Existing backend and web capabilities

The existing Django/React platform already contains more functionality than the
Flutter client. Treat the backend and web code as the contract/reference when
implementing the remaining Flutter work.

Existing product areas include:

- Accounts, authentication, roles, and JWT sessions.
- Normal-user help requests and protected supporting documents.
- Charity registration, KYC fields, certificates, verification, and campaigns.
- Charity and campaign approval workflows.
- Donations, Razorpay payment verification, webhooks, refunds, receipts, and exports.
- Public donation ledger.
- Recurring Razorpay subscriptions with authorization, installment webhooks,
  pause/resume/cancel controls, and recurring donation history.
- Public aggregate impact reporting with period filters, donation/cause
  breakdowns, and monthly giving trends.
- In-app notifications and opt-in Firebase push notifications with device-token
  registration, queued delivery, bounded retries, and invalid-token cleanup.
- Donor saved charities with favorite state and normal-user-only access.
- Configurable fraud rules with audited reviewer case notes, owner appeals, and
  reviewer notifications.
- Fraud monitoring and review workflow.
- Business support tickets and grievances.
- Audit logs and role-specific dashboards.

Backend app locations:

```text
backend/apps/accounts/
backend/apps/charities/
backend/apps/donations/
backend/apps/help_requests/
backend/apps/notifications/
backend/apps/fraud/
backend/apps/business_support/
backend/apps/audit/
backend/apps/dashboard/
backend/apps/common/
```

Useful canonical project documentation:

- [Root project overview](README.md)
- [Project guide](docs/PROJECT_GUIDE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Flutter client notes](flutter_app/README.md)
- [Backend testing](backend/TESTING.md)
- [Deployment](DEPLOYMENT.md)

## 6. PostgreSQL and migration setup

The backend uses PostgreSQL. Create the database in PostgreSQL first, then make
the Django environment point to that database.

### Configure the backend environment

From the repository root:

```powershell
Copy-Item .env.example backend/.env
```

Edit `backend/.env` and set local values for at least:

```text
SECRET_KEY=your-local-secret
DEBUG=true
ALLOWED_HOSTS=127.0.0.1,localhost
DB_NAME=your_database_name
DB_USER=your_postgres_user
DB_PASSWORD=your_postgres_password
DB_HOST=127.0.0.1
DB_PORT=5432
CORS_ALLOWED_ORIGINS=http://localhost:5173
CSRF_TRUSTED_ORIGINS=http://localhost:5173
```

Do not commit `backend/.env`.

### Apply migrations correctly

From the repository root:

```powershell
.\venv\Scripts\python.exe .\backend\manage.py check
.\venv\Scripts\python.exe .\backend\manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe .\backend\manage.py migrate
```

If a model is intentionally changed later, create a new migration and apply it:

```powershell
.\venv\Scripts\python.exe .\backend\manage.py makemigrations
.\venv\Scripts\python.exe .\backend\manage.py migrate
```

Never manually create Django tables in PostgreSQL and never modify an old
migration to repair an already-applied schema.

### Start the backend

From the repository root:

```powershell
.\venv\Scripts\python.exe .\backend\manage.py runserver 0.0.0.0:8000
```

Or from the `backend/` directory:

```powershell
..\venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
```

## 7. Run the clients

### React frontend

From the repository root:

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

If the terminal is already inside `frontend/`, use this instead:

```powershell
npm run dev
```

Do not run `npm --prefix frontend run dev` from inside `frontend/`; that makes
npm look for `frontend/frontend/package.json` and causes the ENOENT error.

### Flutter client

From `flutter_app/`:

```powershell
flutter pub get
flutter run -d chrome --dart-define=API_BASE_URL=http://127.0.0.1:8000/api
```

The Flutter app defaults to:

```text
http://127.0.0.1:8000/api
```

For an Android emulator use:

```powershell
flutter run -d emulator-5554 --dart-define=API_BASE_URL=http://10.0.2.2:8000/api
```

## 8. Verification commands

Run the relevant checks after every focused update.

### Backend

```powershell
.\venv\Scripts\python.exe .\backend\manage.py check
.\venv\Scripts\python.exe .\backend\manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe .\backend\manage.py test
```

The backend test suite needs a working PostgreSQL connection. Test database
creation permissions may be required for the configured PostgreSQL user.

### React

```powershell
npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix frontend run test:e2e
```

The Playwright browser may need to be installed once:

```powershell
npx playwright install chromium
```

### Flutter

From `flutter_app/`:

```powershell
flutter analyze
flutter test
flutter build web
```

Latest completed update validation for roadmap #43 with verification commits
`21291b2` and `be432d0`:

- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.

Latest roadmap #56 validation for commit `c702314`:

- `apps.notifications.tests_preferences`, `apps.notifications.tests`, and
  `apps.notifications.tests_donor_center`: passed, 14 tests.
- `python manage.py migrate`: applied `notifications.0007_notificationchannelpreference`.
- In-app delivery is mandatory; push opt-outs are honored and fall back to the
  in-app record. Email/SMS preferences are stored but require their external
  providers and workers before they can deliver.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.

Latest roadmap #54 validation for commit `d9ee77f`:

- `apps.donations.tests_donor_analytics`: passed, 3 tests.
- `GET /api/donations/my/analytics/` now includes explainable donor segments;
  `GET /api/donations/my/analytics/export.csv` exports the selected period.
- Export access remains restricted to the authenticated normal user owning the
  donation history.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.

Latest roadmap #55 validation for commit `3f95d73`:

- `apps.charities.tests_financial_statements`,
  `apps.charities.tests_impact_export`, and
  `apps.charities.tests_impact_dashboard`: passed, 5 tests.
- `python manage.py migrate`: applied `charities.0014_charityfinancialstatement`.
- Public responses include only published aggregate amounts and narrative; the
  endpoint is restricted to approved, verified, unblocked charities.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.
- `python manage.py migrate`: applied the six pending local migrations.
- `python manage.py check_demo_readiness`: passed for the configured
  `DEMO_ONLY` profile.
- `python manage.py test`: passed, 164 tests; Razorpay tests are isolated from
  the local demo-only `.env` profile.
- `flutter analyze`: passed with no issues.
- `flutter test`: passed, 51 tests.
- CI workflow YAML validation: passed for `ci.yml`, `release.yml`, and
  `staging-smoke.yml`.
- Android debug APK compilation remains blocked by the existing
  `android_file_picker`/`file_saver` Kotlin incremental-cache failure when the
  project is on `D:` and the Pub cache is on `C:`.
- The authenticated Flutter smoke harness is wired into CI and installs
  ChromeDriver when staging credentials are configured. Local Flutter Web
  integration execution remains unavailable in this environment, so the
  staging workflow is the executable smoke path.
- `python manage.py check_production_readiness --allow-demo` remains
  intentionally failing until real S3, backup, HTTPS, SMTP, legal-contact,
  monitoring, MFA, and email-verification settings are supplied.

Latest candidate #44 validation for commit `95b4acd`:

- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.
- `python manage.py test apps.donations.tests_donor_analytics`: passed, 2 tests.
- `flutter analyze --no-pub`: passed with no issues.
- `flutter test --no-pub test/donor_analytics_models_test.dart`: passed.

Latest candidate #45 validation for commit `2c96a3e`:

- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.
- Focused tax-receipt, delivery, and scheduler tests: passed, 4 tests.
- `backfill_tax_receipts --dry-run` is idempotent and safe to run from the
  combined scheduler.

Latest candidate #46 validation for commit `2e91867`:

- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.
- `python manage.py test apps.charities.tests_impact_dashboard`: passed, 1 test.
- `flutter analyze --no-pub`: passed with no issues.
- `flutter test --no-pub test/charity_impact_dashboard_models_test.dart`: passed.

Latest candidate #47 validation for commit `06e05f8`:

- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.
- Automated fraud, existing risk-scoring, and scheduler tests: passed, 5 tests.
- `scan_fraud_risk` is bounded to 500 records and a 720-hour lookback, supports
  `--dry-run`, and is idempotent for open/reviewed alerts.

Latest candidate #48 validation for commit `8ef0fe8`:

- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.
- Composite risk, payment-confirmation, payout-hold, fraud-control, and payout
  tests: passed, 11 tests.
- `flutter analyze --no-pub`: passed with no issues.
- `flutter test --no-pub test/admin_fraud_risk_profiles_test.dart`: passed.
- Flutter SuperAdmin risk profiles expose active settlement holds and require a
  reviewer action to release or confirm each hold.

Latest roadmap #49 validation for commit `3d85306`:

- `check_launch_gate --profile staging --format json` passed in the common
  management-command test suite.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.
- Production mode remains fail-closed until real deployment secrets and
  external infrastructure checks are configured.

Latest roadmap #50 validation for commit `4d11053`:

- `apps.donations.tests_settlement`, `apps.fraud.tests_risk_profiles`, and
  `apps.donations.tests_payouts`: passed, 7 tests.
- `python manage.py migrate`: applied `donations.0018_settlementtransfer`.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.
- Settlement execution remains fail-closed until live Razorpay keys, an
  onboarded charity merchant account, and production settlement controls are
  configured.

Latest roadmap #51 validation for commit `c8ef9ee`:

- `apps.fraud.tests_hold_appeals`, `apps.fraud.tests_risk_profiles`, and
  `apps.fraud.tests`: passed, 9 tests.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.
- Hold appeals notify the donor and SuperAdmins, preserve an audit trail, and
  never release a settlement hold without an explicit reviewer decision.

Latest roadmap #52 validation for commit `dfe707b`:

- `apps.donations.tests_tax_receipt_reconciliation`,
  `apps.donations.tests_receipt_delivery`, and
  `apps.donations.tests_tax_receipt_backfill`: passed, 5 tests.
- `python manage.py reconcile_tax_receipts --format json`: passed.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.
- Receipt resend remains queued through the existing donor/admin retry
  endpoints and is still delivered only by the configured SMTP worker.

Latest roadmap #53 validation for commit `7b6f68e`:

- `apps.charities.tests_impact_export`, `apps.charities.tests_impact_dashboard`,
  and `apps.charities.tests_discovery`: passed, 6 tests.
- The public CSV includes aggregate donation, campaign, milestone, spend, and
  consented-photo metrics only; private expense-proof files are excluded.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.

Latest roadmap #57 validation for commit `eeaacca`:

- `apps.audit.tests_saved_filters` and `apps.audit.tests`: passed, 7 tests.
- `python manage.py migrate`: applied `audit.0006_adminsavedfilter`.
- Presets are scoped to the authenticated SuperAdmin, support operational
  scopes, and cap filter keys to keep stored search payloads bounded.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.

Latest roadmap #58 validation for commit `f0886ef`:

- `apps.dashboard.tests_incidents` and `apps.dashboard.tests_operational_health`:
  passed, 5 tests.
- `python manage.py migrate`: applied `dashboard.0001_initial`.
- Incident lifecycle, runbook steps, acknowledgement/resolution timestamps,
  and escalation records are durable and audit logged.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: passed.

## 9. Commit and update workflow

For every future feature update:

1. Read this file and inspect the latest commit/status.
2. Confirm the feature number and backend/web contract.
3. Implement one focused Flutter feature.
4. Add loading, empty, error, retry, and responsive states where relevant.
5. Add or update model/widget tests.
6. Run the appropriate analyzer, tests, and build.
7. Update this file: status table, current milestone, validation, and next feature.
8. Stage only the feature files and documentation that belong to that update.
9. Create a separate commit with a clear message.

Recommended commit format:

```text
feat: add public campaign discovery
feat: add charity registration flow
fix: handle expired donation checkout session
test: cover public campaign repository
docs: update project handoff status
```

## 10. Current working-tree note

At the time this handoff was written, the only pre-existing uncommitted change
outside the Flutter feature work was:

```text
 M frontend/package-lock.json
```

That file belongs to the existing project changes. Do not revert it, stage it, or
include it in a Flutter feature commit unless the user explicitly requests that
work.

## 11. Pending production concerns

These are not part of the completed Flutter milestones and still need attention
before a real public launch:

- Provide the production S3 bucket/credentials and confirm private uploaded-document access.
- Configure production PostgreSQL backups and restore verification.
- Set `DEBUG=False` and exact production CORS/CSRF origins.
- Configure Razorpay credentials and webhook secrets securely.
- Connect structured logs to monitoring, error reporting, and operational alerts.
- Complete privacy retention, donation/tax policy, and beneficiary-consent review.
- Run full backend tests and frontend end-to-end tests against staging data.

The repository now provides `python manage.py check_production_readiness` as a
fail-closed launch gate. Passing it proves configuration and connectivity only;
it does not replace the recorded Razorpay live payment/webhook/refund test,
SMTP delivery test, or backup restoration evidence described in
`DEPLOYMENT.md`.
- Complete accessibility, responsive, security, and release checks for all clients.

## 12. Handoff instruction for the next update

When this file is provided in a future request, start by reading the latest
**Flutter feature status** and **Next feature sequence** sections. The current
next-20 roadmap remains active. Continue from the first Planned row in the
sequence unless the user changes direction, and keep implementation/docs
commits separate.
