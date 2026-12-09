from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.notifications.push import get_push_configuration_errors


class Command(BaseCommand):
    help = "Check Firebase push configuration before enabling production delivery."

    def add_arguments(self, parser):
        parser.add_argument(
            "--require-enabled",
            action="store_true",
            help="Fail unless PUSH_NOTIFICATIONS_ENABLED is true.",
        )

    def handle(self, *args, **options):
        failures = []
        enabled = bool(getattr(settings, "PUSH_NOTIFICATIONS_ENABLED", False))

        if not enabled:
            self.stdout.write("push: disabled")
            if options["require_enabled"]:
                failures.append("PUSH_NOTIFICATIONS_ENABLED is false")
        else:
            configuration_errors = get_push_configuration_errors()
            if configuration_errors:
                failures.extend(f"push: {error}" for error in configuration_errors)
                self.stdout.write(self.style.ERROR("push: configuration invalid"))
            else:
                self.stdout.write(self.style.SUCCESS("push: Firebase configuration ready"))

        if failures:
            raise CommandError("Push notification readiness failed: " + "; ".join(failures))

        self.stdout.write(self.style.SUCCESS("Push notification readiness checks passed."))
