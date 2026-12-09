from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.services import create_notification

from ...models import DonationReminderPreference


class Command(BaseCommand):
    help = "Create due donation reminders and advance their next scheduled date."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Maximum number of due donor reminders to process in this run.",
        )

    def handle(self, *args, **options):
        now = timezone.now()
        preference_ids = list(
            DonationReminderPreference.objects.filter(
                enabled=True,
                next_reminder_at__isnull=False,
                next_reminder_at__lte=now,
            )
            .order_by("next_reminder_at")
            .values_list("id", flat=True)[: max(1, options["limit"])]
        )

        processed = 0
        notified = 0
        emailed = 0

        for preference_id in preference_ids:
            with transaction.atomic():
                preference = (
                    DonationReminderPreference.objects.select_for_update()
                    .select_related("donor")
                    .get(pk=preference_id)
                )
                if (
                    not preference.enabled
                    or not preference.next_reminder_at
                    or preference.next_reminder_at > now
                ):
                    continue

                create_notification(
                    recipient=preference.donor,
                    notification_type=Notification.NotificationType.DONATION_REMINDER,
                    title="A giving reminder from HopeLedger",
                    message=(
                        "Your donation reminder is ready. Support a saved charity "
                        "or campaign when it feels right."
                    ),
                    target_url="/charities",
                    metadata={
                        "reminder_preference_id": preference.id,
                        "cadence": preference.cadence,
                    },
                    enqueue_push=preference.push_enabled,
                )
                notified += 1

                if preference.email_enabled:
                    send_mail(
                        subject="Your HopeLedger donation reminder",
                        message=(
                            "Your HopeLedger donation reminder is ready. "
                            "Visit the platform to support a saved charity or campaign."
                        ),
                        from_email=None,
                        recipient_list=[preference.donor.email],
                        fail_silently=True,
                    )
                    emailed += 1

                preference.last_reminded_at = now
                preference.next_reminder_at = preference.next_due_after(now)
                preference.save(
                    update_fields=[
                        "last_reminded_at",
                        "next_reminder_at",
                        "updated_at",
                    ]
                )
                processed += 1

        self.stdout.write(
            self.style.SUCCESS(
                "Donation reminder run complete: "
                f"processed={processed} notified={notified} emailed={emailed}"
            )
        )
