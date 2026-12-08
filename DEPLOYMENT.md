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

## Production checklist

- `DEBUG=False`
- a generated random `SECRET_KEY` with at least 50 characters
- exact API/frontend origins in `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS`
- Razorpay live credentials only in platform secrets
- Razorpay webhook URL configured as `/api/donations/razorpay/webhook/`
- database migrations applied
- object storage configured for uploads
- a backup policy tested before real donations are accepted
