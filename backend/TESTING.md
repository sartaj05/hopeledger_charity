# Backend verification

The backend uses PostgreSQL in every environment. Start PostgreSQL and confirm
that it is accepting connections on the configured host and port before running
the database-dependent checks.

From `backend/`:

```powershell
$env:DEBUG = "true"
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py test
```

The test suite includes authentication and Razorpay payment verification cases.
Tests create a separate PostgreSQL test database, so the configured database
user must be allowed to create databases.

For deployed environments, set `DEBUG=False` and provide the required secret,
database, host, CORS/CSRF, and Razorpay variables from `.env.example`.
