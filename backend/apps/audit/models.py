from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel


def default_review_due_at():
    return timezone.now() + timedelta(hours=48)


class AuditLog(TimeStampedModel):
    class ActionType(models.TextChoices):
        USER_BLOCKED = "USER_BLOCKED", "User Blocked"
        USER_UNBLOCKED = "USER_UNBLOCKED", "User Unblocked"

        CHARITY_ACCOUNT_APPROVED = "CHARITY_ACCOUNT_APPROVED", "Charity Account Approved"
        CHARITY_ACCOUNT_REJECTED = "CHARITY_ACCOUNT_REJECTED", "Charity Account Rejected"
        CHARITY_PROFILE_APPROVED = "CHARITY_PROFILE_APPROVED", "Charity Profile Approved"
        CHARITY_PROFILE_REJECTED = "CHARITY_PROFILE_REJECTED", "Charity Profile Rejected"

        CAMPAIGN_APPROVED = "CAMPAIGN_APPROVED", "Campaign Approved"
        CAMPAIGN_REJECTED = "CAMPAIGN_REJECTED", "Campaign Rejected"

        HELP_REQUEST_APPROVED = "HELP_REQUEST_APPROVED", "Help Request Approved"
        HELP_REQUEST_REJECTED = "HELP_REQUEST_REJECTED", "Help Request Rejected"

        FRAUD_ALERT_REVIEWED = "FRAUD_ALERT_REVIEWED", "Fraud Alert Reviewed"
        FRAUD_ALERT_RESOLVED = "FRAUD_ALERT_RESOLVED", "Fraud Alert Resolved"
        FRAUD_ALERT_FALSE_POSITIVE = "FRAUD_ALERT_FALSE_POSITIVE", "Fraud Alert False Positive"

        DONATION_VIEWED = "DONATION_VIEWED", "Donation Viewed"
        DONATION_CREATED = "DONATION_CREATED", "Donation Created"
        PAYMENT_ORDER_CREATED = "PAYMENT_ORDER_CREATED", "Payment Order Created"
        PAYMENT_VERIFIED = "PAYMENT_VERIFIED", "Payment Verified"
        PAYMENT_FAILED = "PAYMENT_FAILED", "Payment Failed"
        DONATION_REFUNDED = "DONATION_REFUNDED", "Donation Refunded"
        USER_REGISTERED = "USER_REGISTERED", "User Registered"
        PROFILE_UPDATED = "PROFILE_UPDATED", "Profile Updated"
        CHARITY_PROFILE_CREATED = "CHARITY_PROFILE_CREATED", "Charity Profile Created"
        CHARITY_PROFILE_UPDATED = "CHARITY_PROFILE_UPDATED", "Charity Profile Updated"
        HELP_REQUEST_CREATED = "HELP_REQUEST_CREATED", "Help Request Created"
        DOCUMENT_UPLOADED = "DOCUMENT_UPLOADED", "Document Uploaded"
        DOCUMENT_VERIFIED = "DOCUMENT_VERIFIED", "Document Verified"
        CAMPAIGN_CREATED = "CAMPAIGN_CREATED", "Campaign Created"
        NOTIFICATION_READ = "NOTIFICATION_READ", "Notification Read"
        NOTIFICATIONS_MARKED_READ = "NOTIFICATIONS_MARKED_READ", "Notifications Marked Read"
        NOTIFICATION_DELETED = "NOTIFICATION_DELETED", "Notification Deleted"
        LOGIN = "LOGIN", "Login"
        LOGIN_FAILED = "LOGIN_FAILED", "Login Failed"
        USER_LIST_VIEWED = "USER_LIST_VIEWED", "User List Viewed"
        USER_DETAIL_VIEWED = "USER_DETAIL_VIEWED", "User Detail Viewed"
        PROFILE_VIEWED = "PROFILE_VIEWED", "Profile Viewed"
        CHARITY_LIST_VIEWED = "CHARITY_LIST_VIEWED", "Charity List Viewed"
        CHARITY_DETAIL_VIEWED = "CHARITY_DETAIL_VIEWED", "Charity Detail Viewed"
        CAMPAIGN_LIST_VIEWED = "CAMPAIGN_LIST_VIEWED", "Campaign List Viewed"
        HELP_REQUEST_LIST_VIEWED = "HELP_REQUEST_LIST_VIEWED", "Help Request List Viewed"
        HELP_REQUEST_DETAIL_VIEWED = "HELP_REQUEST_DETAIL_VIEWED", "Help Request Detail Viewed"
        DOCUMENT_LIST_VIEWED = "DOCUMENT_LIST_VIEWED", "Document List Viewed"
        DONATION_LIST_VIEWED = "DONATION_LIST_VIEWED", "Donation List Viewed"
        DONATION_HISTORY_VIEWED = "DONATION_HISTORY_VIEWED", "Donation History Viewed"
        FRAUD_ALERT_LIST_VIEWED = "FRAUD_ALERT_LIST_VIEWED", "Fraud Alert List Viewed"
        FRAUD_ALERT_DETAIL_VIEWED = "FRAUD_ALERT_DETAIL_VIEWED", "Fraud Alert Detail Viewed"
        FRAUD_ALERT_CREATED = "FRAUD_ALERT_CREATED", "Fraud Alert Created"
        NOTIFICATION_LIST_VIEWED = "NOTIFICATION_LIST_VIEWED", "Notification List Viewed"
        NOTIFICATION_COUNT_VIEWED = "NOTIFICATION_COUNT_VIEWED", "Notification Count Viewed"
        DASHBOARD_VIEWED = "DASHBOARD_VIEWED", "Dashboard Viewed"
        ANALYTICS_VIEWED = "ANALYTICS_VIEWED", "Analytics Viewed"
        DEMO_DATA_SEEDED = "DEMO_DATA_SEEDED", "Demo Data Seeded"
        REGISTRATION_STATUS_VIEWED = "REGISTRATION_STATUS_VIEWED", "Registration Status Viewed"
        CHARITY_DASHBOARD_VIEWED = "CHARITY_DASHBOARD_VIEWED", "Charity Dashboard Viewed"
        DONATION_SUMMARY_VIEWED = "DONATION_SUMMARY_VIEWED", "Donation Summary Viewed"
        HELP_REQUEST_STATS_VIEWED = "HELP_REQUEST_STATS_VIEWED", "Help Request Stats Viewed"
        FRAUD_SUMMARY_VIEWED = "FRAUD_SUMMARY_VIEWED", "Fraud Summary Viewed"
        NOTIFICATION_DETAIL_VIEWED = "NOTIFICATION_DETAIL_VIEWED", "Notification Detail Viewed"
        NOTIFICATION_CREATED = "NOTIFICATION_CREATED", "Notification Created"
        TOKEN_REFRESHED = "TOKEN_REFRESHED", "Token Refreshed"
        TOKEN_REFRESH_FAILED = "TOKEN_REFRESH_FAILED", "Token Refresh Failed"
        REGISTRATION_FAILED = "REGISTRATION_FAILED", "Registration Failed"
        DONATION_VALIDATION_FAILED = "DONATION_VALIDATION_FAILED", "Donation Validation Failed"
        PAYMENT_VALIDATION_FAILED = "PAYMENT_VALIDATION_FAILED", "Payment Validation Failed"
        DOCUMENT_UPLOAD_FAILED = "DOCUMENT_UPLOAD_FAILED", "Document Upload Failed"
        PAYMENT_GATEWAY_FAILED = "PAYMENT_GATEWAY_FAILED", "Payment Gateway Failed"
        LOGOUT = "LOGOUT", "Logout"

        OTHER = "OTHER", "Other"

    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
        null=True,
        blank=True,
    )

    action_type = models.CharField(
        max_length=80,
        choices=ActionType.choices,
        db_index=True,
    )

    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.LOW,
        db_index=True,
    )

    target_model = models.CharField(max_length=120, blank=True, default="")
    target_id = models.CharField(max_length=120, blank=True, default="")
    target_display = models.CharField(max_length=255, blank=True, default="")

    message = models.TextField()

    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default="")

    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["action_type", "created_at"]),
            models.Index(fields=["severity", "created_at"]),
            models.Index(fields=["target_model", "target_id"]),
        ]

    def __str__(self):
        return f"{self.action_type} by {self.actor_email}"

    @property
    def actor_email(self):
        if self.actor:
            return self.actor.email
        return "System / Unknown"


class ReviewAssignment(TimeStampedModel):
    class TargetType(models.TextChoices):
        CHARITY = "CHARITY", "Charity"
        CAMPAIGN = "CAMPAIGN", "Campaign"
        HELP_REQUEST = "HELP_REQUEST", "Help request"

    class Status(models.TextChoices):
        QUEUED = "QUEUED", "Queued"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        COMPLETED = "COMPLETED", "Completed"

    target_type = models.CharField(max_length=30, choices=TargetType.choices)
    target_id = models.PositiveBigIntegerField()
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="review_assignments",
        null=True,
        blank=True,
    )
    assigned_at = models.DateTimeField(null=True, blank=True)
    due_at = models.DateTimeField(default=default_review_due_at, db_index=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.QUEUED,
        db_index=True,
    )
    priority = models.PositiveSmallIntegerField(default=0, db_index=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-priority", "due_at", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["target_type", "target_id"],
                name="unique_review_assignment_target",
            )
        ]
        indexes = [
            models.Index(fields=["target_type", "status", "due_at"]),
            models.Index(fields=["assigned_to", "status", "due_at"]),
        ]

    def __str__(self):
        return f"{self.target_type} #{self.target_id} review"

    @property
    def is_overdue(self):
        return self.status != self.Status.COMPLETED and self.due_at < timezone.now()


class AdminSavedFilter(TimeStampedModel):
    """A personal, bounded search preset for operational admin workspaces."""

    class Scope(models.TextChoices):
        AUDIT_LOGS = "AUDIT_LOGS", "Audit logs"
        REVIEW_QUEUE = "REVIEW_QUEUE", "Review queue"
        DONATIONS = "DONATIONS", "Donations"
        FRAUD_ALERTS = "FRAUD_ALERTS", "Fraud alerts"
        RECEIPTS = "RECEIPTS", "Receipt delivery"
        CHARITIES = "CHARITIES", "Charities"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="admin_saved_filters",
    )
    name = models.CharField(max_length=100)
    scope = models.CharField(max_length=30, choices=Scope.choices, db_index=True)
    filters = models.JSONField(default=dict)

    class Meta:
        ordering = ["scope", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "scope", "name"],
                name="unique_admin_saved_filter_name",
            )
        ]
        indexes = [
            models.Index(fields=["owner", "scope", "created_at"]),
        ]

    def __str__(self):
        return f"{self.owner.email}: {self.scope}/{self.name}"
