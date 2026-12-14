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
        CAMPAIGN_IMPACT_UPDATE = "CAMPAIGN_IMPACT_UPDATE", "Campaign Impact Update"

        HELP_REQUEST_APPROVED = "HELP_REQUEST_APPROVED", "Help Request Approved"
        HELP_REQUEST_REJECTED = "HELP_REQUEST_REJECTED", "Help Request Rejected"

        DONATION_RECEIVED = "DONATION_RECEIVED", "Donation Received"
        DONATION_SUCCESSFUL = "DONATION_SUCCESSFUL", "Donation Successful"
        PAYMENT_FAILED = "PAYMENT_FAILED", "Payment Failed"
        DONATION_REMINDER = "DONATION_REMINDER", "Donation Reminder"
        RECEIPT_ISSUED = "RECEIPT_ISSUED", "Receipt Issued"
        RECEIPT_DELIVERY_FAILED = "RECEIPT_DELIVERY_FAILED", "Receipt Delivery Failed"

        REFUND_REQUESTED = "REFUND_REQUESTED", "Refund Requested"
        REFUND_APPROVED = "REFUND_APPROVED", "Refund Approved"
        REFUND_REJECTED = "REFUND_REJECTED", "Refund Rejected"
        REFUND_COMPLETED = "REFUND_COMPLETED", "Refund Completed"

        PRIVACY_REQUEST_UPDATED = "PRIVACY_REQUEST_UPDATED", "Privacy Request Updated"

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


class NotificationTemplate(TimeStampedModel):
    notification_type = models.CharField(
        max_length=80,
        choices=Notification.NotificationType.choices,
        unique=True,
    )
    title_template = models.CharField(max_length=255)
    message_template = models.TextField(max_length=2000)
    is_active = models.BooleanField(default=True, db_index=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="updated_notification_templates",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["notification_type"]

    def __str__(self):
        return f"{self.notification_type} notification template"


class NotificationChannelPreference(TimeStampedModel):
    """Per-user channel and fallback priority for a notification type."""

    class Channel(models.TextChoices):
        IN_APP = "IN_APP", "In-app"
        PUSH = "PUSH", "Push"
        EMAIL = "EMAIL", "Email"
        SMS = "SMS", "SMS"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_channel_preferences",
    )
    notification_type = models.CharField(
        max_length=80,
        choices=Notification.NotificationType.choices,
    )
    channel = models.CharField(max_length=20, choices=Channel.choices)
    enabled = models.BooleanField(default=True)
    priority = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["notification_type", "priority", "channel"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "notification_type", "channel"],
                name="unique_user_notification_channel",
            )
        ]
        indexes = [
            models.Index(fields=["user", "notification_type", "enabled"]),
        ]

    def __str__(self):
        return f"{self.user.email}: {self.notification_type}/{self.channel}"


class PushDevice(TimeStampedModel):
    class Platform(models.TextChoices):
        ANDROID = "ANDROID", "Android"
        IOS = "IOS", "iOS"
        WEB = "WEB", "Web"
        UNKNOWN = "UNKNOWN", "Unknown"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="push_devices",
    )
    token = models.CharField(max_length=2048, unique=True)
    platform = models.CharField(
        max_length=20,
        choices=Platform.choices,
        default=Platform.UNKNOWN,
    )
    app_version = models.CharField(max_length=40, blank=True, default="")
    locale = models.CharField(max_length=20, blank=True, default="")
    is_active = models.BooleanField(default=True, db_index=True)
    last_seen_at = models.DateTimeField(default=timezone.now)
    last_error = models.CharField(max_length=1024, blank=True, default="")

    class Meta:
        ordering = ["-last_seen_at"]
        indexes = [
            models.Index(fields=["user", "is_active"]),
            models.Index(fields=["platform", "is_active"]),
        ]

    def __str__(self):
        return f"{self.platform} push device for {self.user.email}"


class PushDelivery(TimeStampedModel):
    class Status(models.TextChoices):
        QUEUED = "QUEUED", "Queued"
        SENT = "SENT", "Sent"
        FAILED = "FAILED", "Failed"
        DEACTIVATED = "DEACTIVATED", "Device Deactivated"
        SKIPPED = "SKIPPED", "Skipped"

    notification = models.ForeignKey(
        Notification,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="push_deliveries",
    )
    device = models.ForeignKey(
        PushDevice,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="push_deliveries",
    )
    token_snapshot = models.CharField(max_length=2048)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.QUEUED,
        db_index=True,
    )
    attempt_count = models.PositiveSmallIntegerField(default=0)
    next_attempt_at = models.DateTimeField(
        default=timezone.now,
        null=True,
        blank=True,
        db_index=True,
    )
    provider_message_id = models.CharField(max_length=255, blank=True, default="")
    last_error = models.CharField(max_length=1024, blank=True, default="")
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["notification", "device"],
                name="unique_push_delivery_per_device",
            ),
        ]
        indexes = [
            models.Index(fields=["status", "next_attempt_at"]),
        ]

    def __str__(self):
        return f"Push delivery {self.id} ({self.status})"
