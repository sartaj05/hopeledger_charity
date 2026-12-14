import json

from django.core.management.base import BaseCommand

from apps.donations.anomalies import scan_payment_reconciliation_alerts


class Command(BaseCommand):
    help = "Scan stored gateway evidence and persist payment reconciliation alerts."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=200)
        parser.add_argument("--format", choices=("text", "json"), default="text")

    def handle(self, *args, **options):
        report = scan_payment_reconciliation_alerts(limit=options["limit"])
        if options["format"] == "json":
            self.stdout.write(json.dumps(report, sort_keys=True))
            return
        self.stdout.write(
            self.style.SUCCESS(
                "Payment reconciliation scan complete: "
                f"scanned={report['scanned_records']} "
                f"created={report['created']} "
                f"reopened={report['reopened']} "
                f"open={report['open']} "
                f"critical_open={report['critical_open']}"
            )
        )
