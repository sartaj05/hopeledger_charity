from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.fraud.models import (
    FraudAlert,
    FraudAppeal,
    FraudCaseNote,
    FraudRiskProfile,
    FraudRule,
    SettlementHold,
    SettlementHoldAppeal,
)


class FraudCaseNoteSerializer(serializers.ModelSerializer):
    author_email = serializers.EmailField(source="author.email", read_only=True)

    class Meta:
        model = FraudCaseNote
        fields = (
            "id",
            "alert",
            "author",
            "author_email",
            "note",
            "is_internal",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "alert", "author", "author_email", "created_at", "updated_at")


class FraudAppealSerializer(serializers.ModelSerializer):
    submitted_by_email = serializers.EmailField(
        source="submitted_by.email", read_only=True
    )
    reviewed_by_email = serializers.EmailField(
        source="reviewed_by.email", read_only=True
    )

    class Meta:
        model = FraudAppeal
        fields = (
            "id",
            "alert",
            "submitted_by",
            "submitted_by_email",
            "reason",
            "status",
            "reviewed_by",
            "reviewed_by_email",
            "reviewed_at",
            "response",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "alert",
            "submitted_by",
            "submitted_by_email",
            "status",
            "reviewed_by",
            "reviewed_by_email",
            "reviewed_at",
            "response",
            "created_at",
            "updated_at",
        )


class FraudAppealReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=(FraudAppeal.Status.UNDER_REVIEW, FraudAppeal.Status.UPHELD, FraudAppeal.Status.DISMISSED)
    )
    response = serializers.CharField(required=False, allow_blank=True, max_length=2000)


class FraudRuleSerializer(serializers.ModelSerializer):
    updated_by_email = serializers.EmailField(
        source="updated_by.email", read_only=True
    )

    class Meta:
        model = FraudRule
        fields = (
            "id",
            "rule_code",
            "name",
            "description",
            "alert_type",
            "enabled",
            "amount_threshold",
            "count_threshold",
            "lookback_hours",
            "lookback_minutes",
            "severity",
            "risk_score",
            "updated_by",
            "updated_by_email",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "rule_code",
            "name",
            "description",
            "alert_type",
            "updated_by",
            "updated_by_email",
            "created_at",
            "updated_at",
        )

    def validate_amount_threshold(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Amount threshold cannot be negative.")
        return value

    def validate_risk_score(self, value):
        if not 0 <= value <= 100:
            raise serializers.ValidationError("Risk score must be between 0 and 100.")
        return value


class FraudCaseNoteCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = FraudCaseNote
        fields = ("note", "is_internal")


class FraudAlertListSerializer(serializers.ModelSerializer):
    risk_band = serializers.CharField(read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    transaction_id = serializers.CharField(
        source="donation.transaction_id",
        read_only=True,
    )
    donation_amount = serializers.DecimalField(
        source="donation.amount",
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )
    donation_type = serializers.CharField(
        source="donation.donation_type",
        read_only=True,
    )
    receiver_name = serializers.CharField(
        source="donation.receiver_name",
        read_only=True,
    )

    class Meta:
        model = FraudAlert
        fields = (
            "id",
            "alert_type",
            "severity",
            "status",
            "title",
            "description",
            "risk_score",
            "risk_band",
            "user",
            "user_email",
            "username",
            "donation",
            "transaction_id",
            "donation_amount",
            "donation_type",
            "receiver_name",
            "metadata",
            "reviewed_by",
            "reviewed_at",
            "resolved_by",
            "resolved_at",
            "resolution_note",
            "created_at",
            "updated_at",
        )


class FraudAlertDetailSerializer(FraudAlertListSerializer):
    case_notes = FraudCaseNoteSerializer(many=True, read_only=True)
    appeals = FraudAppealSerializer(many=True, read_only=True)

    class Meta(FraudAlertListSerializer.Meta):
        fields = FraudAlertListSerializer.Meta.fields + ("case_notes", "appeals")


class FraudResolveSerializer(serializers.Serializer):
    resolution_note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=1000,
    )
    false_positive = serializers.BooleanField(default=False)


class SettlementHoldSerializer(serializers.ModelSerializer):
    donor_email = serializers.EmailField(source="donor.email", read_only=True)
    transaction_id = serializers.CharField(
        source="donation.transaction_id",
        read_only=True,
    )

    class Meta:
        model = SettlementHold
        fields = (
            "id",
            "donation",
            "transaction_id",
            "donor",
            "donor_email",
            "risk_profile",
            "risk_score",
            "reason",
            "signals",
            "status",
            "reviewed_by",
            "reviewed_at",
            "review_note",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class FraudRiskProfileSerializer(serializers.ModelSerializer):
    donor_email = serializers.EmailField(source="donor.email", read_only=True)
    username = serializers.CharField(source="donor.username", read_only=True)
    risk_band = serializers.CharField(read_only=True)
    active_holds = serializers.SerializerMethodField()

    class Meta:
        model = FraudRiskProfile
        fields = (
            "id",
            "donor",
            "donor_email",
            "username",
            "risk_score",
            "risk_band",
            "status",
            "active_signal_count",
            "signal_summary",
            "last_scanned_at",
            "active_holds",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_active_holds(self, obj) -> list[dict]:
        holds = obj.settlement_holds.filter(
            status__in=[SettlementHold.Status.ACTIVE, SettlementHold.Status.CONFIRMED]
        )
        return SettlementHoldSerializer(holds, many=True).data


class SettlementHoldReviewSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=("RELEASE", "CONFIRM"))
    review_note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000,
    )


class SettlementHoldAppealSerializer(serializers.ModelSerializer):
    submitted_by_email = serializers.EmailField(
        source="submitted_by.email", read_only=True
    )
    reviewed_by_email = serializers.EmailField(
        source="reviewed_by.email", read_only=True
    )
    donation_id = serializers.IntegerField(source="hold.donation_id", read_only=True)

    class Meta:
        model = SettlementHoldAppeal
        fields = (
            "id",
            "hold",
            "donation_id",
            "submitted_by",
            "submitted_by_email",
            "reason",
            "status",
            "reviewed_by",
            "reviewed_by_email",
            "reviewed_at",
            "response",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "hold",
            "donation_id",
            "submitted_by",
            "submitted_by_email",
            "status",
            "reviewed_by",
            "reviewed_by_email",
            "reviewed_at",
            "response",
            "created_at",
            "updated_at",
        )


class SettlementHoldAppealReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=(
            SettlementHoldAppeal.Status.UNDER_REVIEW,
            SettlementHoldAppeal.Status.UPHELD,
            SettlementHoldAppeal.Status.DISMISSED,
        )
    )
    response = serializers.CharField(required=False, allow_blank=True, max_length=2000)
