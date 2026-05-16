from rest_framework import serializers

from apps.accounts.models import User

from .models import CharityCampaign, CharityOrganization


class CharityOrganizationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CharityOrganization
        fields = (
            "id",
            "organization_name",
            "registration_number",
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

    def validate_registration_number(self, value):
        value = value.strip()

        if CharityOrganization.objects.filter(
            registration_number__iexact=value
        ).exists():
            raise serializers.ValidationError(
                "A charity with this registration number already exists."
            )

        return value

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
    class Meta:
        model = CharityOrganization
        fields = (
            "id",
            "organization_name",
            "registration_number",
            "contact_person_name",
            "contact_email",
            "contact_phone",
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
        )


class CharityOrganizationDetailSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    approved_by_email = serializers.EmailField(
        source="approved_by.email",
        read_only=True,
    )

    class Meta:
        model = CharityOrganization
        fields = (
            "id",
            "user",
            "user_email",
            "organization_name",
            "registration_number",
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


class CharityApprovalSerializer(serializers.Serializer):
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
    )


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

    def get_is_active(self, obj):
        return obj.status == CharityCampaign.CampaignStatus.ACTIVE

    def get_progress_percentage(self, obj):
        goal_amount = obj.goal_amount or 0
        collected_amount = obj.collected_amount or 0

        if goal_amount <= 0:
            return 0

        percentage = (collected_amount / goal_amount) * 100
        return min(round(percentage), 100)