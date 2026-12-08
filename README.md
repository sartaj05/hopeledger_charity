# Charity & Donation Transparency Platform

A full-stack charity and donation transparency platform built for India using
Django REST Framework, React, and PostgreSQL.

## Features

- Verified help requests for food, medical, education, emergency, business, and livelihood support.
- Charity KYC, campaign approval, donations, refunds, and PDF receipts.
- Razorpay signature verification and webhook reconciliation.
- Fraud monitoring, notifications, support tickets, and audit logs.
- Read-only public donation ledger.

## Technology

- Backend: Django, Django REST Framework, Simple JWT, PostgreSQL
- Frontend: React, Vite, React Router, Axios, Tailwind CSS
- Payments: Razorpay
- Deployment: Gunicorn, WhiteNoise, Docker, Render blueprint

## Project structure

```text
backend/
  apps/
    accounts/          authentication and roles
    audit/             audit events and admin log views
    charities/         charity KYC and campaigns
    help_requests/     beneficiary requests and protected documents
    donations/         payments, refunds, receipts, and public ledger
    fraud/             fraud alerts and review workflow
    notifications/     in-app notifications
    business_support/  support tickets and grievances
    dashboard/         role-specific dashboard APIs
    common/            shared permissions and management commands
  config/
frontend/
  src/
docs/
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Project guide](docs/PROJECT_GUIDE.md)
- [Project status and future handoff](PROJECT_STATUS_README.md)
- [Deployment](DEPLOYMENT.md)
- [Backend testing](backend/TESTING.md)

## Local development

Copy `.env.example` to `backend/.env` and `frontend/.env.example` to
`frontend/.env.local`, then update the values for your machine. Start
PostgreSQL before running the backend.

From `backend/`:

```powershell
python manage.py migrate
python manage.py runserver
```

From `frontend/` in a second terminal:

```powershell
npm ci
npm run dev
```

Useful verification commands are `npm run lint`, `npm run build`, and
`npm run test:e2e`. Install the Playwright browser once with
`npx playwright install chromium` before running the end-to-end suite.

For production deployment and environment variables, see
[DEPLOYMENT.md](DEPLOYMENT.md).
