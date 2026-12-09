import re

from django.urls import reverse
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.models import User
from apps.common.file_validation import validate_document_file

from .models import (
    CharityCampaign,
    CharityOrganization,
    CharityVerificationDocument,
    SavedCharity,
)


class CharityOrganizationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CharityOrganization
        fields = (
            "id",
            "organization_name",
            "registration_number",
            "pan_number",
            "ngo_darpan_id",
            "tax_approval_number",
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

    def get_is_saved(self, obj):
        saved = self._saved_record(obj)
        return saved is not None

    def get_is_favorite(self, obj):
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

    def get_is_saved(self, obj):
        saved = self._saved_record(obj)
        return saved is not None

    def get_is_favorite(self, obj):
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
            "ngo_darpan_id",
            "tax_approval_number",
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
            "created_at",
            "updated_at",
        )

    def get_is_active(self, obj) -> bool:
        return obj.status == CharityCampaign.CampaignStatus.ACTIVE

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
