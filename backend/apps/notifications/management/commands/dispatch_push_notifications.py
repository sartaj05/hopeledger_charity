from django.core.management.base import BaseCommand

from apps.notifications.push import dispatch_pending_push_deliveries


class Command(BaseCommand):
    help = "Dispatch queued push notification deliveries and retry transient failures."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Maximum number of deliveries to process in this run.",
        )

    def handle(self, *args, **options):
        result = dispatch_pending_push_deliveries(limit=max(1, options["limit"]))
        self.stdout.write(
            self.style.SUCCESS(
                "Push delivery run complete: "
                f"processed={result['processed']} "
                f"sent={result['sent']} "
                f"failed={result['failed']} "
                f"deactivated={result['deactivated']} "
                f"skipped={result['skipped']}"
            )
        )
