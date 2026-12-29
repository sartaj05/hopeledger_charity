import re

from django.conf import settings
from django.urls import reverse
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.models import User
from apps.common.file_validation import validate_document_file, validate_image_file

from .models import (
    CharityCampaign,
    CharityOrganization,
    CharityVerificationDocument,
    CampaignImpactAttachment,
    CampaignImpactUpdate,
    CharityFinancialStatement,
    MediaTakedownRequest,
    CampaignContentReport,
    CampaignUpdateSubscription,
    SavedCharity,
    CharityPayoutAccountChangeRequest,
    CharityBankAccountVerification,
    CampaignFAQ,
    CampaignQuestion,
)


class CharityPayoutAccountChangeSerializer(serializers.ModelSerializer):
    charity_name = serializers.CharField(source="charity.organization_name", read_only=True)
    requested_by_email = serializers.EmailField(source="requested_by.email", read_only=True)
    reviewed_by_email = serializers.EmailField(source="reviewed_by.email", read_only=True)

    class Meta:
        model = CharityPayoutAccountChangeRequest
        fields = (
            "id",
            "charity",
            "charity_name",
            "requested_by",
            "requested_by_email",
            "proposed_merchant_account_id",
            "proposed_account_last4",
            "reason",
            "status",
            "reviewed_by",
            "reviewed_by_email",
            "reviewed_at",
            "review_note",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "charity",
            "charity_name",
            "requested_by",
            "requested_by_email",
            "status",
            "reviewed_by",
            "reviewed_by_email",
            "reviewed_at",
            "review_note",
            "created_at",
            "updated_at",
        )

    def validate_proposed_account_last4(self, value):
        value = value.strip()
        if value and (len(value) != 4 or not value.isdigit()):
            raise serializers.ValidationError("Account last four must contain exactly four digits.")
        return value

    def validate_reason(self, value):
        value = value.strip()
        if len(value) < 10:
            raise serializers.ValidationError("Explain the payout account change in at least 10 characters.")
        return value


class CharityPayoutAccountChangeReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=(
            CharityPayoutAccountChangeRequest.Status.APPROVED,
            CharityPayoutAccountChangeRequest.Status.REJECTED,
        )
    )
    review_note = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    def validate(self, attrs):
        if attrs["status"] == CharityPayoutAccountChangeRequest.Status.REJECTED and not attrs.get("review_note", "").strip():
            raise serializers.ValidationError({"review_note": "A rejection note is required."})
        attrs["review_note"] = attrs.get("review_note", "").strip()
        return attrs


class CharityBankAccountVerificationSerializer(serializers.ModelSerializer):
    charity_name = serializers.CharField(source="charity.organization_name", read_only=True)
    requested_by_email = serializers.EmailField(source="requested_by.email", read_only=True)
    reviewed_by_email = serializers.EmailField(source="reviewed_by.email", read_only=True)

    class Meta:
        model = CharityBankAccountVerification
        fields = (
            "id",
            "charity",
            "charity_name",
            "requested_by",
            "requested_by_email",
            "account_holder_name",
            "account_last4",
            "ifsc_code",
            "provider_reference",
            "status",
            "failure_reason",
            "reviewed_by",
            "reviewed_by_email",
            "reviewed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "charity",
            "charity_name",
            "requested_by",
            "requested_by_email",
            "status",
            "failure_reason",
            "reviewed_by",
            "reviewed_by_email",
            "reviewed_at",
            "created_at",
            "updated_at",
        )

    def validate_account_last4(self, value):
        value = value.strip()
        if len(value) != 4 or not value.isdigit():
            raise serializers.ValidationError("Account last four must contain exactly four digits.")
        return value

    def validate_ifsc_code(self, value):
        value = value.strip().upper()
        if not re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", value):
            raise serializers.ValidationError("Enter a valid Indian IFSC code.")
        return value


class CharityBankAccountVerificationReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=(
            CharityBankAccountVerification.Status.VERIFIED,
            CharityBankAccountVerification.Status.FAILED,
        )
    )
    failure_reason = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    def validate(self, attrs):
        attrs["failure_reason"] = attrs.get("failure_reason", "").strip()
        if (
            attrs["status"] == CharityBankAccountVerification.Status.FAILED
            and not attrs["failure_reason"]
        ):
            raise serializers.ValidationError(
                {"failure_reason": "A failure reason is required."}
            )
        return attrs


class CharityOrganizationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CharityOrganization
        fields = (
            "id",
            "organization_name",
            "registration_number",
            "pan_number",
            "pan_verification_due_at",
            "ngo_darpan_id",
            "tax_approval_number",
            "registration_valid_until",
            "tax_approval_valid_until",
            "contact_person_name",
            "contact_email",
            "contact_phone",
            "address",
            "city",
            "state",
            "pincode",
            "mission",
            "website",
            "certificate_document",
            "logo",
        )
        read_only_fields = ("id",)

    @staticmethod
    def validate_upload(value, allowed_extensions, max_size_mb):
        if value.size > max_size_mb * 1024 * 1024:
            raise serializers.ValidationError(
                f"File size cannot be greater than {max_size_mb} MB."
            )

        filename = value.name.lower()
        if not any(filename.endswith(extension) for extension in allowed_extensions):
            allowed = ", ".join(allowed_extensions)
            raise serializers.ValidationError(
                f"Only these file types are allowed: {allowed}."
            )

        return value

    def validate_certificate_document(self, value):
        return self.validate_upload(
            value,
            allowed_extensions=(".pdf", ".jpg", ".jpeg", ".png"),
            max_size_mb=10,
        )

    def validate_logo(self, value):
        return self.validate_upload(
            value,
            allowed_extensions=(".jpg", ".jpeg", ".png", ".webp"),
            max_size_mb=2,
        )

    def validate_registration_number(self, value):
        value = value.strip()

        if CharityOrganization.objects.filter(
            registration_number__iexact=value
        ).exists():
            raise serializers.ValidationError(
                "A charity with this registration number already exists."
            )

        return value

    def validate_pan_number(self, value):
        if value and not re.fullmatch(r"[A-Z]{5}[0-9]{4}[A-Z]", value.strip().upper()):
            raise serializers.ValidationError("Enter a valid 10-character PAN.")
        return value.strip().upper() if value else value

    def validate(self, attrs):
        request = self.context.get("request")
        user = request.user if request else None

        if not user or not user.is_authenticated:
            raise serializers.ValidationError("Authentication is required.")

        if user.role != User.UserRole.CHARITY:
            raise serializers.ValidationError(
                "Only charity users can register a charity organization."
            )

        if hasattr(user, "charity_profile"):
            raise serializers.ValidationError(
                "This user already has a registered charity organization."
            )

        return attrs

    def create(self, validated_data):
        request = self.context["request"]

        return CharityOrganization.objects.create(
            user=request.user,
            **validated_data,
        )


class CharityOrganizationListSerializer(serializers.ModelSerializer):
    is_saved = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = CharityOrganization
        fields = (
            "id",
            "organization_name",
            "registration_number",
            "city",
            "state",
            "mission",
            "website",
            "logo",
            "verification_status",
            "is_verified",
            "is_blocked",
            "total_received_amount",
            "created_at",
            "is_saved",
            "is_favorite",
        )

    @extend_schema_field(bool)
    def get_is_saved(self, obj) -> bool:
        saved = self._saved_record(obj)
        return saved is not None

    @extend_schema_field(bool)
    def get_is_favorite(self, obj) -> bool:
        saved = self._saved_record(obj)
        return bool(saved and saved.is_favorite)

    def _saved_record(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return None
        return SavedCharity.objects.filter(user=user, charity=obj).first()


class CharityOrganizationPublicSerializer(serializers.ModelSerializer):
    """Public profile data without private KYC or direct file URLs."""

    is_saved = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = CharityOrganization
        fields = (
            "id",
            "organization_name",
            "registration_number",
            "city",
            "state",
            "mission",
            "website",
            "logo",
            "verification_status",
            "is_verified",
            "total_received_amount",
            "created_at",
            "is_saved",
            "is_favorite",
        )

    @extend_schema_field(bool)
    def get_is_saved(self, obj) -> bool:
        saved = self._saved_record(obj)
        return saved is not None

    @extend_schema_field(bool)
    def get_is_favorite(self, obj) -> bool:
        saved = self._saved_record(obj)
        return bool(saved and saved.is_favorite)

    def _saved_record(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return None
        return SavedCharity.objects.filter(user=user, charity=obj).first()


class SavedCharitySerializer(serializers.ModelSerializer):
    charity = CharityOrganizationPublicSerializer(read_only=True)
    charity_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = SavedCharity
        fields = (
            "id",
            "charity",
            "charity_id",
            "is_favorite",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "charity", "created_at", "updated_at")

    def validate_charity_id(self, value):
        is_public = CharityOrganization.objects.filter(
            pk=value,
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            is_blocked=False,
        ).exists()
        if not is_public:
            raise serializers.ValidationError(
                "Only approved and verified charities can be saved."
            )
        return value

    def create(self, validated_data):
        request = self.context["request"]
        charity_id = validated_data.pop("charity_id")
        saved, _created = SavedCharity.objects.update_or_create(
            user=request.user,
            charity_id=charity_id,
            defaults={
                "is_favorite": validated_data.get("is_favorite", True),
            },
        )
        return saved


class CharityOrganizationDetailSerializer(serializers.ModelSerializer):
    certificate_document = serializers.FileField(write_only=True, required=False)
    user_email = serializers.EmailField(source="user.email", read_only=True)
    approved_by_email = serializers.EmailField(
        source="approved_by.email",
        read_only=True,
    )
    certificate_download_url = serializers.SerializerMethodField()

    class Meta:
        model = CharityOrganization
        fields = (
            "id",
            "user",
            "user_email",
            "organization_name",
            "registration_number",
            "pan_number",
            "pan_verification_due_at",
            "ngo_darpan_id",
            "tax_approval_number",
            "registration_valid_until",
            "tax_approval_valid_until",
            "contact_person_name",
            "contact_email",
            "contact_phone",
            "address",
            "city",
            "state",
            "pincode",
            "mission",
            "website",
            "certificate_document",
            "certificate_download_url",
            "logo",
            "verification_status",
            "is_verified",
            "is_blocked",
            "payment_merchant_account_id",
            "payment_onboarding_status",
            "bank_account_verification_status",
            "bank_account_verified_at",
            "payout_change_cooldown_until",
            "fcra_status",
            "fcra_registration_number",
            "fcra_prior_permission_reference",
            "accepts_foreign_donations",
            "fcra_valid_until",
            "approved_by",
            "approved_by_email",
            "approved_at",
            "rejection_reason",
            "total_received_amount",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "user",
            "user_email",
            "certificate_download_url",
            "verification_status",
            "is_verified",
            "is_blocked",
            "payment_merchant_account_id",
            "payment_onboarding_status",
            "bank_account_verification_status",
            "bank_account_verified_at",
            "payout_change_cooldown_until",
            "fcra_status",
            "fcra_registration_number",
            "fcra_prior_permission_reference",
            "accepts_foreign_donations",
            "pan_verification_due_at",
            "registration_valid_until",
            "tax_approval_valid_until",
            "fcra_valid_until",
            "approved_by",
            "approved_by_email",
            "approved_at",
            "rejection_reason",
            "total_received_amount",
            "created_at",
            "updated_at",
        )

    @extend_schema_field(str)
    def get_certificate_download_url(self, obj):
        if not obj.certificate_document:
            return None

        request = self.context.get("request")
        path = reverse(
            "charities:charity_certificate_download",
            kwargs={"pk": obj.pk},
        )
        return request.build_absolute_uri(path) if request else path


class CharityPaymentOnboardingSerializer(serializers.Serializer):
    payment_onboarding_status = serializers.ChoiceField(
        choices=CharityOrganization.PaymentOnboardingStatus.choices,
    )
    payment_merchant_account_id = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
    )

    def validate(self, attrs):
        status_value = attrs["payment_onboarding_status"]
        account_id = attrs.get("payment_merchant_account_id", "").strip()
        charity = self.context.get("charity")
        if (
            status_value == CharityOrganization.PaymentOnboardingStatus.ACTIVE
            and charity
            and (
                charity.verification_status
                != CharityOrganization.VerificationStatus.APPROVED
                or not charity.is_verified
                or charity.is_blocked
            )
        ):
            raise serializers.ValidationError(
                "A charity must be approved, verified, and unblocked before payment onboarding can be activated."
            )
        if (
            status_value == CharityOrganization.PaymentOnboardingStatus.ACTIVE
            and not account_id
        ):
            raise serializers.ValidationError(
                "An active payment onboarding status requires a merchant account ID."
            )
        attrs["payment_merchant_account_id"] = account_id
        return attrs


class CharityFCRAControlSerializer(serializers.Serializer):
    fcra_status = serializers.ChoiceField(choices=CharityOrganization.FCRAStatus.choices)
    fcra_registration_number = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
    )
    fcra_prior_permission_reference = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
    )
    accepts_foreign_donations = serializers.BooleanField(default=False)

    def validate(self, attrs):
        status_value = attrs["fcra_status"]
        registration_number = attrs.get("fcra_registration_number", "").strip()
        prior_permission_reference = attrs.get(
            "fcra_prior_permission_reference", ""
        ).strip()
        accepts_foreign_donations = attrs.get("accepts_foreign_donations", False)
        charity = self.context.get("charity")

        active_statuses = {
            CharityOrganization.FCRAStatus.REGISTERED,
            CharityOrganization.FCRAStatus.PRIOR_PERMISSION,
        }
        if accepts_foreign_donations and status_value not in active_statuses:
            raise serializers.ValidationError(
                "Foreign donations require FCRA registration or documented prior permission."
            )
        if status_value == CharityOrganization.FCRAStatus.REGISTERED and not registration_number:
            raise serializers.ValidationError(
                "FCRA registration status requires a registration number."
            )
        if status_value == CharityOrganization.FCRAStatus.PRIOR_PERMISSION and not prior_permission_reference:
            raise serializers.ValidationError(
                "Prior-permission status requires an approval reference."
            )
        if (
            accepts_foreign_donations
            and charity
            and (
                charity.verification_status
                != CharityOrganization.VerificationStatus.APPROVED
                or not charity.is_verified
                or charity.is_blocked
            )
        ):
            raise serializers.ValidationError(
                "A charity must be approved, verified, and unblocked before foreign donations can be activated."
            )

        attrs["fcra_registration_number"] = registration_number
        attrs["fcra_prior_permission_reference"] = prior_permission_reference
        return attrs


class CharityApprovalSerializer(serializers.Serializer):
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
    )


class CharityVerificationDocumentSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = CharityVerificationDocument
        fields = (
            "id", "charity", "document_type", "title", "file", "download_url",
            "uploaded_by", "review_status", "reviewed_by", "reviewed_at",
            "rejection_reason", "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "charity", "download_url", "uploaded_by", "review_status",
            "reviewed_by", "reviewed_at", "rejection_reason", "created_at", "updated_at",
        )

    def validate_file(self, value):
        try:
            validate_document_file(value, max_size_mb=10)
        except ValueError as error:
            raise serializers.ValidationError(str(error)) from error
        return value

    @extend_schema_field(str)
    def get_download_url(self, obj):
        request = self.context.get("request")
        path = reverse("charities:verification_document_download", kwargs={"pk": obj.id})
        return request.build_absolute_uri(path) if request else path


class CharityVerificationDocumentReviewSerializer(serializers.Serializer):
    review_status = serializers.ChoiceField(
        choices=(CharityVerificationDocument.ReviewStatus.VERIFIED, CharityVerificationDocument.ReviewStatus.REJECTED)
    )
    rejection_reason = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    def validate(self, attrs):
        if attrs["review_status"] == CharityVerificationDocument.ReviewStatus.REJECTED and not attrs.get("rejection_reason", "").strip():
            raise serializers.ValidationError({"rejection_reason": "A rejection reason is required."})
        return attrs


class CampaignImpactAttachmentSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = CampaignImpactAttachment
        fields = (
            "id",
            "attachment_type",
            "caption",
            "is_public",
            "consent_status",
            "download_url",
            "created_at",
        )
        read_only_fields = fields

    @extend_schema_field(str)
    def get_download_url(self, obj):
        request = self.context.get("request")
        path = reverse(
            "charities:campaign_impact_attachment_download",
            kwargs={"pk": obj.id},
        )
        return request.build_absolute_uri(path) if request else path


class CampaignFAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignFAQ
        fields = (
            "id",
            "campaign",
            "question",
            "answer",
            "display_order",
            "is_published",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "campaign",
            "created_by",
            "created_at",
            "updated_at",
        )

    def validate_question(self, value):
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError("FAQ questions must contain at least 5 characters.")
        return value

    def validate_answer(self, value):
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError("FAQ answers must contain at least 5 characters.")
        return value


class PublicCampaignFAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignFAQ
        fields = ("id", "question", "answer", "display_order")


class CampaignQuestionSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source="campaign.title", read_only=True)
    asked_by_display = serializers.SerializerMethodField()
    moderated_by_email = serializers.EmailField(source="moderated_by.email", read_only=True, allow_null=True)

    class Meta:
        model = CampaignQuestion
        fields = (
            "id",
            "campaign",
            "campaign_title",
            "asked_by",
            "asked_by_display",
            "question",
            "status",
            "answer",
            "moderated_by",
            "moderated_by_email",
            "moderation_note",
            "moderated_at",
            "published_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "campaign",
            "campaign_title",
            "asked_by",
            "asked_by_display",
            "status",
            "moderated_by",
            "moderated_by_email",
            "moderation_note",
            "moderated_at",
            "published_at",
            "created_at",
            "updated_at",
        )

    def get_asked_by_display(self, obj):
        if not obj.asked_by:
            return "Donor"
        return obj.asked_by.get_full_name() or "Donor"


class PublicCampaignQuestionSerializer(serializers.ModelSerializer):
    asked_by_display = serializers.SerializerMethodField()

    class Meta:
        model = CampaignQuestion
        fields = ("id", "question", "answer", "asked_by_display", "published_at")

    def get_asked_by_display(self, obj):
        if not obj.asked_by:
            return "Donor"
        return obj.asked_by.get_full_name() or "Donor"


class CampaignQuestionCreateSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=1000)

    def validate_question(self, value):
        value = value.strip()
        if len(value) < 10:
            raise serializers.ValidationError("Questions must contain at least 10 characters.")
        return value


class CampaignQuestionModerationSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=(CampaignQuestion.Status.APPROVED, CampaignQuestion.Status.REJECTED)
    )
    answer = serializers.CharField(required=False, allow_blank=True, max_length=3000)
    moderation_note = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    def validate(self, attrs):
        status_value = attrs["status"]
        answer = attrs.get("answer", "").strip()
        note = attrs.get("moderation_note", "").strip()
        if status_value == CampaignQuestion.Status.APPROVED and len(answer) < 5:
            raise serializers.ValidationError({"answer": "An approved question requires a useful answer."})
        if status_value == CampaignQuestion.Status.REJECTED and len(note) < 5:
            raise serializers.ValidationError({"moderation_note": "A rejection note is required."})
        attrs["answer"] = answer
        attrs["moderation_note"] = note
        return attrs


class CampaignImpactUpdateSerializer(serializers.ModelSerializer):
    attachments = serializers.SerializerMethodField()
    attachment_file = serializers.FileField(write_only=True, required=False)
    attachment_type = serializers.ChoiceField(
        choices=CampaignImpactAttachment.AttachmentType.choices,
        write_only=True,
        required=False,
    )
    attachment_caption = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        max_length=255,
    )
    attachment_is_public = serializers.BooleanField(write_only=True, required=False)
    attachment_consent_status = serializers.ChoiceField(
        choices=CampaignImpactAttachment.ConsentStatus.choices,
        write_only=True,
        required=False,
    )
    attachment_consent_reference = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        max_length=255,
    )

    class Meta:
        model = CampaignImpactUpdate
        fields = (
            "id",
            "campaign",
            "title",
            "description",
            "milestone_label",
            "milestone_percent",
            "amount_spent",
            "is_published",
            "published_at",
            "attachments",
            "attachment_file",
            "attachment_type",
            "attachment_caption",
            "attachment_is_public",
            "attachment_consent_status",
            "attachment_consent_reference",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "campaign",
            "published_at",
            "attachments",
            "created_at",
            "updated_at",
        )

    def validate_milestone_percent(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError("Milestone progress must be 0 to 100.")
        return value

    def validate(self, attrs):
        uploaded_file = attrs.get("attachment_file")
        if not uploaded_file:
            return attrs

        attachment_type = attrs.get(
            "attachment_type",
            CampaignImpactAttachment.AttachmentType.PHOTO,
        )
        consent_status = attrs.get(
            "attachment_consent_status",
            CampaignImpactAttachment.ConsentStatus.PENDING
            if attachment_type == CampaignImpactAttachment.AttachmentType.PHOTO
            else CampaignImpactAttachment.ConsentStatus.NOT_REQUIRED,
        )
        consent_reference = attrs.get("attachment_consent_reference", "").strip()
        requested_public = attrs.get("attachment_is_public")
        if attachment_type == CampaignImpactAttachment.AttachmentType.PHOTO:
            if consent_status == CampaignImpactAttachment.ConsentStatus.CONFIRMED and len(consent_reference) < 3:
                raise serializers.ValidationError(
                    {"attachment_consent_reference": "Add a consent reference before publishing a beneficiary photo."}
                )
            if requested_public and consent_status != CampaignImpactAttachment.ConsentStatus.CONFIRMED:
                raise serializers.ValidationError(
                    {"attachment_is_public": "Beneficiary photo consent must be confirmed before publishing."}
                )
            attrs["attachment_is_public"] = (
                consent_status == CampaignImpactAttachment.ConsentStatus.CONFIRMED
                if requested_public is None
                else requested_public
            )
        else:
            consent_status = CampaignImpactAttachment.ConsentStatus.NOT_REQUIRED
            attrs["attachment_is_public"] = False
        attrs["attachment_consent_status"] = consent_status
        attrs["attachment_consent_reference"] = consent_reference
        try:
            if attachment_type == CampaignImpactAttachment.AttachmentType.PHOTO:
                validate_image_file(uploaded_file, max_size_mb=5)
            else:
                validate_document_file(uploaded_file, max_size_mb=10)
        except ValueError as error:
            raise serializers.ValidationError({"attachment_file": str(error)}) from error
        return attrs

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_attachments(self, obj) -> list[dict]:
        request = self.context.get("request")
        user = getattr(request, "user", None)
        queryset = obj.attachments.all()
        is_owner_or_reviewer = (
            user
            and user.is_authenticated
            and (
                user == obj.campaign.charity.user
                or getattr(user, "role", None)
                in {"SUPERADMIN", "VERIFICATION_OFFICER"}
            )
        )
        if not is_owner_or_reviewer:
            queryset = queryset.filter(is_public=True)
        return CampaignImpactAttachmentSerializer(
            queryset,
            many=True,
            context=self.context,
        ).data

    def create(self, validated_data):
        request = self.context["request"]
        campaign = self.context["campaign"]
        uploaded_file = validated_data.pop("attachment_file", None)
        attachment_type = validated_data.pop(
            "attachment_type",
            CampaignImpactAttachment.AttachmentType.PHOTO,
        )
        attachment_caption = validated_data.pop("attachment_caption", "")
        attachment_is_public = validated_data.pop(
            "attachment_is_public",
            False,
        )
        attachment_consent_status = validated_data.pop(
            "attachment_consent_status",
            CampaignImpactAttachment.ConsentStatus.NOT_REQUIRED,
        )
        attachment_consent_reference = validated_data.pop(
            "attachment_consent_reference",
            "",
        )
        update = CampaignImpactUpdate.objects.create(
            campaign=campaign,
            created_by=request.user,
            **validated_data,
        )
        if uploaded_file:
            CampaignImpactAttachment.objects.create(
                impact_update=update,
                uploaded_by=request.user,
                attachment_type=attachment_type,
                file=uploaded_file,
                caption=attachment_caption,
                is_public=attachment_is_public,
                consent_status=attachment_consent_status,
                consent_reference=attachment_consent_reference,
            )
        return update


class CampaignImpactAttachmentUploadSerializer(serializers.ModelSerializer):
    consent_status = serializers.ChoiceField(
        choices=CampaignImpactAttachment.ConsentStatus.choices,
        required=False,
    )
    consent_reference = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        max_length=255,
    )
    class Meta:
        model = CampaignImpactAttachment
        fields = (
            "id",
            "attachment_type",
            "file",
            "caption",
            "is_public",
            "consent_status",
            "consent_reference",
        )
        read_only_fields = ("id",)

    def validate(self, attrs):
        uploaded_file = attrs.get("file")
        if not uploaded_file:
            return attrs
        attachment_type = attrs.get("attachment_type")
        consent_status = attrs.get(
            "consent_status",
            CampaignImpactAttachment.ConsentStatus.PENDING
            if attachment_type == CampaignImpactAttachment.AttachmentType.PHOTO
            else CampaignImpactAttachment.ConsentStatus.NOT_REQUIRED,
        )
        requested_public = attrs.get("is_public")
        if attachment_type == CampaignImpactAttachment.AttachmentType.PHOTO:
            if requested_public and consent_status != CampaignImpactAttachment.ConsentStatus.CONFIRMED:
                raise serializers.ValidationError(
                    {"is_public": "Beneficiary photo consent must be confirmed before publishing."}
                )
            attrs["is_public"] = (
                consent_status == CampaignImpactAttachment.ConsentStatus.CONFIRMED
                if requested_public is None
                else requested_public
            )
        else:
            attrs["consent_status"] = CampaignImpactAttachment.ConsentStatus.NOT_REQUIRED
            attrs["is_public"] = False
        try:
            if attachment_type == CampaignImpactAttachment.AttachmentType.PHOTO:
                validate_image_file(uploaded_file, max_size_mb=5)
            else:
                validate_document_file(uploaded_file, max_size_mb=10)
        except ValueError as error:
            raise serializers.ValidationError({"file": str(error)}) from error
        return attrs


class MediaTakedownRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = MediaTakedownRequest
        fields = ("reason", "requester_email")

    def validate_reason(self, value):
        reason = value.strip()
        if len(reason) < 10:
            raise serializers.ValidationError(
                "Please describe the media concern in at least 10 characters."
            )
        return reason

    def validate_requester_email(self, value):
        return value.strip().lower()


class MediaTakedownRequestSerializer(serializers.ModelSerializer):
    attachment_type = serializers.CharField(source="attachment.attachment_type", read_only=True)
    attachment_caption = serializers.CharField(source="attachment.caption", read_only=True)
    campaign_id = serializers.IntegerField(source="attachment.impact_update.campaign_id", read_only=True)
    campaign_title = serializers.CharField(source="attachment.impact_update.campaign.title", read_only=True)
    charity_name = serializers.CharField(source="attachment.impact_update.campaign.charity.organization_name", read_only=True)
    requester_user_email = serializers.EmailField(source="requested_by.email", read_only=True, allow_null=True)

    class Meta:
        model = MediaTakedownRequest
        fields = (
            "id",
            "attachment",
            "attachment_type",
            "attachment_caption",
            "campaign_id",
            "campaign_title",
            "charity_name",
            "requested_by",
            "requester_user_email",
            "requester_email",
            "reason",
            "status",
            "reviewed_by",
            "reviewer_note",
            "reviewed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "attachment",
            "attachment_type",
            "attachment_caption",
            "campaign_id",
            "campaign_title",
            "charity_name",
            "requested_by",
            "requester_user_email",
            "reviewed_by",
            "reviewed_at",
            "created_at",
            "updated_at",
        )

    def validate_reviewer_note(self, value):
        return value.strip()

    def validate(self, attrs):
        status_value = attrs.get("status", self.instance.status if self.instance else None)
        reviewer_note = attrs.get(
            "reviewer_note",
            self.instance.reviewer_note if self.instance else "",
        ).strip()
        if status_value in {
            MediaTakedownRequest.Status.REMOVED,
            MediaTakedownRequest.Status.DISMISSED,
        } and len(reviewer_note) < 5:
            raise serializers.ValidationError(
                {"reviewer_note": "A note is required for a final takedown decision."}
            )
        return attrs


class CharityRejectionSerializer(serializers.Serializer):
    rejection_reason = serializers.CharField(
        required=True,
        allow_blank=False,
        max_length=1000,
    )


class CharityDashboardSerializer(serializers.ModelSerializer):
    total_campaigns = serializers.IntegerField(read_only=True)
    active_campaigns = serializers.IntegerField(read_only=True)
    pending_campaigns = serializers.IntegerField(read_only=True)

    class Meta:
        model = CharityOrganization
        fields = (
            "id",
            "organization_name",
            "verification_status",
            "is_verified",
            "is_blocked",
            "can_receive_donations",
            "total_received_amount",
            "total_campaigns",
            "active_campaigns",
            "pending_campaigns",
            "created_at",
        )


class CharityFinancialStatementSerializer(serializers.ModelSerializer):
    charity_name = serializers.CharField(
        source="charity.organization_name", read_only=True
    )

    class Meta:
        model = CharityFinancialStatement
        fields = (
            "id",
            "charity",
            "charity_name",
            "financial_year",
            "statement_type",
            "total_received",
            "total_spent",
            "closing_balance",
            "narrative",
            "is_published",
            "published_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "charity",
            "charity_name",
            "is_published",
            "published_at",
            "created_at",
            "updated_at",
        )

    def validate_financial_year(self, value):
        value = value.strip()
        if len(value) != 7 or value[4] != "-" or not value[:4].isdigit() or not value[5:].isdigit():
            raise serializers.ValidationError("Use an Indian financial year such as 2025-26.")
        return value

    def validate(self, attrs):
        for field in ("total_received", "total_spent", "closing_balance"):
            if attrs.get(field, getattr(self.instance, field, 0)) < 0:
                raise serializers.ValidationError({field: "Amount cannot be negative."})
        return attrs


class CharityCampaignSerializer(serializers.ModelSerializer):
    charity_name = serializers.CharField(
        source="charity.organization_name",
        read_only=True,
    )

    received_amount = serializers.DecimalField(
        source="collected_amount",
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )

    is_active = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    impact_updates = serializers.SerializerMethodField()
    is_subscribed = serializers.SerializerMethodField()
    share_url = serializers.SerializerMethodField()
    share_image_url = serializers.SerializerMethodField()
    faqs = serializers.SerializerMethodField()
    donor_questions = serializers.SerializerMethodField()

    class Meta:
        model = CharityCampaign
        fields = (
            "id",
            "charity",
            "charity_name",
            "title",
            "description",
            "goal_amount",
            "collected_amount",
            "received_amount",
            "progress_percentage",
            "start_date",
            "end_date",
            "image",
            "status",
            "is_active",
            "is_public",
            "impact_updates",
            "is_subscribed",
            "share_url",
            "share_image_url",
            "faqs",
            "donor_questions",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "charity",
            "charity_name",
            "collected_amount",
            "received_amount",
            "progress_percentage",
            "status",
            "is_active",
            "is_public",
            "impact_updates",
            "is_subscribed",
            "share_url",
            "share_image_url",
            "faqs",
            "donor_questions",
            "created_at",
            "updated_at",
        )

    def get_is_active(self, obj) -> bool:
        return obj.status == CharityCampaign.CampaignStatus.ACTIVE

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_impact_updates(self, obj) -> list[dict]:
        updates = obj.impact_updates.filter(is_published=True).prefetch_related(
            "attachments"
        )
        return CampaignImpactUpdateSerializer(
            updates,
            many=True,
            context=self.context,
        ).data

    @extend_schema_field(bool)
    def get_is_subscribed(self, obj) -> bool:
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        return CampaignUpdateSubscription.objects.filter(
            user=user,
            campaign=obj,
        ).exists()

    @extend_schema_field(str)
    def get_share_url(self, obj) -> str:
        return f"{settings.FRONTEND_BASE_URL.rstrip('/')}/campaigns/{obj.id}"

    @extend_schema_field(str)
    def get_share_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.image.url) if request else obj.image.url

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_faqs(self, obj) -> list[dict]:
        return PublicCampaignFAQSerializer(
            obj.faqs.filter(is_published=True),
            many=True,
            context=self.context,
        ).data

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_donor_questions(self, obj) -> list[dict]:
        return PublicCampaignQuestionSerializer(
            obj.donor_questions.filter(status=CampaignQuestion.Status.APPROVED),
            many=True,
            context=self.context,
        ).data

    def validate(self, attrs):
        instance = self.instance
        goal_amount = attrs.get("goal_amount", instance.goal_amount if instance else None)
        start_date = attrs.get("start_date", instance.start_date if instance else None)
        end_date = attrs.get("end_date", instance.end_date if instance else None)

        if goal_amount is not None and goal_amount <= 0:
            raise serializers.ValidationError(
                {"goal_amount": "Campaign goal must be greater than zero."}
            )
        if instance and goal_amount is not None and goal_amount < instance.collected_amount:
            raise serializers.ValidationError(
                {"goal_amount": "Campaign goal cannot be lower than the amount already collected."}
            )
        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": "End date must be on or after the start date."}
            )
        return attrs

    def validate_image(self, value):
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Campaign image cannot be greater than 5 MB."
            )

        filename = value.name.lower()
        if not filename.endswith((".jpg", ".jpeg", ".png", ".webp")):
            raise serializers.ValidationError(
                "Campaign images must be JPG, JPEG, PNG, or WEBP files."
            )

        return value

    def get_progress_percentage(self, obj) -> int:
        goal_amount = obj.goal_amount or 0
        collected_amount = obj.collected_amount or 0

        if goal_amount <= 0:
            return 0

        percentage = (collected_amount / goal_amount) * 100
        return min(round(percentage), 100)


class CampaignContentReportCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignContentReport
        fields = ("reason", "details")

    def validate_details(self, value):
        details = value.strip()
        if len(details) < 10:
            raise serializers.ValidationError(
                "Please provide at least 10 characters describing the concern."
            )
        return details


class CampaignContentReportSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source="campaign.title", read_only=True)
    charity_name = serializers.CharField(
        source="campaign.charity.organization_name",
        read_only=True,
    )
    reporter_email = serializers.EmailField(
        source="reported_by.email",
        read_only=True,
        allow_null=True,
    )
    reviewer_email = serializers.EmailField(
        source="reviewed_by.email",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = CampaignContentReport
        fields = (
            "id",
            "campaign",
            "campaign_title",
            "charity_name",
            "reported_by",
            "reporter_email",
            "reason",
            "details",
            "status",
            "reviewed_by",
            "reviewer_email",
            "reviewer_note",
            "reviewed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "campaign",
            "campaign_title",
            "charity_name",
            "reported_by",
            "reporter_email",
            "reviewed_by",
            "reviewer_email",
            "reviewed_at",
            "created_at",
            "updated_at",
        )

    def validate_reviewer_note(self, value):
        return value.strip()

    def validate(self, attrs):
        status_value = attrs.get("status", self.instance.status if self.instance else None)
        reviewer_note = attrs.get(
            "reviewer_note",
            self.instance.reviewer_note if self.instance else "",
        ).strip()
        if status_value in {
            CampaignContentReport.Status.ACTIONED,
            CampaignContentReport.Status.DISMISSED,
        } and len(reviewer_note) < 5:
            raise serializers.ValidationError(
                {"reviewer_note": "A moderation note is required for a final decision."}
            )
        return attrs


class CampaignUpdateSubscriptionSerializer(serializers.ModelSerializer):
    campaign_id = serializers.IntegerField(write_only=True)
    campaign_title = serializers.CharField(source="campaign.title", read_only=True)
    charity_name = serializers.CharField(
        source="campaign.charity.organization_name",
        read_only=True,
    )
    subscribed = serializers.SerializerMethodField()

    class Meta:
        model = CampaignUpdateSubscription
        fields = (
            "id",
            "campaign",
            "campaign_id",
            "campaign_title",
            "charity_name",
            "subscribed",
            "notify_push",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "campaign",
            "campaign_title",
            "charity_name",
            "subscribed",
            "created_at",
            "updated_at",
        )

    @extend_schema_field(bool)
    def get_subscribed(self, obj) -> bool:
        return True

    def validate_campaign_id(self, value):
        is_public = CharityCampaign.objects.filter(
            pk=value,
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
            charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            charity__is_verified=True,
            charity__is_blocked=False,
        ).exists()
        if not is_public:
            raise serializers.ValidationError(
                "Only active, verified public campaigns can be followed."
            )
        return value

    def create(self, validated_data):
        user = self.context["request"].user
        campaign_id = validated_data.pop("campaign_id")
        subscription, _ = CampaignUpdateSubscription.objects.update_or_create(
            user=user,
            campaign_id=campaign_id,
            defaults=validated_data,
        )
        return subscription
