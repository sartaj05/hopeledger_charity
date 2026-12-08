# HopeLedger project guide

This is the canonical project guide for maintaining and enhancing HopeLedger.
The source of truth is the application code, database migrations, this guide,
and the CI workflow. Generated office documents and copied documentation packs
are intentionally not part of the source tree.

## Product scope

HopeLedger is an India-focused charity and donation transparency platform.

- Normal users create help requests, upload supporting documents, donate, and
  download receipts.
- Charities complete KYC, submit campaigns, review received donations, and
  export records.
- Verification officers and SuperAdmins review charities, documents, help
  requests, campaigns, fraud alerts, refunds, support tickets, and audit logs.
- Public visitors can browse the verified donation ledger and active campaigns.

## Stack and boundaries

- Backend: Django 5, Django REST Framework, Simple JWT, PostgreSQL.
- Frontend: React, Vite, React Router, Axios, Tailwind CSS.
- Payments: Razorpay order creation, signature verification, and webhooks.
- Deployment: Gunicorn/Docker backend, static Vite frontend, managed PostgreSQL.

The API is the security boundary. Frontend route guards improve navigation but
must never be used as authorization. Private documents are downloaded through
permission-checked API endpoints rather than public media URLs.

## Local setup

1. Start PostgreSQL and create a database and user matching `backend/.env`.
2. Copy the root `.env.example` to `backend/.env` and fill in local values.
3. Copy `frontend/.env.example` to `frontend/.env.local` and set
   `VITE_API_BASE_URL` to the backend API URL ending in `/api`.
4. Install dependencies and apply migrations:

   ```powershell
   # from the repository root
   ..\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   ..\venv\Scripts\python.exe backend\manage.py migrate
   npm --prefix frontend ci
   ```

5. Run the services in separate terminals:

   ```powershell
   ..\venv\Scripts\python.exe backend\manage.py runserver
   npm --prefix frontend run dev
   ```

## Verification workflow

Run these checks before opening a pull request:

```powershell
..\venv\Scripts\python.exe backend\manage.py check
..\venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
npm --prefix frontend run lint
npm --prefix frontend run build
```

With PostgreSQL available, also run:

```powershell
..\venv\Scripts\python.exe backend\manage.py test
npm --prefix frontend run test:e2e
```

Backend tests create a separate PostgreSQL test database, so the configured
database user must be allowed to create databases.

## Enhancement rules

- Make one focused product or security change per commit.
- Add or update an API test for backend behavior and a UI smoke path for
  user-facing behavior.
- Keep serializers responsible for input validation and views responsible for
  permissions/orchestration.
- Use migrations for every model change; never edit an existing migration.
- Keep private files behind authenticated download views and audit sensitive
  actions.
- Do not commit secrets, local environment files, generated builds, coverage,
  office documents, or deployment credentials.
- Prefer small reversible changes and run the verification workflow after each
  feature batch.

## Current known operational requirements

- PostgreSQL must be running for the backend test suite and normal application
  startup.
- Razorpay credentials and webhook secrets are required for real payments.
- Uploaded media needs durable private object storage before production use.
- Production requires `DEBUG=False`, exact CORS/CSRF origins, backups, and
  monitoring.

## Recommended next roadmap

1. Add staging deployment with managed PostgreSQL and private object storage.
2. Add automated backup/restore verification and operational alerting.
3. Expand API coverage for campaign editing, help-request closure, exports, and
   document review edge cases.
4. Add frontend component tests for forms, filters, and protected downloads.
5. Complete privacy retention, donation/tax policy, and beneficiary consent
   review before accepting real public data.
