# Charity & Donation Transparency Platform

A full-stack charity and donation transparency platform built for India using Django REST Framework, React, and PostgreSQL.

The platform helps people request financial help, allows verified charities to raise donations, and gives donors a transparent way to track where their money goes.

## Project Vision

The goal of this project is to build a public trust-based donation platform where every rupee donated is traceable.

The platform supports:

- People in need requesting financial help
- Verified charities creating donation campaigns
- Donors donating to individuals or charities
- SuperAdmin managing approvals through a custom dashboard
- Transparent public donation ledger
- Fraud monitoring and audit logs
- Small business/startup funding support

## Tech Stack

### Backend

- Python
- Django
- Django REST Framework
- Simple JWT
- PostgreSQL
- Django ORM

### Frontend

- React
- Vite
- React Router
- Axios
- Tailwind CSS

### Database

- PostgreSQL for production
- SQLite only for temporary local development

## Project Structure

```txt
charity-donation-platform/
│
├── backend/
│   ├── apps/
│   │   ├── accounts/
│   │   ├── charities/
│   │   ├── help_requests/
│   │   ├── donations/
│   │   ├── payments/
│   │   ├── dashboard/
│   │   ├── transparency/
│   │   ├── audit/
│   │   ├── fraud/
│   │   ├── notifications/
│   │   ├── documents/
│   │   ├── business_support/
│   │   └── common/
│   │
│   ├── config/
│   ├── manage.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
├── .env.example
└── README.md