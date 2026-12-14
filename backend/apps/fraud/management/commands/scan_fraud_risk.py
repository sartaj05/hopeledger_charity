from django.core.management.base import BaseCommand, CommandError

from apps.fraud.services import scan_risk_activity


class Command(BaseCommand):
    help = "Scan recent donations and refunds for automated fraud-risk signals."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Maximum number of donations and refunds to inspect.",
        )
        parser.add_argument(
            "--lookback-hours",
            type=int,
            default=24,
            help="Only inspect activity from this many hours back (1-720).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report candidates without creating fraud alerts.",
        )

    def handle(self, *args, **options):
        limit = options["limit"]
        lookback_hours = options["lookback_hours"]
        if not 1 <= limit <= 500:
            raise CommandError("--limit must be between 1 and 500.")
        if not 1 <= lookback_hours <= 720:
            raise CommandError("--lookback-hours must be between 1 and 720.")

        report = scan_risk_activity(
            limit=limit,
            lookback_hours=lookback_hours,
            dry_run=options["dry_run"],
        )
        mode = "dry-run" if options["dry_run"] else "applied"
        self.stdout.write(
            self.style.SUCCESS(
                "Fraud risk scan complete: "
                f"mode={mode} donations={report['donations_scanned']} "
                f"refunds={report['refunds_scanned']} "
                f"created_alerts={report['created_alerts']}"
            )
        )
