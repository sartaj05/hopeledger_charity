from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from ...models import Donation, SettlementTransfer
from ...settlement import SettlementExecutionError, execute_charity_settlement


class Command(BaseCommand):
    help = "Retry failed charity settlement transfers whose backoff has elapsed."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=50)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        limit = options["limit"]
        if not 1 <= limit <= 200:
            raise CommandError("--limit must be between 1 and 200.")

        donations = Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS,
            settlement_transfer__status=SettlementTransfer.Status.FAILED,
            settlement_transfer__next_retry_at__lte=timezone.now(),
        ).select_related("transaction", "charity", "campaign__charity").order_by(
            "settlement_transfer__next_retry_at",
            "created_at",
        )[:limit]

        scanned = retried = failed = 0
        for donation in donations:
            scanned += 1
            if options["dry_run"]:
                continue
            try:
                execute_charity_settlement(donation=donation)
                retried += 1
            except SettlementExecutionError:
                failed += 1

        mode = "dry-run" if options["dry_run"] else "applied"
        self.stdout.write(
            self.style.SUCCESS(
                "Failed settlement retry run complete: "
                f"mode={mode} scanned={scanned} retried={retried} failed={failed}"
            )
        )
