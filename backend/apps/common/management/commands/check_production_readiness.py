import json

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from apps.charities.models import CharityOrganization
from apps.common.backup_verification import (
    BackupMarkerValidationError,
    verify_backup_marker,
)
from apps.common.storage_security import private_storage_failures


class Command(BaseCommand):
    help = (
        "Fail closed unless database, storage, backups, legal contacts, "
        "email, monitoring, and the configured payment mode are production-ready."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--allow-demo",
            action="store_true",
            help="Allow DEMO_ONLY payment mode for staging or internal review.",
        )
        parser.add_argument(
            "--format",
            choices=("text", "json"),
            default="text",
            help="Choose human-readable text or a machine-readable JSON report.",
        )

    def handle(self, *args, **options):
        self._json_mode = options["format"] == "json"
        self._report = {"ready": False, "checks": {}, "failures": []}
        failures = []

        if settings.DEBUG and not options["allow_demo"]:
            failures.append("DEBUG must be false for a production launch")
            self._record("runtime", False, "DEBUG is enabled")
            self._write(self.style.ERROR("runtime: DEBUG is enabled"))
        else:
            self._record("runtime", True, "runtime configuration accepted")

        self._check_database(failures)
        self._check_migrations(failures)
        self._check_storage(failures)
        self._check_backup_marker(failures)
        self._check_web_origins(failures)
        self._check_email(failures)
        self._check_contacts(failures)
        self._check_monitoring(failures)
        self._check_admin_security(failures)
        self._check_account_security(failures)
        self._check_payment_mode(failures, allow_demo=options["allow_demo"])

        self._report["ready"] = not failures
        self._report["failures"] = failures
        if self._json_mode:
            self.stdout.write(json.dumps(self._report, sort_keys=True))

        if failures:
            raise CommandError(
                "Production readiness failed: " + "; ".join(failures)
            )

        self._write(self.style.SUCCESS("Production readiness checks passed."))

    def _write(self, message):
        if not self._json_mode:
            self.stdout.write(message)

    def _record(self, key, ok, message):
        self._report["checks"][key] = {
            "ok": bool(ok),
            "message": message,
        }

    def _check_database(self, failures):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            self._record("database", True, "ok")
            self._write(self.style.SUCCESS("database: ok"))
        except Exception as error:
            message = f"database unavailable ({error.__class__.__name__})"
            failures.append(message)
            self._record("database", False, message)
            self._write(self.style.ERROR("database: unavailable"))

    def _check_migrations(self, failures):
        try:
            executor = MigrationExecutor(connection)
            plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
            if plan:
                message = f"migrations pending ({len(plan)})"
                failures.append(message)
                self._record("migrations", False, message)
                self._write(self.style.ERROR("migrations: pending"))
            else:
                self._record("migrations", True, "applied")
                self._write(self.style.SUCCESS("migrations: applied"))
        except Exception as error:
            message = f"migrations unavailable ({error.__class__.__name__})"
            failures.append(message)
            self._record("migrations", False, message)
            self._write(self.style.ERROR("migrations: unavailable"))

    def _check_storage(self, failures):
        storage_failures = []
        try:
            if not settings.USE_S3:
                storage_failures.append("storage USE_S3 must be enabled")
            if not settings.AWS_STORAGE_BUCKET_NAME:
                storage_failures.append("storage bucket is missing")
            if not settings.AWS_S3_REGION_NAME:
                storage_failures.append("storage region is missing")
            if not getattr(settings, "AWS_S3_QUERYSTRING_AUTH", False):
                storage_failures.append("storage query-string authentication must be enabled")
            if not default_storage.exists(settings.STORAGE_HEALTHCHECK_KEY):
                storage_failures.append(
                    "storage healthcheck object is missing "
                    f"({settings.STORAGE_HEALTHCHECK_KEY})"
                )
            storage_failures.extend(
                private_storage_failures(
                    default_storage,
                    settings.STORAGE_HEALTHCHECK_KEY,
                )
            )
        except Exception as error:
            storage_failures.append(f"storage unavailable ({error.__class__.__name__})")

        if storage_failures:
            failures.extend(storage_failures)
            self._record("storage", False, "; ".join(storage_failures))
            self._write(self.style.ERROR("storage: not ready"))
        else:
            self._record("storage", True, "private durable storage reachable")
            self._write(
                self.style.SUCCESS("storage: private durable storage reachable")
            )

    def _check_backup_marker(self, failures):
        try:
            marker = verify_backup_marker(
                default_storage,
                settings.BACKUP_VERIFICATION_OBJECT,
            )
            self._record(
                "backup",
                True,
                f"restore marker verified ({marker['backup_id']})",
            )
            self._write(self.style.SUCCESS("backup: restore marker verified"))
        except BackupMarkerValidationError as error:
            message = str(error)
            failures.append(message)
            self._record("backup", False, message)
            self._write(self.style.ERROR("backup: marker check failed"))

    def _check_web_origins(self, failures):
        frontend_url = str(getattr(settings, "FRONTEND_BASE_URL", ""))
        web_failures = []
        if not frontend_url.startswith("https://"):
            web_failures.append("frontend base URL must use HTTPS")
        if not getattr(settings, "CORS_ALLOWED_ORIGINS", []):
            web_failures.append("CORS_ALLOWED_ORIGINS is empty")
        if not getattr(settings, "CSRF_TRUSTED_ORIGINS", []):
            web_failures.append("CSRF_TRUSTED_ORIGINS is empty")

        if web_failures:
            failures.extend(web_failures)
            self._record("web_origins", False, "; ".join(web_failures))
            self._write(self.style.ERROR("web origins: not ready"))
        else:
            self._record("web_origins", True, "configured")
            self._write(self.style.SUCCESS("web origins: configured"))

    def _check_email(self, failures):
        backend = str(getattr(settings, "EMAIL_BACKEND", ""))
        required = (
            getattr(settings, "EMAIL_HOST", ""),
            getattr(settings, "EMAIL_HOST_USER", ""),
            getattr(settings, "EMAIL_HOST_PASSWORD", ""),
        )
        if "console" in backend.lower() or not all(required):
            message = "SMTP receipt delivery is not configured"
            failures.append(message)
            self._record("email", False, message)
            self._write(self.style.ERROR("email: SMTP not ready"))
        else:
            self._record("email", True, "SMTP configured")
            self._write(self.style.SUCCESS("email: SMTP configured"))

    def _check_contacts(self, failures):
        contacts = (
            ("privacy", getattr(settings, "PRIVACY_CONTACT_EMAIL", "")),
            ("grievance", getattr(settings, "GRIEVANCE_OFFICER_EMAIL", "")),
            ("incident", getattr(settings, "INCIDENT_CONTACT_EMAIL", "")),
        )
        invalid = [
            name
            for name, value in contacts
            if not value or value.endswith(".local") or "@" not in value
        ]
        if invalid:
            message = "public/incident contacts invalid: " + ", ".join(invalid)
            failures.append(message)
            self._record("contacts", False, message)
            self._write(self.style.ERROR("contacts: not ready"))
        else:
            self._record("contacts", True, "privacy, grievance, incident configured")
            self._write(
                self.style.SUCCESS("contacts: privacy, grievance, incident configured")
            )

        log_level_ok = getattr(settings, "LOG_LEVEL", "").upper() != "DEBUG"
        if not log_level_ok:
            failures.append("LOG_LEVEL must not be DEBUG in production")
        self._record(
            "logging",
            log_level_ok,
            "configured" if log_level_ok else "LOG_LEVEL must not be DEBUG",
        )

    def _check_monitoring(self, failures):
        monitoring_failures = []
        if str(getattr(settings, "LOG_FORMAT", "")).lower() != "json":
            monitoring_failures.append("LOG_FORMAT must be json for production monitoring")
        if not str(getattr(settings, "ERROR_ALERT_WEBHOOK_URL", "")).strip():
            monitoring_failures.append("error alert webhook is not configured")
        if getattr(settings, "ERROR_ALERT_TIMEOUT_SECONDS", 0) <= 0:
            monitoring_failures.append("ERROR_ALERT_TIMEOUT_SECONDS must be greater than zero")
        if getattr(settings, "ERROR_ALERT_COOLDOWN_SECONDS", -1) < 0:
            monitoring_failures.append("ERROR_ALERT_COOLDOWN_SECONDS cannot be negative")

        if monitoring_failures:
            failures.extend(monitoring_failures)
            self._record("monitoring", False, "; ".join(monitoring_failures))
            self._write(self.style.ERROR("monitoring: not ready"))
        else:
            self._record("monitoring", True, "structured logs and alert routing configured")
            self._write(self.style.SUCCESS("monitoring: structured logs and alert routing configured"))

    def _check_admin_security(self, failures):
        ready = bool(getattr(settings, "ADMIN_STEP_UP_REQUIRED", False))
        message = "admin step-up MFA required" if ready else "admin step-up MFA is disabled"
        self._record("admin_security", ready, message)
        if not ready:
            failures.append("admin step-up MFA is disabled")
            self._write(self.style.ERROR("admin security: step-up MFA disabled"))
        else:
            self._write(self.style.SUCCESS("admin security: step-up MFA required"))

    def _check_account_security(self, failures):
        ready = bool(getattr(settings, "EMAIL_VERIFICATION_REQUIRED", False))
        message = "email verification required" if ready else "email verification is disabled"
        self._record("account_security", ready, message)
        if not ready:
            failures.append("email verification is disabled")
            self._write(self.style.ERROR("account security: email verification disabled"))
        else:
            self._write(self.style.SUCCESS("account security: email verification required"))

    def _check_payment_mode(self, failures, *, allow_demo):
        payment_failures = []
        mode = getattr(settings, "PAYMENT_OPERATING_MODE", "")
        if mode == getattr(settings, "PAYMENT_MODE_DEMO_ONLY", "DEMO_ONLY"):
            if allow_demo:
                self._record("payments", True, "DEMO_ONLY allowed for staging")
                self._write("payments: DEMO_ONLY allowed for staging")
            else:
                payment_failures.append("payments are still in DEMO_ONLY mode")
            if payment_failures:
                failures.extend(payment_failures)
                self._record("payments", False, "; ".join(payment_failures))
                self._write(self.style.ERROR("payments: demo-only mode"))
            return

        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
            payment_failures.append("Razorpay live keys are missing")
        if not settings.RAZORPAY_WEBHOOK_SECRET:
            payment_failures.append("Razorpay webhook secret is missing")

        if mode == getattr(settings, "PAYMENT_MODE_CHARITY_MERCHANT", "CHARITY_MERCHANT"):
            if not settings.PAYMENT_MERCHANT_SETTLEMENT_ENABLED:
                payment_failures.append("charity merchant settlement is disabled")
            try:
                receiving_charities = CharityOrganization.objects.filter(
                    verification_status=CharityOrganization.VerificationStatus.APPROVED,
                    is_verified=True,
                    is_blocked=False,
                    payment_onboarding_status=CharityOrganization.PaymentOnboardingStatus.ACTIVE,
                ).exclude(payment_merchant_account_id="")
                if not receiving_charities.exists():
                    payment_failures.append(
                        "no approved charity receiving merchant is onboarded"
                    )
            except Exception as error:
                payment_failures.append(
                    "receiving charity registry unavailable "
                    f"({error.__class__.__name__})"
                )
        elif mode == getattr(
            settings,
            "PAYMENT_MODE_HOPELEDGER_AGGREGATOR",
            "HOPELEDGER_AGGREGATOR",
        ):
            required = (
                settings.PAYMENT_AGGREGATOR_COMPLIANCE_APPROVED,
                settings.PAYMENT_AGGREGATOR_SETTLEMENT_ENABLED,
                settings.PAYMENT_AGGREGATOR_ESCROW_ACCOUNT_REFERENCE,
                settings.PAYMENT_AGGREGATOR_AUTHORIZATION_REFERENCE,
            )
            if not all(required):
                payment_failures.append(
                    "aggregator legal, escrow, or settlement controls are missing"
                )
        else:
            payment_failures.append(f"unsupported payment mode: {mode}")

        if payment_failures:
            failures.extend(payment_failures)
            self._record("payments", False, "; ".join(payment_failures))
            self._write(self.style.ERROR("payments: not ready"))
        else:
            self._record("payments", True, f"{mode} configured")
            self._write(self.style.SUCCESS(f"payments: {mode} configured"))
