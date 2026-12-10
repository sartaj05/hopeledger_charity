import json

from django.core.management.base import BaseCommand

from apps.accounts.retention import run_retention_cleanup


class Command(BaseCommand):
    help = "Report or execute DPDP retention cleanup while preserving legal records."

    def add_arguments(self, parser):
        parser.add_argument(
            "--execute",
            action="store_true",
            help="Delete eligible transient records. Without this flag the command is a dry run.",
        )
        parser.add_argument(
            "--retention-days",
            type=int,
            default=None,
            help="Override DATA_RETENTION_DAYS for this run.",
        )
        parser.add_argument(
            "--json",
            action="store_true",
            help="Print the report as JSON.",
        )

    def handle(self, *args, **options):
        report = run_retention_cleanup(
            retention_days=options.get("retention_days"),
            execute=options["execute"],
        )
        output = json.dumps(report, default=str, indent=2)
        if options["json"]:
            self.stdout.write(output)
            return

        mode = "executed" if options["execute"] else "dry run"
        self.stdout.write(self.style.SUCCESS(f"DPDP retention {mode} complete."))
        self.stdout.write(output)
