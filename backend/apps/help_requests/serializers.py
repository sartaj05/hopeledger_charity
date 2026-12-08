from django.urls import reverse
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.models import User

from .models import HelpRequest, HelpRequestDocument


class HelpRequestDocumentSerializer(serializers.ModelSerializer):
    uploaded_by_email = serializers.EmailField(
        source="uploaded_by.email",
        read_only=True,
    )
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = HelpRequestDocument
        fields = (
            "id",
            "help_request",
            "document_type",
            "title",
            "download_url",
            "uploaded_by",
            "uploaded_by_email",
            "is_verified",
            "created_at",
            "updated_at",
        )

    @extend_schema_field(str)
    def get_download_url(self, obj) -> str:
        request = self.context.get("request")
        path = reverse(
            "help_requests:download_help_request_document",
            kwargs={"pk": obj.help_request_id, "document_id": obj.id},
        )
        return request.build_absolute_uri(path) if request else path
        read_only_fields = (
            "id",
            "help_request",
            "uploaded_by",
            "uploaded_by_email",
            "is_verified",
            "created_at",
            "updated_at",
        )


class HelpRequestCreateSerializer(serializers.ModelSerializer):
    documents = HelpRequestDocumentSerializer(many=True, read_only=True)

    class Meta:
        model = HelpRequest
        fields = (
            "id",
            "full_name",
            "beneficiary_relationship",
            "phone_number",
            "city",
            "state",
            "pincode",
            "category",
            "title",
            "reason",
            "business_type",
            "business_plan",
            "equipment_needed",
            "expected_monthly_income",
            "beneficiary_skills",
            "beneficiary_consent",
            "required_amount",
            "received_amount",
            "verification_status",
            "is_public",
            "is_urgent",
            "is_blocked",
            "documents",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "received_amount",
            "verification_status",
            "is_public",
            "is_blocked",
            "documents",
            "created_at",
            "updated_at",
        )

    def validate_required_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Required amount must be greater than zero."
            )

        if value > 10000000:
            raise serializers.ValidationError(
                "Required amount is too high for one request."
            )

        return value

    def validate(self, attrs):
        request = self.context.get("request")
        user = request.user if request else None

        if not user or not user.is_authenticated:
            raise serializers.ValidationError("Authentication is required.")

        if user.role != User.UserRole.NORMAL_USER:
            raise serializers.ValidationError(
                "Only normal users can create help requests."
            )

        if user.is_blocked:
            raise serializers.ValidationError(
                "Blocked users cannot create help requests."
            )

        if attrs.get("category") in {HelpRequest.RequestCategory.BUSINESS, HelpRequest.RequestCategory.LIVELIHOOD}:
            required_fields = {
                "business_type": "Business or livelihood type is required.",
                "business_plan": "A clear business or livelihood plan is required.",
                "equipment_needed": "Required equipment or support is required.",
                "beneficiary_skills": "Beneficiary skills are required.",
            }
            errors = {
                field: message
                for field, message in required_fields.items()
                if not str(attrs.get(field, "")).strip()
            }
            if not attrs.get("beneficiary_consent"):
                errors["beneficiary_consent"] = "Beneficiary consent is required."
            if errors:
                raise serializers.ValidationError(errors)

        return attrs

    def create(self, validated_data):
        request = self.context["request"]

        return HelpRequest.objects.create(
            requester=request.user,
            **validated_data,
        )


class HelpRequestListSerializer(serializers.ModelSerializer):
    requester_email = serializers.EmailField(
        source="requester.email",
        read_only=True,
    )
    remaining_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )
    funding_percentage = serializers.FloatField(read_only=True)
    can_receive_donations = serializers.BooleanField(read_only=True)

    class Meta:
        model = HelpRequest
        fields = (
            "id",
            "requester_email",
            "full_name",
            "beneficiary_relationship",
            "city",
            "state",
            "category",
            "title",
            "reason",
            "business_type",
            "business_plan",
            "equipment_needed",
            "expected_monthly_income",
            "beneficiary_skills",
            "beneficiary_consent",
            "required_amount",
            "received_amount",
            "remaining_amount",
            "funding_percentage",
            "verification_status",
            "is_public",
            "is_urgent",
            "is_blocked",
            "can_receive_donations",
            "created_at",
            "updated_at",
        )


class HelpRequestDetailSerializer(serializers.ModelSerializer):
    requester_email = serializers.EmailField(
        source="requester.email",
        read_only=True,
    )
    verified_by_email = serializers.EmailField(
        source="verified_by.email",
        read_only=True,
    )
    documents = HelpRequestDocumentSerializer(many=True, read_only=True)
    remaining_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )
    funding_percentage = serializers.FloatField(read_only=True)
    can_receive_donations = serializers.BooleanField(read_only=True)

    class Meta:
        model = HelpRequest
        fields = (
            "id",
            "requester",
            "requester_email",
            "full_name",
            "beneficiary_relationship",
            "phone_number",
            "city",
            "state",
            "pincode",
            "category",
            "title",
            "reason",
            "business_type",
            "business_plan",
            "equipment_needed",
            "expected_monthly_income",
            "beneficiary_skills",
            "beneficiary_consent",
            "required_amount",
            "received_amount",
            "remaining_amount",
            "funding_percentage",
            "verification_status",
            "is_public",
            "is_urgent",
            "is_blocked",
            "verified_by",
            "verified_by_email",
            "verified_at",
            "rejection_reason",
            "can_receive_donations",
            "documents",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "requester",
            "requester_email",
            "received_amount",
            "remaining_amount",
            "funding_percentage",
            "verification_status",
            "is_public",
            "is_blocked",
            "verified_by",
            "verified_by_email",
            "verified_at",
            "rejection_reason",
            "can_receive_donations",
            "documents",
            "created_at",
            "updated_at",
        )


class HelpRequestDocumentUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = HelpRequestDocument
        fields = (
            "id",
            "document_type",
            "title",
            "file",
            "created_at",
        )
        read_only_fields = (
            "id",
            "created_at",
        )

    def validate_file(self, value):
        max_size_mb = 5
        max_size_bytes = max_size_mb * 1024 * 1024

        if value.size > max_size_bytes:
            raise serializers.ValidationError(
                f"File size cannot be greater than {max_size_mb} MB."
            )

        allowed_extensions = [".pdf", ".jpg", ".jpeg", ".png"]
        file_name = value.name.lower()

        if not any(file_name.endswith(ext) for ext in allowed_extensions):
            raise serializers.ValidationError(
                "Only PDF, JPG, JPEG, and PNG files are allowed."
            )

        return value

    def to_representation(self, instance):
        return HelpRequestDocumentSerializer(instance, context=self.context).data


class HelpRequestApprovalSerializer(serializers.Serializer):
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
    )


class HelpRequestVerificationSerializer(serializers.Serializer):
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
    )


class HelpRequestRejectionSerializer(serializers.Serializer):
    rejection_reason = serializers.CharField(
        required=True,
        allow_blank=False,
        max_length=1000,
    )
