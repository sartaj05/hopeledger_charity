from django.conf import settings
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = (
        "Check database, durable media storage, and optional backup verification "
        "before accepting production traffic."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--require-backup-marker",
            action="store_true",
            help=(
                "Require the configured backup verification object to exist in "
                "the configured storage backend."
            ),
        )

    def handle(self, *args, **options):
        failures = []

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            self.stdout.write(self.style.SUCCESS("database: ok"))
        except Exception as error:
            failures.append(f"database: {error.__class__.__name__}")
            self.stdout.write(self.style.ERROR("database: unavailable"))

        try:
            default_storage.exists(settings.STORAGE_HEALTHCHECK_KEY)
            if not settings.DEBUG and not settings.USE_S3:
                failures.append("storage: USE_S3 must be enabled in production")
                self.stdout.write(
                    self.style.ERROR("storage: local filesystem is not durable")
                )
            else:
                self.stdout.write(self.style.SUCCESS("storage: reachable"))
        except Exception as error:
            failures.append(f"storage: {error.__class__.__name__}")
            self.stdout.write(self.style.ERROR("storage: unavailable"))

        if options["require_backup_marker"]:
            try:
                marker_exists = default_storage.exists(
                    settings.BACKUP_VERIFICATION_OBJECT
                )
            except Exception as error:
                marker_exists = False
                failures.append(
                    f"backup: {error.__class__.__name__} while checking marker"
                )

            if marker_exists:
                self.stdout.write(self.style.SUCCESS("backup: verification marker found"))
            else:
                failures.append(
                    "backup: verification marker is missing "
                    f"({settings.BACKUP_VERIFICATION_OBJECT})"
                )
                self.stdout.write(self.style.ERROR("backup: verification marker missing"))
        else:
            self.stdout.write("backup: marker check skipped")

        if failures:
            raise CommandError("Operational readiness failed: " + "; ".join(failures))

        self.stdout.write(self.style.SUCCESS("Operational readiness checks passed."))
