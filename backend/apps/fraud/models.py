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


class FraudRule(TimeStampedModel):
    """A database-backed fraud rule that can be tuned without a deploy."""

    rule_code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")
    alert_type = models.CharField(
        max_length=40,
        choices=FraudAlert.AlertType.choices,
    )
    enabled = models.BooleanField(default=True, db_index=True)
    amount_threshold = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    count_threshold = models.PositiveIntegerField(null=True, blank=True)
    lookback_hours = models.PositiveIntegerField(default=24)
    lookback_minutes = models.PositiveIntegerField(default=10)
    severity = models.CharField(
        max_length=20,
        choices=FraudAlert.Severity.choices,
        default=FraudAlert.Severity.MEDIUM,
    )
    risk_score = models.PositiveSmallIntegerField(default=50)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="updated_fraud_rules",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["rule_code"]
        indexes = [
            models.Index(fields=["enabled", "alert_type"]),
        ]

    def __str__(self):
        return self.name


class FraudCaseNote(TimeStampedModel):
    alert = models.ForeignKey(
        FraudAlert,
        on_delete=models.CASCADE,
        related_name="case_notes",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="fraud_case_notes",
        null=True,
    )
    note = models.TextField()
    is_internal = models.BooleanField(default=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["alert", "created_at"]),
        ]

    def __str__(self):
        return f"Case note for fraud alert #{self.alert_id}"


class FraudAppeal(TimeStampedModel):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        UPHELD = "UPHELD", "Upheld"
        DISMISSED = "DISMISSED", "Dismissed"

    alert = models.ForeignKey(
        FraudAlert,
        on_delete=models.CASCADE,
        related_name="appeals",
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="fraud_appeals",
        null=True,
    )
    reason = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reviewed_fraud_appeals",
        null=True,
        blank=True,
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    response = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["alert", "status", "created_at"]),
        ]

    def __str__(self):
        return f"Appeal for fraud alert #{self.alert_id}"


class FraudRiskProfile(TimeStampedModel):
    """The current explainable composite risk state for a donor."""

    class Status(models.TextChoices):
        CLEAR = "CLEAR", "Clear"
        MONITOR = "MONITOR", "Monitor"
        REVIEW = "REVIEW", "Review required"
        HOLD = "HOLD", "Settlement hold"

    donor = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="fraud_risk_profile",
    )
    risk_score = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CLEAR,
        db_index=True,
    )
    active_signal_count = models.PositiveIntegerField(default=0)
    signal_summary = models.JSONField(default=list, blank=True)
    last_scanned_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-risk_score", "-updated_at"]
        indexes = [
            models.Index(fields=["status", "risk_score"]),
            models.Index(fields=["last_scanned_at"]),
        ]

    @property
    def risk_band(self):
        if self.risk_score >= 80:
            return "CRITICAL"
        if self.risk_score >= 60:
            return "HIGH"
        if self.risk_score >= 30:
            return "MEDIUM"
        return "LOW"

    def __str__(self):
        return f"Risk profile for {self.donor_id}: {self.risk_score}"


class SettlementHold(TimeStampedModel):
    """A durable reviewer-controlled block on charity settlement."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        RELEASED = "RELEASED", "Released"
        CONFIRMED = "CONFIRMED", "Confirmed hold"

    donation = models.OneToOneField(
        "donations.Donation",
        on_delete=models.PROTECT,
        related_name="settlement_hold",
    )
    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="settlement_holds",
        null=True,
        blank=True,
    )
    risk_profile = models.ForeignKey(
        FraudRiskProfile,
        on_delete=models.SET_NULL,
        related_name="settlement_holds",
        null=True,
        blank=True,
    )
    risk_score = models.PositiveSmallIntegerField(default=0)
    reason = models.TextField()
    signals = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reviewed_settlement_holds",
        null=True,
        blank=True,
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "risk_score"]),
            models.Index(fields=["donor", "status"]),
        ]

    @property
    def is_blocking_settlement(self):
        return self.status in {self.Status.ACTIVE, self.Status.CONFIRMED}

    def __str__(self):
        return f"Settlement hold for donation {self.donation_id}: {self.status}"


class SettlementHoldAppeal(TimeStampedModel):
    """A donor-submitted request to review a settlement hold."""

    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        UPHELD = "UPHELD", "Upheld"
        DISMISSED = "DISMISSED", "Dismissed"

    hold = models.ForeignKey(
        SettlementHold,
        on_delete=models.CASCADE,
        related_name="appeals",
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="settlement_hold_appeals",
        null=True,
    )
    reason = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reviewed_settlement_hold_appeals",
        null=True,
        blank=True,
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    response = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["hold", "status", "created_at"]),
            models.Index(fields=["submitted_by", "status"]),
        ]

    def __str__(self):
        return f"Appeal for settlement hold #{self.hold_id}"
