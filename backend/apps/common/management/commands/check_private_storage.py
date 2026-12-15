import json

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError

from apps.common.storage_security import private_storage_failures


class Command(BaseCommand):
    help = "Verify that production document storage is private and signed."

    def add_arguments(self, parser):
        parser.add_argument("--format", choices=("text", "json"), default="text")

    def handle(self, *args, **options):
        failures = []
        checks = {}

        if not settings.USE_S3:
            failures.append("USE_S3 must be enabled for private document storage")
        checks["backend"] = {
            "ok": bool(settings.USE_S3),
            "message": "S3 storage enabled" if settings.USE_S3 else "local storage enabled",
        }

        if not getattr(settings, "AWS_S3_QUERYSTRING_AUTH", False):
            failures.append("AWS_S3_QUERYSTRING_AUTH must be enabled")
        checks["querystring_auth"] = {
            "ok": bool(getattr(settings, "AWS_S3_QUERYSTRING_AUTH", False)),
            "message": "signed URLs required",
        }

        storage_failures = private_storage_failures(
            default_storage,
            settings.STORAGE_HEALTHCHECK_KEY,
        )
        failures.extend(storage_failures)
        checks["signed_url"] = {
            "ok": not storage_failures,
            "message": "HTTPS signed URL contract passed"
            if not storage_failures
            else "; ".join(storage_failures),
        }

        try:
            exists = default_storage.exists(settings.STORAGE_HEALTHCHECK_KEY)
        except Exception as error:
            exists = False
            failures.append(f"storage healthcheck unavailable ({error.__class__.__name__})")
        if not exists:
            failures.append(
                "storage healthcheck object is missing "
                f"({settings.STORAGE_HEALTHCHECK_KEY})"
            )
        checks["healthcheck_object"] = {
            "ok": bool(exists),
            "message": "healthcheck object exists" if exists else "healthcheck object missing",
        }

        report = {"ready": not failures, "checks": checks, "failures": failures}
        if options["format"] == "json":
            self.stdout.write(json.dumps(report, sort_keys=True))
        elif failures:
            self.stdout.write(self.style.ERROR("private storage: not ready"))
        else:
            self.stdout.write(self.style.SUCCESS("Private storage checks passed."))

        if failures:
            raise CommandError("Private storage verification failed: " + "; ".join(failures))
