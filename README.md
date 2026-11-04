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
- [Deployment](DEPLOYMENT.md)
- [Backend testing](backend/TESTING.md)

## Local development

Configure `backend/.env` and `frontend/.env.local` from the example files.
Start PostgreSQL, then run the backend and frontend development servers.

For production deployment and environment variables, see
[DEPLOYMENT.md](DEPLOYMENT.md).
