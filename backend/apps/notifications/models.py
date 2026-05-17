from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel


class Notification(TimeStampedModel):
    class NotificationType(models.TextChoices):
        GENERAL = "GENERAL", "General"

        CHARITY_ACCOUNT_APPROVED = "CHARITY_ACCOUNT_APPROVED", "Charity Account Approved"
        CHARITY_ACCOUNT_REJECTED = "CHARITY_ACCOUNT_REJECTED", "Charity Account Rejected"
        CHARITY_PROFILE_APPROVED = "CHARITY_PROFILE_APPROVED", "Charity Profile Approved"
        CHARITY_PROFILE_REJECTED = "CHARITY_PROFILE_REJECTED", "Charity Profile Rejected"

        CAMPAIGN_APPROVED = "CAMPAIGN_APPROVED", "Campaign Approved"
        CAMPAIGN_REJECTED = "CAMPAIGN_REJECTED", "Campaign Rejected"

        HELP_REQUEST_APPROVED = "HELP_REQUEST_APPROVED", "Help Request Approved"
        HELP_REQUEST_REJECTED = "HELP_REQUEST_REJECTED", "Help Request Rejected"

        DONATION_RECEIVED = "DONATION_RECEIVED", "Donation Received"
        DONATION_SUCCESSFUL = "DONATION_SUCCESSFUL", "Donation Successful"

        FRAUD_ALERT_CREATED = "FRAUD_ALERT_CREATED", "Fraud Alert Created"
        SYSTEM_ALERT = "SYSTEM_ALERT", "System Alert"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )

    notification_type = models.CharField(
        max_length=80,
        choices=NotificationType.choices,
        default=NotificationType.GENERAL,
        db_index=True,
    )

    title = models.CharField(max_length=255)
    message = models.TextField()

    target_model = models.CharField(max_length=120, blank=True, default="")
    target_id = models.CharField(max_length=120, blank=True, default="")
    target_url = models.CharField(max_length=255, blank=True, default="")

    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read"]),
            models.Index(fields=["notification_type", "created_at"]),
        ]

    def __str__(self):
        return f"{self.title} -> {self.recipient.email}"

    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=["is_read", "read_at", "updated_at"])