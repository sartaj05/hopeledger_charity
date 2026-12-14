from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel


class Incident(TimeStampedModel):
    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        ACKNOWLEDGED = "ACKNOWLEDGED", "Acknowledged"
        RESOLVED = "RESOLVED", "Resolved"

    incident_key = models.CharField(max_length=120, unique=True)
    title = models.CharField(max_length=255)
    summary = models.TextField()
    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.MEDIUM,
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    runbook_url = models.URLField(blank=True, default="")
    runbook_steps = models.JSONField(default=list, blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="owned_incidents",
        null=True,
        blank=True,
    )
    detected_at = models.DateTimeField(default=timezone.now, db_index=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_note = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-detected_at", "-created_at"]
        indexes = [
            models.Index(fields=["status", "severity", "detected_at"]),
            models.Index(fields=["owner", "status"]),
        ]

    def save(self, *args, **kwargs):
        now = timezone.now()
        if self.status == self.Status.ACKNOWLEDGED and not self.acknowledged_at:
            self.acknowledged_at = now
        if self.status == self.Status.RESOLVED and not self.resolved_at:
            self.resolved_at = now
        if self.status != self.Status.RESOLVED:
            self.resolved_at = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.incident_key}: {self.title}"


class IncidentEscalation(TimeStampedModel):
    class Channel(models.TextChoices):
        INTERNAL = "INTERNAL", "Internal queue"
        WEBHOOK = "WEBHOOK", "Alert webhook"
        EMAIL = "EMAIL", "Email"
        PHONE = "PHONE", "Phone"

    incident = models.ForeignKey(
        Incident,
        on_delete=models.CASCADE,
        related_name="escalations",
    )
    level = models.PositiveSmallIntegerField(default=1)
    channel = models.CharField(
        max_length=20,
        choices=Channel.choices,
        default=Channel.INTERNAL,
    )
    target = models.CharField(max_length=255)
    note = models.TextField(blank=True, default="")
    escalated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="incident_escalations",
        null=True,
        blank=True,
    )
    escalated_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-escalated_at", "-created_at"]
        indexes = [
            models.Index(fields=["incident", "level", "escalated_at"]),
        ]

    def __str__(self):
        return f"Escalation {self.level} for {self.incident.incident_key}"
