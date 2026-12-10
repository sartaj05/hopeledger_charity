from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel


class SupportTicket(TimeStampedModel):
    class Category(models.TextChoices):
        PAYMENT = "PAYMENT", "Payment"
        FRAUD = "FRAUD", "Fraud or Safety"
        ACCOUNT = "ACCOUNT", "Account"
        DOCUMENT = "DOCUMENT", "Document Verification"
        CHARITY = "CHARITY", "Charity"
        HELP_REQUEST = "HELP_REQUEST", "Help Request"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        RESOLVED = "RESOLVED", "Resolved"
        CLOSED = "CLOSED", "Closed"
        REJECTED = "REJECTED", "Rejected"

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"

    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="support_tickets",
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="assigned_support_tickets",
        null=True,
        blank=True,
    )
    category = models.CharField(max_length=30, choices=Category.choices)
    subject = models.CharField(max_length=200)
    description = models.TextField(max_length=5000)
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    resolution_note = models.TextField(blank=True, default="")
    resolved_at = models.DateTimeField(null=True, blank=True)
    sla_due_at = models.DateTimeField(null=True, blank=True, db_index=True)
    first_response_at = models.DateTimeField(null=True, blank=True)
    escalated_at = models.DateTimeField(null=True, blank=True, db_index=True)
    escalation_level = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "priority", "created_at"]),
            models.Index(fields=["requester", "status"]),
            models.Index(fields=["assigned_to", "status"]),
            models.Index(fields=["status", "sla_due_at"]),
        ]

    def __str__(self):
        return f"#{self.id} {self.subject}"

    @classmethod
    def sla_hours_for_priority(cls, priority):
        configured = {
            cls.Priority.LOW: getattr(settings, "GRIEVANCE_SLA_HOURS_LOW", 72),
            cls.Priority.MEDIUM: getattr(settings, "GRIEVANCE_SLA_HOURS_MEDIUM", 48),
            cls.Priority.HIGH: getattr(settings, "GRIEVANCE_SLA_HOURS_HIGH", 24),
        }
        return configured.get(priority, configured[cls.Priority.MEDIUM])

    def calculate_sla_due_at(self, *, base=None):
        base = base or self.created_at or timezone.now()
        return base + timedelta(hours=self.sla_hours_for_priority(self.priority))

    @property
    def sla_status(self):
        if self.status in {self.Status.RESOLVED, self.Status.CLOSED, self.Status.REJECTED}:
            return "RESOLVED"
        if self.escalated_at:
            return "ESCALATED"
        if self.sla_due_at and self.sla_due_at <= timezone.now():
            return "BREACHED"
        return "ON_TRACK"

    def save(self, *args, **kwargs):
        if not self.sla_due_at:
            self.sla_due_at = self.calculate_sla_due_at()
        if (
            self.status in {self.Status.RESOLVED, self.Status.CLOSED}
            and not self.resolved_at
        ):
            self.resolved_at = timezone.now()
        super().save(*args, **kwargs)


class SupportTicketMessage(TimeStampedModel):
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="support_ticket_messages")
    body = models.TextField()

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Reply on ticket #{self.ticket_id}"
