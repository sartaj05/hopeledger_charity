from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel


class CharityOrganization(TimeStampedModel):
    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="charity_profile",
    )

    organization_name = models.CharField(max_length=255)
    registration_number = models.CharField(
        max_length=100,
        unique=True,
        help_text="Government/NGO registration number.",
    )
    pan_number = models.CharField(max_length=10, blank=True, null=True)
    ngo_darpan_id = models.CharField(max_length=50, blank=True, null=True)
    tax_approval_number = models.CharField(max_length=100, blank=True, null=True)

    contact_person_name = models.CharField(max_length=150)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=15)

    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)

    mission = models.TextField()
    website = models.URLField(blank=True, null=True)

    certificate_document = models.FileField(
        upload_to="charities/certificates/",
        blank=True,
        null=True,
    )

    logo = models.ImageField(
        upload_to="charities/logos/",
        blank=True,
        null=True,
    )

    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )

    is_verified = models.BooleanField(default=False)
    is_blocked = models.BooleanField(default=False)

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="approved_charities",
        blank=True,
        null=True,
    )

    approved_at = models.DateTimeField(blank=True, null=True)
    rejection_reason = models.TextField(blank=True, null=True)

    total_received_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    class Meta:
        verbose_name = "Charity Organization"
        verbose_name_plural = "Charity Organizations"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["verification_status", "created_at"]),
            models.Index(fields=["city", "state"]),
        ]

    def __str__(self):
        return self.organization_name

    @property
    def can_receive_donations(self):
        return (
            self.verification_status == self.VerificationStatus.APPROVED
            and self.is_verified
            and not self.is_blocked
        )


class CharityCampaign(TimeStampedModel):
    class CampaignStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING = "PENDING", "Pending Approval"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        REJECTED = "REJECTED", "Rejected"

    charity = models.ForeignKey(
        CharityOrganization,
        on_delete=models.CASCADE,
        related_name="campaigns",
    )

    title = models.CharField(max_length=255)
    description = models.TextField()
    goal_amount = models.DecimalField(max_digits=12, decimal_places=2)
    collected_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)

    image = models.ImageField(
        upload_to="charities/campaigns/",
        blank=True,
        null=True,
    )

    status = models.CharField(
        max_length=20,
        choices=CampaignStatus.choices,
        default=CampaignStatus.DRAFT,
    )

    is_public = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Charity Campaign"
        verbose_name_plural = "Charity Campaigns"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "is_public", "created_at"]),
            models.Index(fields=["charity", "status"]),
        ]

    def __str__(self):
        return f"{self.title} - {self.charity.organization_name}"
