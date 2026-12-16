import hashlib
import hmac
import json

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel


class LaunchReadinessEvidence(TimeStampedModel):
    class Environment(models.TextChoices):
        STAGING = "STAGING", "Staging"
        PRODUCTION = "PRODUCTION", "Production"

    class Status(models.TextChoices):
        READY = "READY", "Ready"
        NOT_READY = "NOT_READY", "Not ready"

    environment = models.CharField(max_length=20, choices=Environment.choices, db_index=True)
    status = models.CharField(max_length=20, choices=Status.choices, db_index=True)
    report = models.JSONField(default=dict)
    git_revision = models.CharField(max_length=80, blank=True, default="")
    report_digest = models.CharField(max_length=64, editable=False)
    signature = models.CharField(max_length=64, editable=False)
    captured_at = models.DateTimeField(default=timezone.now, db_index=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="launch_readiness_evidence",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["-captured_at", "-created_at"]
        indexes = [
            models.Index(fields=["environment", "captured_at"]),
            models.Index(fields=["status", "captured_at"]),
        ]

    def signed_payload(self):
        return json.dumps(
            {
                "captured_at": self.captured_at.isoformat(),
                "environment": self.environment,
                "git_revision": self.git_revision,
                "report": self.report,
                "status": self.status,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

    @classmethod
    def issue(cls, *, environment, status, report, git_revision="", recorded_by=None):
        evidence = cls(
            environment=environment,
            status=status,
            report=report,
            git_revision=git_revision,
            recorded_by=recorded_by,
        )
        payload = evidence.signed_payload()
        evidence.report_digest = hashlib.sha256(payload).hexdigest()
        evidence.signature = hmac.new(
            str(settings.READINESS_SIGNING_KEY).encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()
        evidence.save(force_insert=True)
        return evidence

    def has_valid_signature(self):
        payload = self.signed_payload()
        expected_digest = hashlib.sha256(payload).hexdigest()
        expected_signature = hmac.new(
            str(settings.READINESS_SIGNING_KEY).encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()
        return (
            hmac.compare_digest(self.report_digest, expected_digest)
            and hmac.compare_digest(self.signature, expected_signature)
        )


class DatabasePerformanceSample(TimeStampedModel):
    class Status(models.TextChoices):
        HEALTHY = "HEALTHY", "Healthy"
        DEGRADED = "DEGRADED", "Degraded"
        FAILED = "FAILED", "Failed"

    checked_at = models.DateTimeField(default=timezone.now, db_index=True)
    database_alias = models.CharField(max_length=80, default="default")
    latency_ms = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    query_count = models.PositiveIntegerField(default=0)
    slow_query_count = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.HEALTHY,
        db_index=True,
    )
    error_code = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        ordering = ["-checked_at", "-created_at"]
        indexes = [
            models.Index(fields=["database_alias", "checked_at"]),
            models.Index(fields=["status", "checked_at"]),
        ]

    def __str__(self):
        return f"{self.database_alias} database probe at {self.checked_at.isoformat()}"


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
