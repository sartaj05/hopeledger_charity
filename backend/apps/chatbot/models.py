from django.conf import settings
from django.db import models

from apps.business_support.models import SupportTicket
from apps.common.models import TimeStampedModel


class ChatbotKnowledgeEntry(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    intent = models.SlugField(max_length=80)
    version = models.CharField(max_length=40)
    trigger_keywords = models.JSONField(default=list)
    response_english = models.TextField(max_length=3000)
    response_hindi = models.TextField(max_length=3000, blank=True, default="")
    suggested_actions = models.JSONField(default=list)
    ticket_category = models.CharField(
        max_length=30,
        choices=SupportTicket.Category.choices,
        default=SupportTicket.Category.OTHER,
    )
    ticket_priority = models.CharField(
        max_length=20,
        choices=SupportTicket.Priority.choices,
        default=SupportTicket.Priority.MEDIUM,
    )
    requires_escalation = models.BooleanField(default=False)
    priority = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="published_chatbot_entries",
    )

    class Meta:
        ordering = ["-priority", "intent", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["intent", "version"],
                name="unique_chatbot_knowledge_version",
            ),
        ]
        indexes = [
            models.Index(fields=["intent", "status", "priority"]),
        ]

    def __str__(self):
        return f"{self.intent} v{self.version} ({self.status})"
