from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class HelpRequest(TimeStampedModel):
    class RequestCategory(models.TextChoices):
        FOOD = "FOOD", "Food"
        MEDICAL = "MEDICAL", "Medical"
        EDUCATION = "EDUCATION", "Education"
        EMERGENCY = "EMERGENCY", "Emergency"
        SHELTER = "SHELTER", "Shelter"
        BUSINESS = "BUSINESS", "Small Business"
        LIVELIHOOD = "LIVELIHOOD", "Livelihood & Self-Reliance"
        OTHER = "OTHER", "Other"

    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"
        CLOSED = "CLOSED", "Closed"

    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="help_requests",
    )

    full_name = models.CharField(max_length=150)
    beneficiary_relationship = models.CharField(max_length=100, default="Self")
    phone_number = models.CharField(max_length=15)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)

    category = models.CharField(
        max_length=30,
        choices=RequestCategory.choices,
        default=RequestCategory.OTHER,
    )

    title = models.CharField(max_length=255)
    reason = models.TextField()

    business_type = models.CharField(max_length=150, blank=True, default="")
    business_plan = models.TextField(blank=True, default="")
    equipment_needed = models.TextField(blank=True, default="")
    expected_monthly_income = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    beneficiary_skills = models.TextField(blank=True, default="")
    beneficiary_consent = models.BooleanField(default=False)

    required_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    received_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )

    is_public = models.BooleanField(default=False)
    is_urgent = models.BooleanField(default=False)
    is_blocked = models.BooleanField(default=False)

    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="verified_help_requests",
        blank=True,
        null=True,
    )

    verified_at = models.DateTimeField(blank=True, null=True)
    rejection_reason = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Help Request"
        verbose_name_plural = "Help Requests"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["verification_status", "is_public", "created_at"]),
            models.Index(fields=["requester", "created_at"]),
            models.Index(fields=["category", "created_at"]),
        ]

    def __str__(self):
        return f"{self.title} - {self.full_name}"

    @property
    def remaining_amount(self):
        return max(self.required_amount - self.received_amount, 0)

    @property
    def funding_percentage(self):
        if self.required_amount <= 0:
            return 0

        percentage = (self.received_amount / self.required_amount) * 100
        return round(min(percentage, 100), 2)

    @property
    def can_receive_donations(self):
        return (
            self.verification_status == self.VerificationStatus.VERIFIED
            and self.is_public
            and not self.is_blocked
            and self.received_amount < self.required_amount
        )


class HelpRequestDocument(TimeStampedModel):
    class DocumentType(models.TextChoices):
        ID_PROOF = "ID_PROOF", "ID Proof"
        MEDICAL_BILL = "MEDICAL_BILL", "Medical Bill"
        EDUCATION_PROOF = "EDUCATION_PROOF", "Education Proof"
        INCOME_PROOF = "INCOME_PROOF", "Income Proof"
        OTHER = "OTHER", "Other"

    help_request = models.ForeignKey(
        HelpRequest,
        on_delete=models.CASCADE,
        related_name="documents",
    )

    document_type = models.CharField(
        max_length=30,
        choices=DocumentType.choices,
        default=DocumentType.OTHER,
    )

    title = models.CharField(max_length=150)
    file = models.FileField(upload_to="help_requests/documents/")

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="uploaded_help_documents",
    )

    is_verified = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Help Request Document"
        verbose_name_plural = "Help Request Documents"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["help_request", "created_at"]),
            models.Index(fields=["uploaded_by", "created_at"]),
        ]

    def __str__(self):
        return f"{self.title} - {self.help_request.title}"
