import json

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError

from apps.common.backup_verification import (
    BackupMarkerValidationError,
    verify_backup_marker,
)


class Command(BaseCommand):
    help = "Validate the durable backup restore verification marker."

    def add_arguments(self, parser):
        parser.add_argument("--max-age-days", type=int, default=7)
        parser.add_argument("--allow-local", action="store_true")
        parser.add_argument("--format", choices=("text", "json"), default="text")

    def handle(self, *args, **options):
        failures = []
        if options["max_age_days"] < 0:
            failures.append("max age days cannot be negative")
        if not settings.USE_S3 and not options["allow_local"]:
            failures.append("USE_S3 must be enabled for backup verification")

        marker = None
        if not failures:
            try:
                marker = verify_backup_marker(
                    default_storage,
                    settings.BACKUP_VERIFICATION_OBJECT,
                    max_age_days=options["max_age_days"],
                )
            except BackupMarkerValidationError as error:
                failures.append(str(error))

        report = {
            "ready": not failures,
            "marker": marker,
            "failures": failures,
        }
        if options["format"] == "json":
            self.stdout.write(json.dumps(report, sort_keys=True))
        elif failures:
            self.stdout.write(self.style.ERROR("backup: verification failed"))
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "backup: restore marker is valid and within the configured age window"
                )
            )

        if failures:
            raise CommandError("Backup restore verification failed: " + "; ".join(failures))
