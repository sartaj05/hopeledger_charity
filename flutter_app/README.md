# HopeLedger Flutter client

This folder is the Flutter client for the existing HopeLedger platform. It is being
implemented feature-by-feature against the current Django API in `../backend` and the
current web experience in `../frontend`.

## First setup

From this folder:

```powershell
flutter pub get
flutter run -d chrome --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1
```

Start the existing backend from the repository root in another terminal:

```powershell
.\venv\Scripts\python.exe .\backend\manage.py runserver 0.0.0.0:8000
```

The backend uses the PostgreSQL settings in `backend/.env`, including the configured
PostgreSQL port. For an Android emulator, use
`--dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1`; for an iOS simulator or desktop,
`http://127.0.0.1:8000/api/v1` is appropriate.

## Current milestone

The foundation, authentication, session, role-shell, donor-dashboard, profile, notification, help-request, public-charity, public-campaign, payment, ledger, charity-profile, verification-document, charity-campaign, administration, release-readiness, payment-recovery, impact-reporting, recurring-donation, multilingual, push-notification, saved-charity, donation-reminder, automated-tax-receipt, campaign-impact-update, campaign-update-subscription, public-campaign-sharing, reviewer-sla, and bulk-review milestones include:

- Material 3 theme and responsive landing screen.
- GoRouter navigation for the landing and sign-in routes.
- Dio API client configured for the existing Django API.
- Secure token storage for access token, refresh token, and profile data.
- Login integration with `POST /api/accounts/login/`.
- Logout integration with `POST /api/accounts/logout/`.
- Automatic access-token refresh through `POST /api/accounts/token/refresh/`.
- Session restoration from secure storage when the app launches.
- A signed-in session screen that confirms the returned profile and role.
- Protected donor, charity, and administration routes.
- Responsive role-specific workspace shells.
- Donor dashboard data from help requests, donations, and notifications APIs.
- Profile loading, username/phone/address updates, and password changes.
- Notification search, read/unread filtering, mark-one-read, mark-all-read, and delete actions.
- Authenticated help-request listing, funding progress, status badges, and close-request action.
- Help-request creation with category-specific business/livelihood validation.
- Supporting-document upload with PDF/image filtering, 5 MB validation, and authenticated download.
- Anonymous approved-charity directory with client-side search, location filters, verification badges, and responsive cards.
- Public charity profiles backed by the approved charity detail endpoint.
- Public campaign discovery backed by the approved campaign list endpoint.
- Campaign search, funding progress, dates, charity context, detail views, and retry/empty states.
- Native Android/iOS Razorpay campaign donation checkout with backend order creation and signature verification.
- Authenticated donation history with pending/success/refunded states and PDF receipt saving.
- Public donation ledger with server-side search, type/date filters, pagination, and read-only transaction detail.
- Charity organization registration, editable profile details, KYC metadata fields, and approval/rejection status.
- Private charity verification document upload, download, and reviewer status display.
- Charity-owned campaign listing with search, status/progress summaries, and collected totals.
- Charity campaign creation and editing with optional dates/image, backend validation, and review submission states.
- Protected administration overview with pending approval counts and recent activity.
- Charity registration, campaign, and help-request approval queues with approve/reject actions.
- Fraud alert scanning, filtering, review, resolution, and false-positive handling.
- Server-side audit log search, filters, pagination, and detail metadata.
- Analytics cards, donation trends, campaign funding, and status breakdowns.
- Compact workspace overflow menus for donor, charity, and administration navigation.
- Global touch-target, focus, tooltip, and validation defaults designed for keyboard and assistive-technology use.
- Screen-reader progress semantics for campaign and help-request funding states.
- Compact-width accessibility widget coverage with enlarged text scaling.
- CI analysis, tests, and Flutter web release builds, plus an optional authenticated Chrome smoke test driven by staging secrets.
- Donation history actions to check Razorpay status after a lost callback and retry pending, failed, or cancelled payments.
- Backend payment recovery endpoints that reuse a donation record while issuing a fresh Razorpay order.
- Durable Razorpay webhook event records with event-ID idempotency, captured amount/order validation, and explicit processing outcomes.
- Recurring Razorpay donation subscriptions with monthly/yearly authorization,
  installment reconciliation, and donor pause/resume/cancel controls.
- English/Hindi localization with a persisted language setting, shared language
  route, and `Accept-Language` propagation to the Django API.
- Permission-aware Firebase Cloud Messaging registration for Android, iOS, and
  web, including token refresh, foreground banners, deep-link targets, and
  backend unregister on logout.
- Donor saved charities with favorite toggles, a saved-charity workspace page,
  and public-directory save controls for authenticated normal users.
- Optional monthly, quarterly, or yearly donation reminders with push/email
  preference controls and a scheduled backend dispatcher.
- 80G receipt number and delivery-status visibility in donation history; eligible
  receipts are emailed automatically by the backend scheduler.
- Charity campaign impact updates with milestone progress, reported spending,
  public photo metadata, and private expense-proof controls.
- Follow active public campaigns from Flutter, manage campaign subscriptions,
  and control push notifications for new impact updates.
- Copy canonical campaign links from the campaign detail view and render
  campaign sharing metadata returned by the public API.
- View reviewer SLA queues, filter by review target type, assign pending work
  to the current reviewer, see overdue state, and complete assignments.
- Select mixed pending review records and approve or reject them in bulk with
  per-record validation and required rejection reasons.
- Tune protected fraud rules, record case notes, and review owner appeals from
  the administration workspace.
- Widget and model tests for the administration and fraud-control flows.

Public impact reporting, recurring donations, multilingual support, and push
notifications are now available. Production still requires Firebase platform
configuration and the deployment secrets described below.

## Planned feature order

1. Authentication and session restoration.
2. Role-aware donor, charity, and administrator shells.
3. Notifications and profile settings.
4. Help requests and supporting documents.
5. Charity verification, campaigns, and approvals.
6. Donations, Razorpay checkout, receipts, and public ledger.
7. Administration, audit history, analytics, and responsive polish.
8. Payment recovery and webhook reconciliation.
9. Durable storage, monitoring, backups, and privacy controls.
10. Public impact reporting.
11. Recurring donations.
12. Multilingual support.
13. Push notifications (implemented; production configuration pending).
14. Donor favorites and saved charities.
15. Donation reminders and preference controls.
16. Automated 80G/tax receipt delivery.
17. Campaign impact updates, milestones, photos, and expense proofs.
18. Campaign update subscriptions and beneficiary notifications.
19. Public campaign sharing and social previews.
20. Reviewer assignment and SLA queues.
21. Bulk approval and rejection actions.
22. Configurable fraud rules, reviewer case notes, and appeals.

The Flutter app consumes the same backend contracts; it does not create a second database
or duplicate Django business rules.

## Push notification configuration

Android and iOS builds require the Firebase project files generated for the
target app (`google-services.json` and `GoogleService-Info.plist`). Do not
commit those files if the project treats them as deployment secrets.

Web builds must provide Firebase options and a Web Push VAPID key:

```powershell
flutter build web --dart-define=FIREBASE_API_KEY=... `
  --dart-define=FIREBASE_APP_ID=... `
  --dart-define=FIREBASE_MESSAGING_SENDER_ID=... `
  --dart-define=FIREBASE_PROJECT_ID=... `
  --dart-define=FIREBASE_AUTH_DOMAIN=... `
  --dart-define=FIREBASE_STORAGE_BUCKET=... `
  --dart-define=FIREBASE_VAPID_KEY=...
```

After a signed-in user grants permission, the client registers its FCM token
with `/api/notifications/devices/`. The backend dispatcher sends queued
notifications and retries transient delivery failures. The production Render
Blueprint runs it every five minutes in UTC. Configure the same database,
storage, and Firebase secrets on the API and cron services, then run
`python manage.py check_push_notification_readiness --require-enabled` before
enabling push delivery.
