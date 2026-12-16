import uuid
from datetime import datetime

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.charities.models import CharityCampaign, CharityOrganization
from apps.common.models import TimeStampedModel
from apps.help_requests.models import HelpRequest


class Donation(TimeStampedModel):
    class DonationType(models.TextChoices):
        HELP_REQUEST = "HELP_REQUEST", "Help Request"
        CHARITY = "CHARITY", "Charity"
        CAMPAIGN = "CAMPAIGN", "Campaign"

    class SourceClassification(models.TextChoices):
        DOMESTIC = "DOMESTIC", "Domestic"
        FOREIGN = "FOREIGN", "Foreign source"
        UNKNOWN = "UNKNOWN", "Unknown source"

    class DonationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SUCCESS = "SUCCESS", "Success"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"
        REFUNDED = "REFUNDED", "Refunded"

    class TaxReceiptDeliveryStatus(models.TextChoices):
        NOT_APPLICABLE = "NOT_APPLICABLE", "Not applicable"
        PENDING = "PENDING", "Pending delivery"
        SENT = "SENT", "Sent"
        FAILED = "FAILED", "Failed"

    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="donations_made",
    )

    donation_type = models.CharField(
        max_length=30,
        choices=DonationType.choices,
    )

    help_request = models.ForeignKey(
        HelpRequest,
        on_delete=models.SET_NULL,
        related_name="donations",
        blank=True,
        null=True,
    )

    charity = models.ForeignKey(
        CharityOrganization,
        on_delete=models.SET_NULL,
        related_name="donations",
        blank=True,
        null=True,
    )

    campaign = models.ForeignKey(
        CharityCampaign,
        on_delete=models.SET_NULL,
        related_name="donations",
        blank=True,
        null=True,
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    message = models.TextField(blank=True, null=True)
    donor_pan_number = models.CharField(max_length=10, blank=True, null=True)
    donor_country_code = models.CharField(max_length=2, default="IN")
    donor_source_classification = models.CharField(
        max_length=10,
        choices=SourceClassification.choices,
        default=SourceClassification.DOMESTIC,
        db_index=True,
    )
    tax_receipt_number = models.CharField(max_length=80, unique=True, blank=True, null=True)
    tax_receipt_issued_at = models.DateTimeField(blank=True, null=True)
    tax_receipt_delivery_status = models.CharField(
        max_length=20,
        choices=TaxReceiptDeliveryStatus.choices,
        default=TaxReceiptDeliveryStatus.NOT_APPLICABLE,
        db_index=True,
    )
    tax_receipt_delivery_attempts = models.PositiveSmallIntegerField(default=0)
    tax_receipt_delivery_next_attempt_at = models.DateTimeField(
        blank=True,
        null=True,
        db_index=True,
    )
    tax_receipt_delivered_at = models.DateTimeField(blank=True, null=True)
    tax_receipt_delivery_error = models.TextField(blank=True, default="")

    transaction_id = models.CharField(
        max_length=100,
        unique=True,
        editable=False,
    )

    checkout_idempotency_key_hash = models.CharField(
        max_length=64,
        blank=True,
        default="",
        editable=False,
    )
    checkout_request_fingerprint = models.CharField(
        max_length=64,
        blank=True,
        default="",
        editable=False,
    )

    status = models.CharField(
        max_length=20,
        choices=DonationStatus.choices,
        default=DonationStatus.PENDING,
    )

    donated_at = models.DateTimeField(blank=True, null=True)
    refunded_at = models.DateTimeField(blank=True, null=True)

    recurring_donation = models.ForeignKey(
        "RecurringDonation",
        on_delete=models.SET_NULL,
        related_name="installment_donations",
        blank=True,
        null=True,
    )

    is_anonymous = models.BooleanField(default=False)
    is_public = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Donation"
        verbose_name_plural = "Donations"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["donor", "created_at"]),
            models.Index(fields=["charity", "created_at"]),
            models.Index(fields=["campaign", "created_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["donor", "checkout_idempotency_key_hash"],
                condition=models.Q(checkout_idempotency_key_hash__gt=""),
                name="unique_donor_checkout_idempotency_key",
            ),
        ]

    def __str__(self):
        return f"{self.transaction_id} - {self.amount}"

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = f"DON-{uuid.uuid4().hex[:12].upper()}"

        if self.status == self.DonationStatus.SUCCESS and not self.donated_at:
            self.donated_at = timezone.now()

        super().save(*args, **kwargs)

    @property
    def receiver_name(self):
        if self.donation_type == self.DonationType.HELP_REQUEST and self.help_request:
            return self.help_request.full_name

        if self.donation_type == self.DonationType.CHARITY and self.charity:
            return self.charity.organization_name

        if self.donation_type == self.DonationType.CAMPAIGN and self.campaign:
            return self.campaign.title

        return "Unknown Receiver"

    @property
    def receiver_type(self):
        if self.donation_type == self.DonationType.HELP_REQUEST:
            return "Individual Help Request"

        if self.donation_type == self.DonationType.CHARITY:
            return "Charity Organization"

        if self.donation_type == self.DonationType.CAMPAIGN:
            return "Charity Campaign"

        return "Unknown"


class FCRADonorVerification(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        BLOCKED = "BLOCKED", "Blocked"

    donation = models.OneToOneField(
        Donation,
        on_delete=models.CASCADE,
        related_name="fcra_verification",
    )
    source_country_code = models.CharField(max_length=2)
    donor_declaration = models.TextField(max_length=2000)
    document_reference = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fcra_verifications_reviewed",
    )
    review_note = models.TextField(max_length=2000, blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["source_country_code", "created_at"]),
        ]

    def __str__(self):
        return f"FCRA verification for {self.donation.transaction_id} ({self.status})"


class TaxComplianceRecord(TimeStampedModel):
    class Form10BDStatus(models.TextChoices):
        PENDING_DATA = "PENDING_DATA", "Pending donor or donee data"
        READY = "READY", "Ready for Form 10BD"
        REPORTED = "REPORTED", "Included in Form 10BD"

    class Form10BEStatus(models.TextChoices):
        NOT_ISSUED = "NOT_ISSUED", "Not issued"
        ISSUED = "ISSUED", "Issued"

    donation = models.OneToOneField(
        Donation,
        on_delete=models.PROTECT,
        related_name="tax_compliance",
    )
    financial_year = models.CharField(max_length=9, db_index=True)
    donor_name = models.CharField(max_length=255)
    donor_email = models.EmailField()
    donor_pan_number = models.CharField(max_length=10, blank=True, default="")
    donee_name = models.CharField(max_length=255)
    donee_pan_number = models.CharField(max_length=10, blank=True, default="")
    donee_registration_number = models.CharField(max_length=100)
    donee_80g_approval_number = models.CharField(max_length=100)
    donation_amount = models.DecimalField(max_digits=12, decimal_places=2)
    donation_date = models.DateTimeField()
    form_10bd_status = models.CharField(
        max_length=20,
        choices=Form10BDStatus.choices,
        default=Form10BDStatus.PENDING_DATA,
        db_index=True,
    )
    form_10bd_reference = models.CharField(max_length=255, blank=True, default="")
    form_10be_status = models.CharField(
        max_length=20,
        choices=Form10BEStatus.choices,
        default=Form10BEStatus.NOT_ISSUED,
        db_index=True,
    )
    form_10be_number = models.CharField(max_length=255, blank=True, default="")
    form_10be_issued_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-donation_date"]
        indexes = [
            models.Index(fields=["financial_year", "form_10bd_status"]),
            models.Index(fields=["form_10be_status", "created_at"]),
        ]

    def __str__(self):
        return f"10BD/{self.financial_year}/{self.donation_id}"


class RecurringDonation(TimeStampedModel):
    class Frequency(models.TextChoices):
        MONTHLY = "MONTHLY", "Monthly"
        YEARLY = "YEARLY", "Yearly"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending authorization"
        ACTIVE = "ACTIVE", "Active"
        PAUSED = "PAUSED", "Paused"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"
        PAST_DUE = "PAST_DUE", "Past due"

    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recurring_donations",
    )

    donation_type = models.CharField(
        max_length=30,
        choices=Donation.DonationType.choices,
    )

    help_request = models.ForeignKey(
        HelpRequest,
        on_delete=models.SET_NULL,
        related_name="recurring_donations",
        blank=True,
        null=True,
    )

    charity = models.ForeignKey(
        CharityOrganization,
        on_delete=models.SET_NULL,
        related_name="recurring_donations",
        blank=True,
        null=True,
    )

    campaign = models.ForeignKey(
        CharityCampaign,
        on_delete=models.SET_NULL,
        related_name="recurring_donations",
        blank=True,
        null=True,
    )

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    donor_pan_number = models.CharField(max_length=10, blank=True, default="")
    frequency = models.CharField(max_length=20, choices=Frequency.choices)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    is_anonymous = models.BooleanField(default=False)
    is_public = models.BooleanField(default=False)
    message = models.TextField(blank=True, default="")

    gateway_plan_id = models.CharField(max_length=255, blank=True, default="")
    gateway_subscription_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        unique=True,
    )
    authorization_payment_id = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )
    gateway_response = models.JSONField(default=dict, blank=True)

    authorized_at = models.DateTimeField(blank=True, null=True)
    next_charge_at = models.DateTimeField(blank=True, null=True)
    last_charge_at = models.DateTimeField(blank=True, null=True)
    paused_at = models.DateTimeField(blank=True, null=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)
    successful_charge_count = models.PositiveIntegerField(default=0)
    failed_charge_count = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Recurring Donation"
        verbose_name_plural = "Recurring Donations"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["donor", "status", "created_at"]),
            models.Index(fields=["gateway_subscription_id"]),
            models.Index(fields=["status", "next_charge_at"]),
        ]

    def __str__(self):
        return f"{self.donor_id} - {self.amount} {self.frequency}"

    @property
    def receiver_name(self):
        if self.donation_type == Donation.DonationType.HELP_REQUEST and self.help_request:
            return self.help_request.full_name
        if self.donation_type == Donation.DonationType.CHARITY and self.charity:
            return self.charity.organization_name
        if self.donation_type == Donation.DonationType.CAMPAIGN and self.campaign:
            return self.campaign.title
        return "Unknown Receiver"


class DonationReminderPreference(TimeStampedModel):
    class Cadence(models.TextChoices):
        MONTHLY = "MONTHLY", "Monthly"
        QUARTERLY = "QUARTERLY", "Quarterly"
        YEARLY = "YEARLY", "Yearly"

    donor = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="donation_reminder_preference",
    )
    enabled = models.BooleanField(default=False)
    cadence = models.CharField(
        max_length=20,
        choices=Cadence.choices,
        default=Cadence.MONTHLY,
    )
    reminder_day = models.PositiveSmallIntegerField(default=1)
    push_enabled = models.BooleanField(default=True)
    email_enabled = models.BooleanField(default=False)
    next_reminder_at = models.DateTimeField(null=True, blank=True, db_index=True)
    last_reminded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["enabled", "next_reminder_at"]),
        ]

    def __str__(self):
        return f"Donation reminders for {self.donor.email}"

    @staticmethod
    def _add_months(year, month, months):
        absolute_month = year * 12 + (month - 1) + months
        return absolute_month // 12, absolute_month % 12 + 1

    def next_due_after(self, after=None):
        after = after or timezone.now()
        local_after = timezone.localtime(after)
        local_timezone = timezone.get_current_timezone()
        candidate_date = datetime(
            local_after.year,
            local_after.month,
            self.reminder_day,
            9,
            0,
            tzinfo=local_timezone,
        )
        candidate = timezone.make_aware(
            candidate_date.replace(tzinfo=None),
            local_timezone,
        )
        if candidate > after:
            return candidate

        month_step = {
            self.Cadence.MONTHLY: 1,
            self.Cadence.QUARTERLY: 3,
            self.Cadence.YEARLY: 12,
        }[self.cadence]
        year, month = self._add_months(
            local_after.year,
            local_after.month,
            month_step,
        )
        return timezone.make_aware(
            datetime(year, month, self.reminder_day, 9, 0),
            local_timezone,
        )


class DonationTransaction(TimeStampedModel):
    class GatewayProvider(models.TextChoices):
        MOCK = "MOCK", "Mock"
        RAZORPAY = "RAZORPAY", "Razorpay"
        STRIPE = "STRIPE", "Stripe"

    donation = models.OneToOneField(
        Donation,
        on_delete=models.CASCADE,
        related_name="transaction",
    )

    gateway_provider = models.CharField(
        max_length=30,
        choices=GatewayProvider.choices,
        default=GatewayProvider.MOCK,
    )

    gateway_order_id = models.CharField(max_length=255, blank=True, null=True)
    gateway_payment_id = models.CharField(max_length=255, blank=True, null=True)
    gateway_event_id = models.CharField(max_length=255, blank=True, null=True, unique=True)
    gateway_signature = models.TextField(blank=True, null=True)
    refund_reference = models.CharField(max_length=255, blank=True, null=True)
    refunded_at = models.DateTimeField(blank=True, null=True)

    raw_response = models.JSONField(default=dict, blank=True)

    is_verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        verbose_name = "Donation Transaction"
        verbose_name_plural = "Donation Transactions"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["gateway_provider", "created_at"]),
            models.Index(fields=["is_verified", "created_at"]),
        ]

    def __str__(self):
        return f"{self.gateway_provider} - {self.donation.transaction_id}"


class SettlementTransfer(TimeStampedModel):
    """Durable state for a provider transfer to a receiving charity."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        SETTLED = "SETTLED", "Settled"
        BLOCKED = "BLOCKED", "Blocked by fraud hold"
        FAILED = "FAILED", "Failed"

    donation = models.OneToOneField(
        Donation,
        on_delete=models.PROTECT,
        related_name="settlement_transfer",
    )
    merchant_account_id = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    gateway_transfer_id = models.CharField(max_length=255, blank=True, default="")
    provider_response = models.JSONField(default=dict, blank=True)
    failure_message = models.TextField(blank=True, default="")
    retry_count = models.PositiveSmallIntegerField(default=0)
    next_retry_at = models.DateTimeField(null=True, blank=True, db_index=True)
    last_failure_at = models.DateTimeField(null=True, blank=True)
    requested_at = models.DateTimeField(null=True, blank=True)
    settled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["merchant_account_id", "status"]),
            models.Index(fields=["status", "next_retry_at"]),
        ]

    def __str__(self):
        return f"Settlement {self.donation.transaction_id} - {self.status}"


class RefundRequest(TimeStampedModel):
    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        CHARITY_APPROVED = "CHARITY_APPROVED", "Charity approved"
        CHARITY_REJECTED = "CHARITY_REJECTED", "Charity rejected"
        ADMIN_APPROVED = "ADMIN_APPROVED", "Admin approved"
        ADMIN_REJECTED = "ADMIN_REJECTED", "Admin rejected"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    donation = models.ForeignKey(
        Donation,
        on_delete=models.CASCADE,
        related_name="refund_requests",
    )
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="refund_requests_created",
        null=True,
        blank=True,
    )
    reason = models.TextField(max_length=2000)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.REQUESTED,
        db_index=True,
    )
    charity_reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="refund_requests_charity_reviewed",
        null=True,
        blank=True,
    )
    charity_review_note = models.TextField(blank=True, default="")
    charity_reviewed_at = models.DateTimeField(null=True, blank=True)
    admin_approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="refund_requests_admin_approved",
        null=True,
        blank=True,
    )
    admin_review_note = models.TextField(blank=True, default="")
    admin_reviewed_at = models.DateTimeField(null=True, blank=True)
    gateway_refund_id = models.CharField(max_length=255, blank=True, default="")
    processed_at = models.DateTimeField(null=True, blank=True)
    failure_message = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["donation", "status"]),
        ]

    def __str__(self):
        return f"Refund {self.donation.transaction_id} - {self.status}"


class RazorpayWebhookEvent(TimeStampedModel):
    class ProcessingStatus(models.TextChoices):
        RECEIVED = "RECEIVED", "Received"
        PROCESSED = "PROCESSED", "Processed"
        IGNORED = "IGNORED", "Ignored"
        REJECTED = "REJECTED", "Rejected"
        FAILED = "FAILED", "Failed"

    donation_transaction = models.ForeignKey(
        DonationTransaction,
        on_delete=models.SET_NULL,
        related_name="webhook_events",
        blank=True,
        null=True,
    )
    event_id = models.CharField(max_length=255, unique=True)
    event_name = models.CharField(max_length=100)
    processing_status = models.CharField(
        max_length=20,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.RECEIVED,
    )
    raw_payload = models.JSONField(default=dict, blank=True)
    processed_at = models.DateTimeField(blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    replay_count = models.PositiveSmallIntegerField(default=0)
    last_replayed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        verbose_name = "Razorpay Webhook Event"
        verbose_name_plural = "Razorpay Webhook Events"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["processing_status", "created_at"]),
            models.Index(fields=["event_name", "created_at"]),
        ]

    def __str__(self):
        return f"{self.event_name} - {self.event_id}"


class PaymentDispute(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        WON = "WON", "Won"
        LOST = "LOST", "Lost"
        CLOSED = "CLOSED", "Closed"

    donation = models.ForeignKey(
        Donation,
        on_delete=models.PROTECT,
        related_name="payment_disputes",
    )
    donation_transaction = models.ForeignKey(
        DonationTransaction,
        on_delete=models.PROTECT,
        related_name="payment_disputes",
        null=True,
        blank=True,
    )
    gateway_dispute_id = models.CharField(max_length=255, unique=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default="INR")
    reason = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    response_deadline = models.DateTimeField(null=True, blank=True)
    raw_payload = models.JSONField(default=dict, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="assigned_payment_disputes",
        null=True,
        blank=True,
    )
    resolution_note = models.TextField(blank=True, default="")
    opened_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-opened_at", "-created_at"]
        indexes = [
            models.Index(fields=["status", "opened_at"]),
            models.Index(fields=["donation", "status"]),
        ]

    def __str__(self):
        return f"Dispute {self.gateway_dispute_id} - {self.status}"


class PaymentReconciliationAlert(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        ACKNOWLEDGED = "ACKNOWLEDGED", "Acknowledged"
        RESOLVED = "RESOLVED", "Resolved"

    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    donation_transaction = models.ForeignKey(
        DonationTransaction,
        on_delete=models.PROTECT,
        related_name="reconciliation_alerts",
        null=True,
        blank=True,
    )
    donation = models.ForeignKey(
        Donation,
        on_delete=models.PROTECT,
        related_name="reconciliation_alerts",
    )
    alert_key = models.CharField(max_length=180, unique=True)
    issue_code = models.CharField(max_length=80, db_index=True)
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
    details = models.JSONField(default=dict, blank=True)
    review_note = models.TextField(blank=True, default="")
    first_seen_at = models.DateTimeField(default=timezone.now)
    last_seen_at = models.DateTimeField(default=timezone.now, db_index=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reconciliation_alerts_acknowledged",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reconciliation_alerts_resolved",
    )

    class Meta:
        ordering = ["-last_seen_at", "-created_at"]
        indexes = [
            models.Index(fields=["status", "severity", "last_seen_at"]),
            models.Index(fields=["donation_transaction", "issue_code"]),
        ]

    def __str__(self):
        return f"{self.issue_code} for {self.donation.transaction_id}"


class PublicLedgerEntry(TimeStampedModel):
    donation = models.OneToOneField(
        Donation,
        on_delete=models.CASCADE,
        related_name="ledger_entry",
    )

    transaction_id = models.CharField(max_length=100, unique=True)
    donor_display_name = models.CharField(max_length=150)
    receiver_display_name = models.CharField(max_length=255)

    donation_type = models.CharField(max_length=30)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    donated_at = models.DateTimeField()

    is_public = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Public Ledger Entry"
        verbose_name_plural = "Public Ledger Entries"
        ordering = ["-donated_at"]

    def __str__(self):
        return f"{self.transaction_id} - {self.amount}"
