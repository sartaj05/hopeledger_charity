from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from apps.donations.models import Donation
from apps.donations.services import issue_tax_receipt_if_eligible
from apps.donations.tax_compliance import financial_year_for


class Command(BaseCommand):
    help = "Issue missing 80G receipts for eligible successful donations."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Maximum number of missing receipts to inspect in this run.",
        )
        parser.add_argument(
            "--financial-year",
            default="",
            help="Only process donations in a financial year such as 2026-27.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report eligible donations without creating receipt numbers.",
        )

    def handle(self, *args, **options):
        limit = max(1, min(options["limit"], 1000))
        financial_year = str(options["financial_year"] or "").strip()
        eligible_filter = (
            Q(
                charity__is_80g_eligible=True,
                charity__tax_approval_number__gt="",
            )
            | Q(
                campaign__charity__is_80g_eligible=True,
                campaign__charity__tax_approval_number__gt="",
            )
        )
        donations = (
            Donation.objects.filter(
                status=Donation.DonationStatus.SUCCESS,
                tax_receipt_number__isnull=True,
            )
            .filter(eligible_filter)
            .select_related("donor", "charity", "campaign__charity")
            .order_by("donated_at", "created_at")
        )

        inspected = issued = skipped = 0
        for donation in donations[:limit]:
            donation_date = donation.donated_at or donation.created_at or timezone.now()
            if financial_year and financial_year_for(donation_date) != financial_year:
                continue
            inspected += 1
            if options["dry_run"]:
                continue
            if issue_tax_receipt_if_eligible(donation):
                issued += 1
            else:
                skipped += 1

        mode = "dry-run" if options["dry_run"] else "applied"
        self.stdout.write(
            self.style.SUCCESS(
                "Tax receipt backfill complete: "
                f"mode={mode} inspected={inspected} issued={issued} skipped={skipped}"
            )
        )
