from rest_framework import serializers

from apps.notifications.models import Notification, PushDevice


class NotificationSerializer(serializers.ModelSerializer):
    recipient_email = serializers.EmailField(source="recipient.email", read_only=True)
    notification_type_label = serializers.CharField(
        source="get_notification_type_display",
        read_only=True,
    )

    class Meta:
        model = Notification
        fields = (
            "id",
            "recipient",
            "recipient_email",
            "notification_type",
            "notification_type_label",
            "title",
            "message",
            "target_model",
            "target_id",
            "target_url",
            "is_read",
            "read_at",
            "metadata",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class PushDeviceSerializer(serializers.ModelSerializer):
    token = serializers.CharField(write_only=True, trim_whitespace=True)

    class Meta:
        model = PushDevice
        fields = (
            "id",
            "token",
            "platform",
            "app_version",
            "locale",
            "is_active",
            "last_seen_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "is_active",
            "last_seen_at",
            "created_at",
            "updated_at",
        )

    def validate_token(self, value):
        token = value.strip()
        if not token:
            raise serializers.ValidationError("A device token is required.")
        return token


class PushDeviceUnregisterSerializer(serializers.Serializer):
    token = serializers.CharField(trim_whitespace=True)

    def validate_token(self, value):
        token = value.strip()
        if not token:
            raise serializers.ValidationError("A device token is required.")
        return token
