from datetime import timedelta
from pathlib import Path
from urllib.parse import urlparse

from decouple import Csv, config
from django.core.exceptions import ImproperlyConfigured


BASE_DIR = Path(__file__).resolve().parent.parent


SECRET_KEY = config("SECRET_KEY", default="django-insecure-dev-only-secret-key")
READINESS_SIGNING_KEY = config("READINESS_SIGNING_KEY", default=SECRET_KEY)


def env_bool(name, default=False):
    """Parse deployment booleans with a useful error for invalid values."""
    raw_value = config(name, default=default)

    if isinstance(raw_value, bool):
        return raw_value

    normalized = str(raw_value).strip().lower()
    if normalized in {"1", "true", "yes", "y", "on", "debug", "development"}:
        return True
    if normalized in {"0", "false", "no", "n", "off", "release", "production"}:
        return False

    raise ImproperlyConfigured(
        f"{name} must be a boolean value (true/false), got {raw_value!r}."
    )


DEBUG = env_bool("DEBUG", default=True)

if not DEBUG and (
    SECRET_KEY.startswith("django-insecure-")
    or len(SECRET_KEY) < 50
    or len(set(SECRET_KEY)) < 5
):
    raise ImproperlyConfigured(
        "SECRET_KEY must be a long random value (at least 50 characters) "
        "when DEBUG=False."
    )

ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS",
    default="127.0.0.1,localhost" if DEBUG else "",
    cast=Csv(),
)

if not DEBUG and not ALLOWED_HOSTS:
    raise ImproperlyConfigured("ALLOWED_HOSTS must be set when DEBUG=False.")


# Application definition

INSTALLED_APPS = [
    # Django default apps
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party apps
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "drf_spectacular",

    # Local apps
    "apps.common",
    "apps.accounts",
    "apps.charities",
    "apps.help_requests",
    "apps.donations",
    "apps.audit",
    "apps.fraud",
    "apps.notifications",
    "apps.business_support",
    "apps.chatbot",
    "apps.dashboard",
]


MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",

    "django.middleware.security.SecurityMiddleware",
    "apps.common.logging.RequestContextMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",

    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",

    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",

                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


WSGI_APPLICATION = "config.wsgi.application"


# Database
# PostgreSQL for real development. SQLite is banished from serious work.

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config(
            "DB_NAME",
            default="charity_platform_db" if DEBUG else "",
        ),
        "USER": config("DB_USER", default="postgres" if DEBUG else ""),
        "PASSWORD": config("DB_PASSWORD", default="postgres" if DEBUG else ""),
        "HOST": config("DB_HOST", default="localhost" if DEBUG else ""),
        "PORT": config("DB_PORT", default="5432"),
    }
}

if not DEBUG:
    missing_database_settings = [
        name
        for name, value in DATABASES["default"].items()
        if name in {"NAME", "USER", "PASSWORD", "HOST"} and not value
    ]
    if missing_database_settings:
        raise ImproperlyConfigured(
            "Missing production database settings: "
            + ", ".join(f"DB_{name}" for name in missing_database_settings)
        )


# Custom user model

AUTH_USER_MODEL = "accounts.User"


# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Language and timezone

LANGUAGE_CODE = "en-us"

TIME_ZONE = "Asia/Kolkata"

USE_I18N = True

USE_TZ = True

PRIVACY_POLICY_VERSION = config("PRIVACY_POLICY_VERSION", default="2026-12")
DATA_RETENTION_DAYS = config("DATA_RETENTION_DAYS", default=2555, cast=int)
KYC_EXPIRY_ALERT_DAYS = config("KYC_EXPIRY_ALERT_DAYS", default=60, cast=int)
PRIVACY_CONTACT_EMAIL = config("PRIVACY_CONTACT_EMAIL", default="privacy@hopeledger.local")
GRIEVANCE_OFFICER_EMAIL = config("GRIEVANCE_OFFICER_EMAIL", default="grievance@hopeledger.local")
INCIDENT_CONTACT_EMAIL = config("INCIDENT_CONTACT_EMAIL", default="ops@hopeledger.local")
GRIEVANCE_SLA_HOURS_LOW = config("GRIEVANCE_SLA_HOURS_LOW", default=72, cast=int)
GRIEVANCE_SLA_HOURS_MEDIUM = config("GRIEVANCE_SLA_HOURS_MEDIUM", default=48, cast=int)
GRIEVANCE_SLA_HOURS_HIGH = config("GRIEVANCE_SLA_HOURS_HIGH", default=24, cast=int)
LEGAL_LAST_UPDATED = config("LEGAL_LAST_UPDATED", default="2026-12-10")


# Static and media files

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = config("MEDIA_URL", default="media/")
MEDIA_ROOT = BASE_DIR / "media"

USE_S3 = env_bool("USE_S3", default=not DEBUG)
AWS_STORAGE_BUCKET_NAME = config("AWS_STORAGE_BUCKET_NAME", default="")
AWS_S3_REGION_NAME = config("AWS_S3_REGION_NAME", default="")
AWS_S3_ENDPOINT_URL = config("AWS_S3_ENDPOINT_URL", default="")
AWS_S3_CUSTOM_DOMAIN = config("AWS_S3_CUSTOM_DOMAIN", default="")
AWS_ACCESS_KEY_ID = config("AWS_ACCESS_KEY_ID", default="")
AWS_SECRET_ACCESS_KEY = config("AWS_SECRET_ACCESS_KEY", default="")
AWS_S3_QUERYSTRING_AUTH = env_bool("AWS_S3_QUERYSTRING_AUTH", default=True)
STORAGE_HEALTHCHECK_KEY = config(
    "STORAGE_HEALTHCHECK_KEY",
    default=".healthcheck/hopeledger.txt",
)
BACKUP_VERIFICATION_OBJECT = config(
    "BACKUP_VERIFICATION_OBJECT",
    default=".ops/backup-verification.json",
)

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

if USE_S3:
    missing_storage_settings = [
        name
        for name, value in {
            "AWS_STORAGE_BUCKET_NAME": AWS_STORAGE_BUCKET_NAME,
            "AWS_S3_REGION_NAME": AWS_S3_REGION_NAME,
        }.items()
        if not value
    ]
    if missing_storage_settings:
        raise ImproperlyConfigured(
            "Missing durable storage settings: "
            + ", ".join(missing_storage_settings)
        )

    storage_options = {
        "bucket_name": AWS_STORAGE_BUCKET_NAME,
        "region_name": AWS_S3_REGION_NAME,
        "file_overwrite": False,
        "querystring_auth": AWS_S3_QUERYSTRING_AUTH,
        "querystring_expire": 3600,
    }
    if AWS_S3_ENDPOINT_URL:
        storage_options["endpoint_url"] = AWS_S3_ENDPOINT_URL
    if AWS_ACCESS_KEY_ID:
        storage_options["access_key"] = AWS_ACCESS_KEY_ID
    if AWS_SECRET_ACCESS_KEY:
        storage_options["secret_key"] = AWS_SECRET_ACCESS_KEY

    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": storage_options,
    }

    if not DEBUG and not AWS_S3_QUERYSTRING_AUTH:
        raise ImproperlyConfigured(
            "AWS_S3_QUERYSTRING_AUTH must be enabled in production."
        )

    storage_domain = AWS_S3_CUSTOM_DOMAIN or (
        f"{AWS_STORAGE_BUCKET_NAME}.s3.{AWS_S3_REGION_NAME}.amazonaws.com"
    )
    MEDIA_URL = f"https://{storage_domain}/"


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Django REST Framework

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ),
    "DEFAULT_SCHEMA_CLASS": "apps.common.schema.PlatformAutoSchema",
    "DEFAULT_PAGINATION_CLASS": "apps.common.pagination.PlatformPageNumberPagination",
    "PAGE_SIZE": 10,
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/minute",
        "user": "300/minute",
        "auth": "10/minute",
        "password_reset": "5/hour",
        "otp": "5/hour",
        "payment": "30/minute",
        "webhook": "240/minute",
        "submission": "10/hour",
        "upload": "20/hour",
        "support": "10/hour",
        "admin_mfa": "3/minute",
        "email_verification": "5/hour",
    },
}


# JWT Settings

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=config("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", default=15, cast=int)
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=config("JWT_REFRESH_TOKEN_LIFETIME_DAYS", default=1, cast=int)
    ),

    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,

    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_HEADER_NAME": "HTTP_AUTHORIZATION",

    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}


# CORS

CORS_ALLOWED_ORIGINS = config(
    "CORS_ALLOWED_ORIGINS",
    default="http://localhost:5173" if DEBUG else "",
    cast=Csv(),
)

if not DEBUG and not CORS_ALLOWED_ORIGINS:
    raise ImproperlyConfigured(
        "CORS_ALLOWED_ORIGINS must be set when DEBUG=False."
    )

# Authentication uses JWT Authorization headers; cross-site cookies are not
# required and keeping this disabled reduces CSRF-style credential exposure.
CORS_ALLOW_CREDENTIALS = False

FRONTEND_BASE_URL = config(
    "FRONTEND_BASE_URL",
    default="http://localhost:5173" if DEBUG else "",
)
_webauthn_frontend_url = urlparse(FRONTEND_BASE_URL)
WEBAUTHN_ENABLED = env_bool("WEBAUTHN_ENABLED", default=True)
WEBAUTHN_RP_ID = config(
    "WEBAUTHN_RP_ID",
    default=_webauthn_frontend_url.hostname or "localhost",
)
WEBAUTHN_RP_NAME = config("WEBAUTHN_RP_NAME", default="HopeLedger")
WEBAUTHN_ORIGIN = config(
    "WEBAUTHN_ORIGIN",
    default=(
        f"{_webauthn_frontend_url.scheme}://{_webauthn_frontend_url.netloc}"
        if _webauthn_frontend_url.scheme and _webauthn_frontend_url.netloc
        else "http://localhost:5173"
    ),
)
WEBAUTHN_TIMEOUT_MS = config("WEBAUTHN_TIMEOUT_MS", default=60000, cast=int)
WEBAUTHN_USER_VERIFICATION_REQUIRED = env_bool(
    "WEBAUTHN_USER_VERIFICATION_REQUIRED",
    default=True,
)
EMAIL_VERIFICATION_REQUIRED = env_bool(
    "EMAIL_VERIFICATION_REQUIRED",
    default=not DEBUG,
)
DONOR_2FA_ENABLED = env_bool("DONOR_2FA_ENABLED", default=True)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="no-reply@hopeledger.local")
EMAIL_BACKEND = config(
    "EMAIL_BACKEND",
    default="django.core.mail.backends.console.EmailBackend" if DEBUG else "django.core.mail.backends.smtp.EmailBackend",
)
EMAIL_HOST = config("EMAIL_HOST", default="localhost")
EMAIL_PORT = config("EMAIL_PORT", default=25, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", default=False)
SMS_PROVIDER = config("SMS_PROVIDER", default="CONSOLE" if DEBUG else "DISABLED")
SMS_PROVIDER_URL = config("SMS_PROVIDER_URL", default="")
SMS_PROVIDER_TOKEN = config("SMS_PROVIDER_TOKEN", default="")
SMS_PROVIDER_TIMEOUT_SECONDS = config("SMS_PROVIDER_TIMEOUT_SECONDS", default=10, cast=int)


# Production transport and browser hardening. These defaults stay permissive
# for local HTTP development and become secure automatically in production.
SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", default=not DEBUG)
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

if not DEBUG and not SECURE_SSL_REDIRECT:
    raise ImproperlyConfigured(
        "SECURE_SSL_REDIRECT must be enabled when DEBUG=False."
    )


# CSRF trusted origins

CSRF_TRUSTED_ORIGINS = config(
    "CSRF_TRUSTED_ORIGINS",
    default=(
        "http://localhost:5173,http://127.0.0.1:5173"
        if DEBUG
        else ""
    ),
    cast=Csv(),
)

if not DEBUG and not CSRF_TRUSTED_ORIGINS:
    raise ImproperlyConfigured(
        "CSRF_TRUSTED_ORIGINS must be set when DEBUG=False."
    )


# API docs

SPECTACULAR_SETTINGS = {
    "TITLE": "Charity & Donation Transparency Platform API",
    "DESCRIPTION": "Backend APIs for donation, charity, help requests, transparency ledger, and admin dashboard.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "PREPROCESSING_HOOKS": ["config.schema_hooks.include_canonical_api_paths"],
    "ENUM_NAME_OVERRIDES": {
        "SupportTicketCategory": "apps.business_support.models.SupportTicket.Category",
        "SupportTicketStatus": "apps.business_support.models.SupportTicket.Status",
        "SupportTicketPriority": "apps.business_support.models.SupportTicket.Priority",
        "CharityVerificationStatus": "apps.charities.models.CharityOrganization.VerificationStatus",
        "HelpRequestVerificationStatus": "apps.help_requests.models.HelpRequest.VerificationStatus",
        "HelpRequestCategory": "apps.help_requests.models.HelpRequest.RequestCategory",
        "CampaignStatus": "apps.charities.models.CharityCampaign.CampaignStatus",
        "DonationStatus": "apps.donations.models.Donation.DonationStatus",
        "DonationType": "apps.donations.models.Donation.DonationType",
        "FraudStatus": "apps.fraud.models.FraudAlert.Status",
        "CharityVerificationDocumentType": "apps.charities.models.CharityVerificationDocument.DocumentType",
        "HelpRequestDocumentType": "apps.help_requests.models.HelpRequestDocument.DocumentType",
        "AttachmentConsentStatus": "apps.charities.models.CampaignImpactAttachment.ConsentStatus",
        "PublishedDocumentStatus": "apps.accounts.models.LegalDocument.Status",
        "FraudAppealStatus": "apps.fraud.models.FraudAppeal.Status",
    },
}



import os

PAYMENT_MODE_CHARITY_MERCHANT = "CHARITY_MERCHANT"
PAYMENT_MODE_HOPELEDGER_AGGREGATOR = "HOPELEDGER_AGGREGATOR"
PAYMENT_MODE_DEMO_ONLY = "DEMO_ONLY"
PAYMENT_OPERATING_MODES = (
    PAYMENT_MODE_CHARITY_MERCHANT,
    PAYMENT_MODE_HOPELEDGER_AGGREGATOR,
    PAYMENT_MODE_DEMO_ONLY,
)
PAYMENT_OPERATING_MODE = config(
    "PAYMENT_OPERATING_MODE",
    default=PAYMENT_MODE_CHARITY_MERCHANT if DEBUG else PAYMENT_MODE_DEMO_ONLY,
).strip().upper()
ADMIN_STEP_UP_REQUIRED = env_bool(
    "ADMIN_STEP_UP_REQUIRED",
    default=not DEBUG,
)
if PAYMENT_OPERATING_MODE not in PAYMENT_OPERATING_MODES:
    raise ImproperlyConfigured(
        "PAYMENT_OPERATING_MODE must be one of: "
        + ", ".join(PAYMENT_OPERATING_MODES)
        + "."
    )

PAYMENT_MERCHANT_SETTLEMENT_ENABLED = env_bool(
    "PAYMENT_MERCHANT_SETTLEMENT_ENABLED",
    default=False,
)
PAYMENT_MERCHANT_ONBOARDING_REQUIRED = env_bool(
    "PAYMENT_MERCHANT_ONBOARDING_REQUIRED",
    default=not DEBUG,
)
PAYMENT_BANK_VERIFICATION_REQUIRED = env_bool(
    "PAYMENT_BANK_VERIFICATION_REQUIRED",
    default=not DEBUG,
)
PAYOUT_CHANGE_COOLDOWN_HOURS = config(
    "PAYOUT_CHANGE_COOLDOWN_HOURS",
    default=24,
    cast=int,
)
SETTLEMENT_MAX_RETRIES = config("SETTLEMENT_MAX_RETRIES", default=3, cast=int)
SETTLEMENT_RETRY_BASE_DELAY_SECONDS = config(
    "SETTLEMENT_RETRY_BASE_DELAY_SECONDS",
    default=300,
    cast=int,
)
PAYMENT_PLATFORM_FEE_PERCENT = config("PAYMENT_PLATFORM_FEE_PERCENT", default="0")
PAYMENT_AGGREGATOR_COMPLIANCE_APPROVED = env_bool(
    "PAYMENT_AGGREGATOR_COMPLIANCE_APPROVED",
    default=False,
)
PAYMENT_AGGREGATOR_SETTLEMENT_ENABLED = env_bool(
    "PAYMENT_AGGREGATOR_SETTLEMENT_ENABLED",
    default=False,
)
PAYMENT_AGGREGATOR_ESCROW_ACCOUNT_REFERENCE = config(
    "PAYMENT_AGGREGATOR_ESCROW_ACCOUNT_REFERENCE",
    default="",
)
PAYMENT_AGGREGATOR_AUTHORIZATION_REFERENCE = config(
    "PAYMENT_AGGREGATOR_AUTHORIZATION_REFERENCE",
    default="",
)

if (
    not DEBUG
    and PAYMENT_OPERATING_MODE == PAYMENT_MODE_CHARITY_MERCHANT
    and not PAYMENT_MERCHANT_SETTLEMENT_ENABLED
):
    raise ImproperlyConfigured(
        "PAYMENT_MERCHANT_SETTLEMENT_ENABLED must be true when "
        "PAYMENT_OPERATING_MODE=CHARITY_MERCHANT and DEBUG=False."
    )

if not DEBUG and PAYMENT_OPERATING_MODE == PAYMENT_MODE_HOPELEDGER_AGGREGATOR:
    if not PAYMENT_AGGREGATOR_COMPLIANCE_APPROVED:
        raise ImproperlyConfigured(
            "PAYMENT_AGGREGATOR_COMPLIANCE_APPROVED must be true when "
            "PAYMENT_OPERATING_MODE=HOPELEDGER_AGGREGATOR and DEBUG=False."
        )
    if not PAYMENT_AGGREGATOR_SETTLEMENT_ENABLED:
        raise ImproperlyConfigured(
            "PAYMENT_AGGREGATOR_SETTLEMENT_ENABLED must be true when "
            "PAYMENT_OPERATING_MODE=HOPELEDGER_AGGREGATOR and DEBUG=False."
        )
    if not PAYMENT_AGGREGATOR_ESCROW_ACCOUNT_REFERENCE:
        raise ImproperlyConfigured(
            "PAYMENT_AGGREGATOR_ESCROW_ACCOUNT_REFERENCE is required for "
            "HOPELEDGER_AGGREGATOR mode."
        )
    if not PAYMENT_AGGREGATOR_AUTHORIZATION_REFERENCE:
        raise ImproperlyConfigured(
            "PAYMENT_AGGREGATOR_AUTHORIZATION_REFERENCE is required for "
            "HOPELEDGER_AGGREGATOR mode."
        )

RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")
RAZORPAY_CURRENCY = os.getenv("RAZORPAY_CURRENCY", "INR")
RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
RAZORPAY_RECURRING_TOTAL_COUNT = int(
    os.getenv("RAZORPAY_RECURRING_TOTAL_COUNT", "120")
)

PUSH_NOTIFICATIONS_ENABLED = env_bool("PUSH_NOTIFICATIONS_ENABLED", default=False)
FCM_PROJECT_ID = config("FCM_PROJECT_ID", default="")
FCM_SERVICE_ACCOUNT_JSON = config("FCM_SERVICE_ACCOUNT_JSON", default="")
FCM_SEND_TIMEOUT_SECONDS = config("FCM_SEND_TIMEOUT_SECONDS", default=10, cast=int)

if not DEBUG and PUSH_NOTIFICATIONS_ENABLED and (
    not FCM_PROJECT_ID or not FCM_SERVICE_ACCOUNT_JSON
):
    raise ImproperlyConfigured(
        "FCM_PROJECT_ID and FCM_SERVICE_ACCOUNT_JSON must be set when "
        "PUSH_NOTIFICATIONS_ENABLED=true."
    )

if not DEBUG and (not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET):
    raise ImproperlyConfigured(
        "RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET must be set when DEBUG=False."
    )

if not DEBUG:
    # Render terminates TLS at its proxy and forwards the original scheme.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True


# Keep application and request failures visible to the hosting platform's log
# collector without requiring a vendor-specific monitoring SDK. Production
# uses JSON logs and an optional operator-controlled webhook for high-severity
# alert routing.
LOG_LEVEL = config("LOG_LEVEL", default="DEBUG" if DEBUG else "INFO")
LOG_FORMAT = config("LOG_FORMAT", default="text" if DEBUG else "json").strip().lower()
if LOG_FORMAT not in {"text", "json"}:
    raise ImproperlyConfigured("LOG_FORMAT must be either 'text' or 'json'.")
ERROR_ALERT_WEBHOOK_URL = config("ERROR_ALERT_WEBHOOK_URL", default="").strip()
ERROR_ALERT_WEBHOOK_AUTH_TOKEN = config(
    "ERROR_ALERT_WEBHOOK_AUTH_TOKEN",
    default="",
).strip()
ERROR_ALERT_TIMEOUT_SECONDS = config(
    "ERROR_ALERT_TIMEOUT_SECONDS",
    default=5,
    cast=int,
)
ERROR_ALERT_COOLDOWN_SECONDS = config(
    "ERROR_ALERT_COOLDOWN_SECONDS",
    default=300,
    cast=int,
)
ERROR_MONITORING_INCLUDE_TRACEBACK = env_bool(
    "ERROR_MONITORING_INCLUDE_TRACEBACK",
    default=False,
)
OPERATIONS_ALERT_PENDING_APPROVALS = config(
    "OPERATIONS_ALERT_PENDING_APPROVALS",
    default=25,
    cast=int,
)
OPERATIONS_ALERT_FAILED_DONATIONS = config(
    "OPERATIONS_ALERT_FAILED_DONATIONS",
    default=10,
    cast=int,
)
OPERATIONS_ALERT_QUEUED_PUSH_DELIVERIES = config(
    "OPERATIONS_ALERT_QUEUED_PUSH_DELIVERIES",
    default=50,
    cast=int,
)
DATABASE_LATENCY_WARN_MS = config(
    "DATABASE_LATENCY_WARN_MS",
    default=200,
    cast=int,
)
DATABASE_LATENCY_CRITICAL_MS = config(
    "DATABASE_LATENCY_CRITICAL_MS",
    default=1000,
    cast=int,
)
DATABASE_SLOW_QUERY_THRESHOLD_MS = config(
    "DATABASE_SLOW_QUERY_THRESHOLD_MS",
    default=250,
    cast=int,
)

selected_formatter = "structured_json" if LOG_FORMAT == "json" else "production"
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "production": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
        "structured_json": {
            "()": "apps.common.logging.StructuredJSONFormatter",
        },
    },
    "filters": {
        "request_context": {
            "()": "apps.common.logging.RequestContextFilter",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": selected_formatter,
            "filters": ["request_context"],
        },
    },
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "django.server": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "apps": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
    },
}

if ERROR_ALERT_WEBHOOK_URL:
    LOGGING["handlers"]["alert_webhook"] = {
        "class": "apps.common.logging.AlertWebhookHandler",
        "level": "ERROR",
    }
    for logger_name in ("django.request", "django.server", "apps"):
        LOGGING["loggers"][logger_name]["handlers"].append("alert_webhook")
