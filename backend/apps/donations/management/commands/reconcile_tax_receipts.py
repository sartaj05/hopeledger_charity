import json

from django.core.management.base import BaseCommand
from django.db.models import Count, Q

from apps.donations.models import Donation


class Command(BaseCommand):
    help = "Report tax-receipt issuance and delivery discrepancies."

    def add_arguments(self, parser):
        parser.add_argument(
            "--format",
            choices=("text", "json"),
            default="text",
            help="Choose human-readable or machine-readable output.",
        )

    def handle(self, *args, **options):
        issued = Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS,
            tax_receipt_number__isnull=False,
        )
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
        eligible = Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS,
        ).filter(eligible_filter)
        counts = issued.aggregate(
            issued=Count("id"),
            pending=Count(
                "id",
                filter=Q(
                    tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.PENDING
                ),
            ),
            sent=Count(
                "id",
                filter=Q(
                    tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.SENT
                ),
            ),
            failed=Count(
                "id",
                filter=Q(
                    tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.FAILED
                ),
            ),
            sent_without_timestamp=Count(
                "id",
                filter=Q(
                    tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.SENT,
                    tax_receipt_delivered_at__isnull=True,
                ),
            ),
        )
        report = {
            "eligible_successful_donations": eligible.count(),
            "issued": counts["issued"],
            "missing_receipt_number": eligible.filter(
                tax_receipt_number__isnull=True
            ).count(),
            "pending": counts["pending"],
            "sent": counts["sent"],
            "failed": counts["failed"],
            "sent_without_timestamp": counts["sent_without_timestamp"],
        }
        if options["format"] == "json":
            self.stdout.write(json.dumps(report, sort_keys=True))
            return
        self.stdout.write(
            self.style.SUCCESS(
                "Tax receipt reconciliation: "
                + " ".join(f"{key}={value}" for key, value in report.items())
            )
        )
