from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from django.utils import timezone

from apps.fraud.models import SettlementHold

from ...models import Donation, SettlementTransfer
from ...settlement import SettlementExecutionError, execute_charity_settlement


class Command(BaseCommand):
    help = "Execute guarded Razorpay charity settlement transfers."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=50)
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report eligible donations without calling Razorpay.",
        )

    def handle(self, *args, **options):
        limit = options["limit"]
        if not 1 <= limit <= 200:
            raise CommandError("--limit must be between 1 and 200.")

        donations = (
            Donation.objects.filter(
                status=Donation.DonationStatus.SUCCESS,
                donation_type__in=[
                    Donation.DonationType.CHARITY,
                    Donation.DonationType.CAMPAIGN,
                ],
            )
            .exclude(
                settlement_hold__status__in=[
                    SettlementHold.Status.ACTIVE,
                    SettlementHold.Status.CONFIRMED,
                ]
            )
            .filter(
                Q(settlement_transfer__isnull=True)
                | (
                    Q(settlement_transfer__status__in=[
                        SettlementTransfer.Status.PENDING,
                        SettlementTransfer.Status.FAILED,
                    ])
                    & (
                        Q(settlement_transfer__next_retry_at__isnull=True)
                        | Q(settlement_transfer__next_retry_at__lte=timezone.now())
                    )
                )
            )
            .select_related("transaction", "charity", "campaign__charity")
            .order_by("donated_at", "created_at")[:limit]
        )

        scanned = settled = failed = 0
        for donation in donations:
            scanned += 1
            if options["dry_run"]:
                continue
            try:
                execute_charity_settlement(donation=donation)
                settled += 1
            except SettlementExecutionError:
                failed += 1

        mode = "dry-run" if options["dry_run"] else "applied"
        self.stdout.write(
            self.style.SUCCESS(
                "Settlement transfer run complete: "
                f"mode={mode} scanned={scanned} settled={settled} failed={failed}"
            )
        )
