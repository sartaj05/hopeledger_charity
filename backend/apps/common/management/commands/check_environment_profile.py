import json
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


REQUIRED_DEPLOYMENT_KEYS = {
    "SECRET_KEY",
    "DEBUG",
    "SECURE_SSL_REDIRECT",
    "RUN_MIGRATIONS_ON_START",
    "ALLOWED_HOSTS",
    "CORS_ALLOWED_ORIGINS",
    "CSRF_TRUSTED_ORIGINS",
    "FRONTEND_BASE_URL",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
    "DB_HOST",
    "DB_PORT",
    "RAZORPAY_KEY_ID",
    "RAZORPAY_KEY_SECRET",
    "RAZORPAY_WEBHOOK_SECRET",
    "PAYMENT_OPERATING_MODE",
    "PAYMENT_MERCHANT_SETTLEMENT_ENABLED",
    "PAYMENT_MERCHANT_ONBOARDING_REQUIRED",
    "PAYMENT_PLATFORM_FEE_PERCENT",
    "PAYMENT_AGGREGATOR_COMPLIANCE_APPROVED",
    "PAYMENT_AGGREGATOR_SETTLEMENT_ENABLED",
    "PAYMENT_AGGREGATOR_ESCROW_ACCOUNT_REFERENCE",
    "PAYMENT_AGGREGATOR_AUTHORIZATION_REFERENCE",
    "ADMIN_STEP_UP_REQUIRED",
    "EMAIL_VERIFICATION_REQUIRED",
    "PUSH_NOTIFICATIONS_ENABLED",
    "FCM_PROJECT_ID",
    "FCM_SERVICE_ACCOUNT_JSON",
    "USE_S3",
    "AWS_STORAGE_BUCKET_NAME",
    "AWS_S3_REGION_NAME",
    "AWS_S3_ENDPOINT_URL",
    "AWS_S3_CUSTOM_DOMAIN",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_S3_QUERYSTRING_AUTH",
    "STORAGE_HEALTHCHECK_KEY",
    "BACKUP_VERIFICATION_OBJECT",
    "PRIVACY_POLICY_VERSION",
    "DATA_RETENTION_DAYS",
    "PRIVACY_CONTACT_EMAIL",
    "GRIEVANCE_OFFICER_EMAIL",
    "INCIDENT_CONTACT_EMAIL",
    "LEGAL_LAST_UPDATED",
    "LOG_LEVEL",
    "LOG_FORMAT",
    "ERROR_ALERT_WEBHOOK_URL",
    "ERROR_ALERT_WEBHOOK_AUTH_TOKEN",
    "ERROR_ALERT_TIMEOUT_SECONDS",
    "ERROR_ALERT_COOLDOWN_SECONDS",
    "ERROR_MONITORING_INCLUDE_TRACEBACK",
    "EMAIL_HOST",
    "EMAIL_PORT",
    "EMAIL_HOST_USER",
    "EMAIL_HOST_PASSWORD",
    "EMAIL_USE_TLS",
}

ENV_KEY_PATTERN = re.compile(r"^\s*([A-Z][A-Z0-9_]*)\s*=")
RENDER_KEY_PATTERN = re.compile(r"^\s*- key:\s*([A-Z][A-Z0-9_]*)\s*$")
RENDER_SERVICE_PATTERN = re.compile(r"^\s{2}- type:\s*(\S+)\s*$")
RENDER_NAME_PATTERN = re.compile(r"^\s{4}name:\s*(\S+)\s*$")


class Command(BaseCommand):
    help = (
        "Validate local, staging, or production environment expectations and "
        "deployment-template variable parity without printing secrets."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--profile",
            choices=("current", "local", "staging", "production"),
            default="current",
            help="Environment profile to validate.",
        )
        parser.add_argument(
            "--format",
            choices=("text", "json"),
            default="text",
            help="Choose human-readable text or machine-readable JSON output.",
        )

    def handle(self, *args, **options):
        self.json_mode = options["format"] == "json"
        profile = self._resolve_profile(options["profile"])
        checks = {}
        failures = []

        self._check_profile(profile, checks, failures)
        self._check_env_example(checks, failures)
        self._check_render_services(profile, checks, failures)

        report = {
            "profile": profile,
            "ready": not failures,
            "checks": checks,
            "failures": failures,
        }
        if self.json_mode:
            self.stdout.write(json.dumps(report, sort_keys=True))
        else:
            for key, value in checks.items():
                prefix = "ok" if value["ok"] else "failed"
                self.stdout.write(f"{prefix}: {key}: {value['message']}")

        if failures:
            raise CommandError(
                "Environment profile validation failed: " + "; ".join(failures)
            )

        if not self.json_mode:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Environment profile '{profile}' is configured and template parity is valid."
                )
            )

    def _resolve_profile(self, requested):
        if requested != "current":
            return requested
        if settings.DEBUG:
            return "local"
        if getattr(settings, "PAYMENT_OPERATING_MODE", "") == "DEMO_ONLY":
            return "staging"
        return "production"

    def _check_profile(self, profile, checks, failures):
        profile_failures = []
        if profile == "local":
            if not settings.DEBUG:
                profile_failures.append("local profile requires DEBUG=True")
            if settings.PAYMENT_OPERATING_MODE != "DEMO_ONLY":
                profile_failures.append("local profile requires DEMO_ONLY payments")
        elif profile == "staging":
            if settings.DEBUG:
                profile_failures.append("staging profile requires DEBUG=False")
            if settings.PAYMENT_OPERATING_MODE != "DEMO_ONLY":
                profile_failures.append("staging profile requires DEMO_ONLY payments")
            if not str(settings.FRONTEND_BASE_URL).startswith("https://"):
                profile_failures.append("staging profile requires an HTTPS frontend URL")
            if not settings.USE_S3:
                profile_failures.append("staging profile requires USE_S3=True")
            if str(getattr(settings, "LOG_LEVEL", "")).upper() == "DEBUG":
                profile_failures.append("staging profile cannot use DEBUG logging")
            if str(getattr(settings, "LOG_FORMAT", "")).lower() != "json":
                profile_failures.append("staging profile requires JSON logging")
            if not getattr(settings, "SECURE_SSL_REDIRECT", False):
                profile_failures.append("staging profile requires HTTPS redirect")
            profile_failures.extend(self._origin_parity_failures())
        else:
            if settings.DEBUG:
                profile_failures.append("production profile requires DEBUG=False")
            if settings.PAYMENT_OPERATING_MODE == "DEMO_ONLY":
                profile_failures.append("production profile cannot use DEMO_ONLY payments")
            if not str(settings.FRONTEND_BASE_URL).startswith("https://"):
                profile_failures.append("production profile requires an HTTPS frontend URL")
            if not settings.USE_S3:
                profile_failures.append("production profile requires USE_S3=True")
            if str(settings.LOG_LEVEL).upper() == "DEBUG":
                profile_failures.append("production profile cannot use DEBUG logging")
            if str(getattr(settings, "LOG_FORMAT", "")).lower() != "json":
                profile_failures.append("production profile requires JSON logging")
            if not str(getattr(settings, "ERROR_ALERT_WEBHOOK_URL", "")).strip():
                profile_failures.append("production profile requires an error alert webhook")
            if not getattr(settings, "ADMIN_STEP_UP_REQUIRED", False):
                profile_failures.append("production profile requires admin step-up MFA")
            if not getattr(settings, "EMAIL_VERIFICATION_REQUIRED", False):
                profile_failures.append("production profile requires email verification")
            if not getattr(settings, "SECURE_SSL_REDIRECT", False):
                profile_failures.append("production profile requires HTTPS redirect")
            if str(getattr(settings, "SECRET_KEY", "")).startswith("django-insecure-"):
                profile_failures.append("production profile requires a managed secret key")
            if len(str(getattr(settings, "SECRET_KEY", ""))) < 50:
                profile_failures.append(
                    "production profile requires a secret key with at least 50 characters"
                )
            if "*" in getattr(settings, "ALLOWED_HOSTS", []):
                profile_failures.append("production profile cannot allow every host")
            profile_failures.extend(self._origin_parity_failures())

        self._finish_check(
            "runtime_profile",
            profile_failures,
            checks,
            failures,
        )

    def _origin_parity_failures(self):
        frontend_url = str(getattr(settings, "FRONTEND_BASE_URL", "")).rstrip("/")
        expected = {frontend_url} if frontend_url else set()
        cors_origins = {
            str(origin).rstrip("/")
            for origin in getattr(settings, "CORS_ALLOWED_ORIGINS", [])
        }
        csrf_origins = {
            str(origin).rstrip("/")
            for origin in getattr(settings, "CSRF_TRUSTED_ORIGINS", [])
        }
        failures = []
        if cors_origins != expected:
            failures.append("CORS_ALLOWED_ORIGINS must exactly match FRONTEND_BASE_URL")
        if csrf_origins != expected:
            failures.append("CSRF_TRUSTED_ORIGINS must exactly match FRONTEND_BASE_URL")
        return failures

    def _check_env_example(self, checks, failures):
        path = Path(settings.BASE_DIR).parent / ".env.example"
        keys = self._read_env_keys(path)
        missing = sorted(REQUIRED_DEPLOYMENT_KEYS - keys)
        self._finish_check(
            "env_example",
            [f".env.example is missing: {', '.join(missing)}"] if missing else [],
            checks,
            failures,
        )

    def _check_render_services(self, profile, checks, failures):
        template_name = "render.staging.yaml" if profile == "staging" else "render.yaml"
        path = Path(settings.BASE_DIR).parent / template_name
        services = self._read_render_service_keys(path)
        expected_by_profile = {
            "staging": {
                "hopeledger-staging-api",
                "hopeledger-staging-push-dispatcher",
                "hopeledger-staging-web",
            },
            "local": {"hopeledger-api", "hopeledger-push-dispatcher"},
            "production": {"hopeledger-api", "hopeledger-push-dispatcher"},
        }
        expected = expected_by_profile[profile]
        backend_services = {
            service_name
            for service_name in expected
            if service_name != "hopeledger-staging-web"
        }
        missing_services = sorted(expected - services.keys())
        service_failures = [
            f"{template_name} is missing services: {', '.join(missing_services)}"
        ] if missing_services else []
        for service_name in sorted(backend_services & services.keys()):
            missing = sorted(REQUIRED_DEPLOYMENT_KEYS - services[service_name])
            if missing:
                service_failures.append(
                    f"{service_name} is missing: {', '.join(missing)}"
                )
        self._finish_check("render_services", service_failures, checks, failures)

    def _finish_check(self, key, errors, checks, failures):
        if errors:
            checks[key] = {"ok": False, "message": "; ".join(errors)}
            failures.extend(errors)
        else:
            checks[key] = {"ok": True, "message": "configured"}

    def _read_env_keys(self, path):
        if not path.exists():
            return set()
        return {
            match.group(1)
            for line in path.read_text(encoding="utf-8").splitlines()
            if (match := ENV_KEY_PATTERN.match(line))
        }

    def _read_render_service_keys(self, path):
        if not path.exists():
            return {}
        services = {}
        current_name = None
        current_keys = set()
        for line in path.read_text(encoding="utf-8").splitlines():
            service_match = RENDER_SERVICE_PATTERN.match(line)
            if service_match:
                if current_name:
                    services[current_name] = current_keys
                current_name = None
                current_keys = set()
                continue
            name_match = RENDER_NAME_PATTERN.match(line)
            if name_match and current_name is None:
                current_name = name_match.group(1)
                continue
            key_match = RENDER_KEY_PATTERN.match(line)
            if key_match and current_name:
                current_keys.add(key_match.group(1))
        if current_name:
            services[current_name] = current_keys
        return services
