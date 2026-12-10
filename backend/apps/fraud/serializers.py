from rest_framework import serializers

from apps.fraud.models import FraudAlert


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
    class Meta(FraudAlertListSerializer.Meta):
        fields = FraudAlertListSerializer.Meta.fields


class FraudResolveSerializer(serializers.Serializer):
    resolution_note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=1000,
    )
    false_positive = serializers.BooleanField(default=False)
