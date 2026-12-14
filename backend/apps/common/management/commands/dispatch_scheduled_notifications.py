from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Run the production push and donation-reminder dispatchers."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Maximum number of records each dispatcher can process.",
        )

    def handle(self, *args, **options):
        limit = max(1, options["limit"])
        call_command(
            "dispatch_push_notifications",
            limit=limit,
            stdout=self.stdout,
        )
        call_command(
            "dispatch_donation_reminders",
            limit=limit,
            stdout=self.stdout,
        )
        call_command(
            "backfill_tax_receipts",
            limit=limit,
            stdout=self.stdout,
        )
        call_command(
            "scan_fraud_risk",
            limit=limit,
            stdout=self.stdout,
        )
        call_command(
            "dispatch_tax_receipts",
            limit=limit,
            stdout=self.stdout,
        )
        self.stdout.write(
            self.style.SUCCESS("Scheduled notification dispatch complete.")
        )
