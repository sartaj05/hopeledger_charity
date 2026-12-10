from django.conf import settings
from django.core.mail import EmailMessage
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from datetime import timedelta

from apps.donations.models import Donation
from apps.donations.receipt_pdf import build_tax_receipt_pdf
from apps.notifications.models import Notification
from apps.notifications.services import create_notification


MAX_TAX_RECEIPT_ATTEMPTS = 5


class Command(BaseCommand):
    help = "Email pending 80G/tax receipt PDFs and retry transient failures."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Maximum number of tax receipts to process in this run.",
        )

    def handle(self, *args, **options):
        now = timezone.now()
        queryset = Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS,
            tax_receipt_number__isnull=False,
            tax_receipt_delivery_status__in=[
                Donation.TaxReceiptDeliveryStatus.PENDING,
                Donation.TaxReceiptDeliveryStatus.FAILED,
            ],
            tax_receipt_delivery_attempts__lt=MAX_TAX_RECEIPT_ATTEMPTS,
        ).filter(
            tax_receipt_delivery_next_attempt_at__isnull=True,
        ) | Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS,
            tax_receipt_number__isnull=False,
            tax_receipt_delivery_status__in=[
                Donation.TaxReceiptDeliveryStatus.PENDING,
                Donation.TaxReceiptDeliveryStatus.FAILED,
            ],
            tax_receipt_delivery_attempts__lt=MAX_TAX_RECEIPT_ATTEMPTS,
            tax_receipt_delivery_next_attempt_at__lte=now,
        )
        donation_ids = list(
            queryset.select_related("donor", "charity")
            .order_by("created_at")
            .values_list("id", flat=True)[: max(1, options["limit"])]
        )

        processed = 0
        sent = 0
        failed = 0
        skipped = 0
        for donation_id in donation_ids:
            with transaction.atomic():
                donation = (
                    Donation.objects.select_for_update(of=("self",))
                    .select_related("donor", "charity")
                    .get(pk=donation_id)
                )
                if donation.tax_receipt_delivery_status == Donation.TaxReceiptDeliveryStatus.SENT:
                    continue
                if not donation.donor.email:
                    skipped += 1
                    donation.tax_receipt_delivery_status = Donation.TaxReceiptDeliveryStatus.FAILED
                    donation.tax_receipt_delivery_error = "Donor email is missing."
                    donation.tax_receipt_delivery_next_attempt_at = None
                    donation.save(
                        update_fields=[
                            "tax_receipt_delivery_status",
                            "tax_receipt_delivery_error",
                            "tax_receipt_delivery_next_attempt_at",
                            "updated_at",
                        ]
                    )
                    create_notification(
                        recipient=donation.donor,
                        notification_type=Notification.NotificationType.RECEIPT_DELIVERY_FAILED,
                        title="Receipt delivery needs attention",
                        message=f"We could not deliver receipt {donation.tax_receipt_number}. Please update your email or contact support.",
                        target=donation,
                        target_url="/user/donations",
                        metadata={"donation_id": donation.id, "receipt_number": donation.tax_receipt_number},
                    )
                    continue

                donation.tax_receipt_delivery_attempts += 1
                try:
                    email = EmailMessage(
                        subject=f"Your HopeLedger 80G receipt {donation.tax_receipt_number}",
                        body=(
                            "Thank you for your donation. Your HopeLedger 80G/tax receipt "
                            "is attached as a PDF."
                        ),
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        to=[donation.donor.email],
                    )
                    email.attach(
                        f"hopeledger-80g-{donation.tax_receipt_number}.pdf",
                        build_tax_receipt_pdf(donation),
                        "application/pdf",
                    )
                    email.send(fail_silently=False)
                except Exception as error:
                    failed += 1
                    donation.tax_receipt_delivery_status = Donation.TaxReceiptDeliveryStatus.FAILED
                    donation.tax_receipt_delivery_error = str(error)[:2000]
                    donation.tax_receipt_delivery_next_attempt_at = (
                        now + timedelta(minutes=min(240, 5 * 2 ** (donation.tax_receipt_delivery_attempts - 1)))
                        if donation.tax_receipt_delivery_attempts < MAX_TAX_RECEIPT_ATTEMPTS
                        else None
                    )
                    if donation.tax_receipt_delivery_attempts >= MAX_TAX_RECEIPT_ATTEMPTS:
                        create_notification(
                            recipient=donation.donor,
                            notification_type=Notification.NotificationType.RECEIPT_DELIVERY_FAILED,
                            title="Receipt delivery failed",
                            message=f"We could not deliver receipt {donation.tax_receipt_number} after several attempts. You can download it from Donation History.",
                            target=donation,
                            target_url="/user/donations",
                            metadata={"donation_id": donation.id, "receipt_number": donation.tax_receipt_number},
                        )
                else:
                    sent += 1
                    donation.tax_receipt_delivery_status = Donation.TaxReceiptDeliveryStatus.SENT
                    donation.tax_receipt_delivered_at = now
                    donation.tax_receipt_delivery_next_attempt_at = None
                    donation.tax_receipt_delivery_error = ""

                if donation.tax_receipt_delivery_status == Donation.TaxReceiptDeliveryStatus.SENT:
                    create_notification(
                        recipient=donation.donor,
                        notification_type=Notification.NotificationType.RECEIPT_ISSUED,
                        title="Receipt delivered",
                        message=f"Receipt {donation.tax_receipt_number} was sent to your registered email.",
                        target=donation,
                        target_url="/user/donations",
                        metadata={"donation_id": donation.id, "receipt_number": donation.tax_receipt_number},
                    )

                donation.save(
                    update_fields=[
                        "tax_receipt_delivery_status",
                        "tax_receipt_delivery_attempts",
                        "tax_receipt_delivered_at",
                        "tax_receipt_delivery_next_attempt_at",
                        "tax_receipt_delivery_error",
                        "updated_at",
                    ]
                )
                processed += 1

        self.stdout.write(
            self.style.SUCCESS(
                "Tax receipt delivery run complete: "
                f"processed={processed} sent={sent} failed={failed} skipped={skipped}"
            )
        )
