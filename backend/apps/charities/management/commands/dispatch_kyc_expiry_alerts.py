from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.charities.kyc import build_charity_kyc_status
from apps.charities.models import CharityOrganization
from apps.notifications.models import Notification
from apps.notifications.services import create_notification


class Command(BaseCommand):
    help = "Notify charities and operators about missing or expiring KYC records."

    def handle(self, *args, **options):
        since = timezone.now() - timedelta(days=7)
        notified = 0
        for charity in CharityOrganization.objects.filter(is_blocked=False).select_related("user"):
            report = build_charity_kyc_status(charity)
            alerts = report["alerts"]
            if not alerts:
                continue
            alert_keys = [alert["key"] for alert in alerts]
            already_sent = Notification.objects.filter(
                recipient=charity.user,
                notification_type=Notification.NotificationType.SYSTEM_ALERT,
                created_at__gte=since,
                metadata__charity_id=charity.id,
                metadata__alert_keys__contains=alert_keys,
            ).exists()
            if already_sent:
                continue
            create_notification(
                recipient=charity.user,
                notification_type=Notification.NotificationType.SYSTEM_ALERT,
                title="Charity KYC action required",
                message="Update missing or expiring PAN, registration, 80G, or FCRA records before they affect eligibility.",
                target=charity,
                target_url="/charity/kyc-alerts",
                metadata={"charity_id": charity.id, "alert_keys": alert_keys},
            )
            notified += 1
        self.stdout.write(self.style.SUCCESS(f"KYC expiry alert run complete: notified={notified}"))
