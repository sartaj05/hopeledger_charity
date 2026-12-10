from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel


class FraudAlert(TimeStampedModel):
    class AlertType(models.TextChoices):
        LARGE_DONATION = "LARGE_DONATION", "Large Donation"
        FREQUENT_DONATIONS = "FREQUENT_DONATIONS", "Frequent Donations"
        REPEATED_RECEIVER = "REPEATED_RECEIVER", "Repeated Receiver"
        ANONYMOUS_HIGH_VALUE = "ANONYMOUS_HIGH_VALUE", "Anonymous High Value"
        BLOCKED_USER_ACTIVITY = "BLOCKED_USER_ACTIVITY", "Blocked User Activity"
        DUPLICATE_DONATION = "DUPLICATE_DONATION", "Duplicate Donation"
        UNUSUAL_REFUND = "UNUSUAL_REFUND", "Unusual Refund"
        FOREIGN_SOURCE_ANOMALY = "FOREIGN_SOURCE_ANOMALY", "Foreign Source Anomaly"
        UNVERIFIED_ACCOUNT_ACTIVITY = "UNVERIFIED_ACCOUNT_ACTIVITY", "Unverified Account Activity"

    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        REVIEWED = "REVIEWED", "Reviewed"
        RESOLVED = "RESOLVED", "Resolved"
        FALSE_POSITIVE = "FALSE_POSITIVE", "False Positive"

    alert_type = models.CharField(
        max_length=40,
        choices=AlertType.choices,
        db_index=True,
    )

    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.MEDIUM,
        db_index=True,
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="fraud_alerts",
        null=True,
        blank=True,
    )

    donation = models.ForeignKey(
        "donations.Donation",
        on_delete=models.SET_NULL,
        related_name="fraud_alerts",
        null=True,
        blank=True,
    )

    title = models.CharField(max_length=255)
    description = models.TextField()

    risk_score = models.PositiveIntegerField(
        default=50,
        help_text="Risk score from 0 to 100.",
    )

    metadata = models.JSONField(default=dict, blank=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reviewed_fraud_alerts",
        null=True,
        blank=True,
    )

    reviewed_at = models.DateTimeField(null=True, blank=True)

    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="resolved_fraud_alerts",
        null=True,
        blank=True,
    )

    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_note = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "severity"]),
            models.Index(fields=["alert_type", "created_at"]),
        ]

    def __str__(self):
        return f"{self.alert_type} - {self.severity} - {self.status}"

    @property
    def risk_band(self):
        if self.risk_score >= 80:
            return "CRITICAL"
        if self.risk_score >= 60:
            return "HIGH"
        if self.risk_score >= 30:
            return "MEDIUM"
        return "LOW"

    def mark_reviewed(self, reviewed_by):
        self.status = self.Status.REVIEWED
        self.reviewed_by = reviewed_by
        self.reviewed_at = timezone.now()
        self.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "updated_at",
            ]
        )

    def resolve(self, resolved_by, note="", false_positive=False):
        self.status = (
            self.Status.FALSE_POSITIVE if false_positive else self.Status.RESOLVED
        )
        self.resolved_by = resolved_by
        self.resolved_at = timezone.now()
        self.resolution_note = note
        self.save(
            update_fields=[
                "status",
                "resolved_by",
                "resolved_at",
                "resolution_note",
                "updated_at",
            ]
        )
