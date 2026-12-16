from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel


class CharityOrganization(TimeStampedModel):
    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    class PaymentOnboardingStatus(models.TextChoices):
        NOT_STARTED = "NOT_STARTED", "Not started"
        PENDING = "PENDING", "Pending"
        ACTIVE = "ACTIVE", "Active"
        SUSPENDED = "SUSPENDED", "Suspended"

    class FCRAStatus(models.TextChoices):
        NOT_APPLICABLE = "NOT_APPLICABLE", "Not applicable"
        PENDING = "PENDING", "Pending review"
        REGISTERED = "REGISTERED", "FCRA registered"
        PRIOR_PERMISSION = "PRIOR_PERMISSION", "Prior permission"
        SUSPENDED = "SUSPENDED", "Suspended"

    class BankAccountVerificationStatus(models.TextChoices):
        NOT_SUBMITTED = "NOT_SUBMITTED", "Not submitted"
        PENDING = "PENDING", "Pending verification"
        VERIFIED = "VERIFIED", "Verified"
        FAILED = "FAILED", "Verification failed"
        SUSPENDED = "SUSPENDED", "Suspended"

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
    pan_verification_due_at = models.DateField(
        blank=True,
        null=True,
        help_text="Internal review date for PAN verification; PAN itself does not expire.",
    )
    ngo_darpan_id = models.CharField(max_length=50, blank=True, null=True)
    tax_approval_number = models.CharField(max_length=100, blank=True, null=True)
    registration_valid_until = models.DateField(blank=True, null=True)
    tax_approval_valid_until = models.DateField(blank=True, null=True)
    is_80g_eligible = models.BooleanField(default=False)

    payment_merchant_account_id = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Razorpay Route/linked account identifier for charity settlement.",
    )
    payment_onboarding_status = models.CharField(
        max_length=20,
        choices=PaymentOnboardingStatus.choices,
        default=PaymentOnboardingStatus.NOT_STARTED,
        db_index=True,
    )
    bank_account_verification_status = models.CharField(
        max_length=20,
        choices=BankAccountVerificationStatus.choices,
        default=BankAccountVerificationStatus.NOT_SUBMITTED,
        db_index=True,
    )
    bank_account_verified_at = models.DateTimeField(blank=True, null=True)
    payout_change_cooldown_until = models.DateTimeField(blank=True, null=True)
    fcra_status = models.CharField(
        max_length=20,
        choices=FCRAStatus.choices,
        default=FCRAStatus.NOT_APPLICABLE,
        db_index=True,
    )
    fcra_registration_number = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text="FCRA registration number when foreign contributions are accepted.",
    )
    fcra_prior_permission_reference = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text="Prior-permission reference for an approved foreign contribution.",
    )
    accepts_foreign_donations = models.BooleanField(default=False)
    fcra_valid_until = models.DateField(blank=True, null=True)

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

    @property
    def can_receive_foreign_donations(self):
        return (
            self.can_receive_donations
            and self.accepts_foreign_donations
            and self.fcra_status in {
                self.FCRAStatus.REGISTERED,
                self.FCRAStatus.PRIOR_PERMISSION,
            }
            and bool(
                self.fcra_registration_number
                or self.fcra_prior_permission_reference
            )
        )


class CharityPayoutAccountChangeRequest(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    charity = models.ForeignKey(
        CharityOrganization,
        on_delete=models.CASCADE,
        related_name="payout_account_change_requests",
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="payout_account_change_requests",
        null=True,
    )
    proposed_merchant_account_id = models.CharField(max_length=255)
    proposed_account_last4 = models.CharField(max_length=4, blank=True, default="")
    reason = models.TextField(max_length=1000)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reviewed_payout_account_changes",
        null=True,
        blank=True,
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["charity", "status", "created_at"]),
            models.Index(fields=["status", "created_at"]),
        ]

    def __str__(self):
        return f"Payout account change for {self.charity.organization_name} ({self.status})"


class CharityBankAccountVerification(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending verification"
        VERIFIED = "VERIFIED", "Verified"
        FAILED = "FAILED", "Verification failed"

    charity = models.ForeignKey(
        CharityOrganization,
        on_delete=models.CASCADE,
        related_name="bank_account_verifications",
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="requested_bank_account_verifications",
        null=True,
    )
    account_holder_name = models.CharField(max_length=255)
    account_last4 = models.CharField(max_length=4)
    ifsc_code = models.CharField(max_length=11)
    provider_reference = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    failure_reason = models.TextField(blank=True, default="")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reviewed_bank_account_verifications",
        null=True,
        blank=True,
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["charity", "status", "created_at"]),
            models.Index(fields=["status", "created_at"]),
        ]


class SavedCharity(TimeStampedModel):
    """A donor's durable saved charity, optionally marked as a favorite."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_charities",
    )
    charity = models.ForeignKey(
        CharityOrganization,
        on_delete=models.CASCADE,
        related_name="saved_by_donors",
    )
    is_favorite = models.BooleanField(default=True)

    class Meta:
        ordering = ["-is_favorite", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "charity"],
                name="unique_saved_charity_per_user",
            )
        ]
        indexes = [
            models.Index(fields=["user", "is_favorite", "created_at"]),
        ]

    def __str__(self):
        return f"{self.user.email} saved {self.charity.organization_name}"


class CharityFinancialStatement(TimeStampedModel):
    """A charity-published aggregate financial transparency statement."""

    class StatementType(models.TextChoices):
        ANNUAL = "ANNUAL", "Annual statement"
        UTILIZATION = "UTILIZATION", "Utilization statement"
        AUDITED = "AUDITED", "Audited statement"

    charity = models.ForeignKey(
        CharityOrganization,
        on_delete=models.CASCADE,
        related_name="financial_statements",
    )
    financial_year = models.CharField(max_length=9)
    statement_type = models.CharField(
        max_length=20,
        choices=StatementType.choices,
        default=StatementType.ANNUAL,
    )
    total_received = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_spent = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    closing_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    narrative = models.TextField(blank=True, default="")
    is_published = models.BooleanField(default=False, db_index=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-financial_year", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["charity", "financial_year", "statement_type"],
                name="unique_charity_financial_statement",
            )
        ]
        indexes = [
            models.Index(fields=["charity", "is_published", "financial_year"]),
        ]

    def __str__(self):
        return f"{self.charity.organization_name}: {self.financial_year}"


class CampaignUpdateSubscription(TimeStampedModel):
    """A normal user subscription to a campaign's published impact updates."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="campaign_update_subscriptions",
    )
    campaign = models.ForeignKey(
        "CharityCampaign",
        on_delete=models.CASCADE,
        related_name="update_subscriptions",
    )
    notify_push = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "campaign"],
                name="unique_campaign_update_subscription",
            )
        ]
        indexes = [
            models.Index(fields=["campaign", "created_at"]),
            models.Index(fields=["user", "created_at"]),
        ]

    def __str__(self):
        return f"{self.user.email} follows {self.campaign.title}"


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


class CampaignFAQ(TimeStampedModel):
    campaign = models.ForeignKey(
        CharityCampaign,
        on_delete=models.CASCADE,
        related_name="faqs",
    )
    question = models.CharField(max_length=255)
    answer = models.TextField(max_length=3000)
    display_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="created_campaign_faqs",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["display_order", "created_at"]
        indexes = [
            models.Index(fields=["campaign", "is_published", "display_order"]),
        ]

    def __str__(self):
        return f"FAQ for {self.campaign.title}: {self.question}"


class CampaignQuestion(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending moderation"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    campaign = models.ForeignKey(
        CharityCampaign,
        on_delete=models.CASCADE,
        related_name="donor_questions",
    )
    asked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="campaign_questions",
        null=True,
        blank=True,
    )
    question = models.TextField(max_length=1000)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    answer = models.TextField(max_length=3000, blank=True, default="")
    moderated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="moderated_campaign_questions",
        null=True,
        blank=True,
    )
    moderation_note = models.TextField(max_length=1000, blank=True, default="")
    moderated_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]
        indexes = [
            models.Index(fields=["campaign", "status", "created_at"]),
        ]

    def __str__(self):
        return f"Question #{self.id} for {self.campaign.title}"


class CampaignContentReport(TimeStampedModel):
    class Reason(models.TextChoices):
        FRAUD = "FRAUD", "Fraud or scam"
        MISLEADING = "MISLEADING", "Misleading information"
        HARMFUL = "HARMFUL", "Harmful or unsafe content"
        COPYRIGHT = "COPYRIGHT", "Copyright concern"
        DUPLICATE = "DUPLICATE", "Duplicate campaign"
        OTHER = "OTHER", "Other concern"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        ACTIONED = "ACTIONED", "Action taken"
        DISMISSED = "DISMISSED", "Dismissed"

    campaign = models.ForeignKey(
        CharityCampaign,
        on_delete=models.CASCADE,
        related_name="content_reports",
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="campaign_content_reports",
        null=True,
        blank=True,
    )
    reason = models.CharField(max_length=30, choices=Reason.choices)
    details = models.TextField(max_length=2000)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reviewed_campaign_content_reports",
        null=True,
        blank=True,
    )
    reviewer_note = models.TextField(max_length=2000, blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["campaign", "status", "created_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["campaign", "reported_by", "reason"],
                condition=models.Q(reported_by__isnull=False),
                name="unique_campaign_report_by_user_reason",
            ),
        ]

    def __str__(self):
        return f"Report #{self.id} for campaign #{self.campaign_id}"


class CampaignImpactUpdate(TimeStampedModel):
    campaign = models.ForeignKey(
        CharityCampaign,
        on_delete=models.CASCADE,
        related_name="impact_updates",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_campaign_impact_updates",
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    milestone_label = models.CharField(max_length=150, blank=True, default="")
    milestone_percent = models.PositiveSmallIntegerField(default=0)
    amount_spent = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )
    is_published = models.BooleanField(default=True, db_index=True)
    published_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]
        indexes = [
            models.Index(fields=["campaign", "is_published", "published_at"]),
        ]

    def save(self, *args, **kwargs):
        if self.is_published and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.campaign.title}: {self.title}"


class CampaignImpactAttachment(TimeStampedModel):
    class AttachmentType(models.TextChoices):
        PHOTO = "PHOTO", "Photo"
        EXPENSE_PROOF = "EXPENSE_PROOF", "Expense proof"

    class ConsentStatus(models.TextChoices):
        NOT_REQUIRED = "NOT_REQUIRED", "Not required"
        PENDING = "PENDING", "Consent pending"
        CONFIRMED = "CONFIRMED", "Consent confirmed"
        WITHDRAWN = "WITHDRAWN", "Consent withdrawn"

    impact_update = models.ForeignKey(
        CampaignImpactUpdate,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_impact_attachments",
    )
    attachment_type = models.CharField(
        max_length=30,
        choices=AttachmentType.choices,
    )
    file = models.FileField(upload_to="charities/campaign_impact/")
    caption = models.CharField(max_length=255, blank=True, default="")
    is_public = models.BooleanField(default=False)
    consent_status = models.CharField(
        max_length=20,
        choices=ConsentStatus.choices,
        default=ConsentStatus.NOT_REQUIRED,
        db_index=True,
    )
    consent_reference = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["impact_update", "attachment_type", "is_public"]),
        ]

    def __str__(self):
        return f"{self.attachment_type} for {self.impact_update_id}"


class MediaTakedownRequest(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        REMOVED = "REMOVED", "Media removed"
        DISMISSED = "DISMISSED", "Dismissed"

    attachment = models.ForeignKey(
        CampaignImpactAttachment,
        on_delete=models.CASCADE,
        related_name="takedown_requests",
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="media_takedown_requests",
        null=True,
        blank=True,
    )
    requester_email = models.EmailField(blank=True, default="")
    reason = models.TextField(max_length=2000)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reviewed_media_takedown_requests",
        null=True,
        blank=True,
    )
    reviewer_note = models.TextField(max_length=2000, blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["attachment", "status", "created_at"]),
        ]

    def __str__(self):
        return f"Media takedown #{self.id} for attachment #{self.attachment_id}"


class CharityVerificationDocument(TimeStampedModel):
    class DocumentType(models.TextChoices):
        REGISTRATION_CERTIFICATE = "REGISTRATION_CERTIFICATE", "Registration Certificate"
        PAN_CARD = "PAN_CARD", "PAN Card"
        NGO_DARPAN = "NGO_DARPAN", "NGO Darpan"
        TAX_APPROVAL = "TAX_APPROVAL", "Tax Approval"
        BANK_PROOF = "BANK_PROOF", "Bank Proof"
        OTHER = "OTHER", "Other"

    class ReviewStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    charity = models.ForeignKey(
        CharityOrganization,
        on_delete=models.CASCADE,
        related_name="verification_documents",
    )
    document_type = models.CharField(max_length=40, choices=DocumentType.choices)
    title = models.CharField(max_length=150)
    file = models.FileField(upload_to="charities/verification_documents/")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="uploaded_charity_documents",
    )
    review_status = models.CharField(
        max_length=20,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_charity_documents",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["charity", "review_status", "created_at"])]

    def __str__(self):
        return f"{self.charity.organization_name} - {self.title}"
