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

Use an external managed PostgreSQL provider for the database. Configure the
backend with `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`.
Configure the frontend `VITE_API_BASE_URL` to the deployed API URL ending in
`/api`.

### Push notification delivery

Push delivery is opt-in. Configure `PUSH_NOTIFICATIONS_ENABLED=True`, the
Firebase project ID, and the Firebase service-account JSON in the backend
environment. Keep the service-account JSON in the deployment secret store; do
not commit it.

The API queues one durable delivery per active device. Run the dispatcher from
the Render cron service (or another scheduler) at the desired interval:

```powershell
python manage.py dispatch_push_notifications --limit 100
```

The Render Blueprint schedules that command every five minutes in UTC. The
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

After the first deployment, run migrations from the service's deployment
command or a one-off administrative environment before creating demo data.

Uploaded media must use durable object storage before handling real documents.
The container filesystem is not a permanent file store.

Set `USE_S3=True` and provide `AWS_STORAGE_BUCKET_NAME` and
`AWS_S3_REGION_NAME` for S3-compatible durable media storage. The application
uses private, signed media URLs and never falls back to the container
filesystem when production mode is enabled. An IAM role can provide credentials;
`AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` are optional.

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

## Production checklist

- `DEBUG=False`
- a generated random `SECRET_KEY` with at least 50 characters
- exact API/frontend origins in `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS`
- Razorpay live credentials only in platform secrets
- Razorpay webhook URL configured as `/api/donations/razorpay/webhook/`
- database migrations applied
- object storage configured for uploads
- a managed PostgreSQL backup policy with a tested restore and a current
  `BACKUP_VERIFICATION_OBJECT` marker
- `python manage.py check_operational_readiness --require-backup-marker` passes
- `python manage.py check_push_notification_readiness --require-enabled` passes
  before enabling the push dispatcher
- request and application logs are collected from stdout by the hosting platform
- the current `PRIVACY_POLICY_VERSION` is accepted by users before production
  donation traffic
