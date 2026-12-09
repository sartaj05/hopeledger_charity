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

The root `render.yaml` defines one Docker web service for Django and one static
site for Vite. Create the services from the repository blueprint, then provide
the values marked `sync: false` in the Render dashboard.

Use an external managed PostgreSQL provider for the database. Configure the
backend with `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`.
Configure the frontend `VITE_API_BASE_URL` to the deployed API URL ending in
`/api`.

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
- request and application logs are collected from stdout by the hosting platform
- the current `PRIVACY_POLICY_VERSION` is accepted by users before production
  donation traffic
