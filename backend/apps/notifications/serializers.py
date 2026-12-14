from rest_framework import serializers

from apps.notifications.models import Notification, NotificationTemplate, PushDevice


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


class NotificationTemplateSerializer(serializers.ModelSerializer):
    notification_type_label = serializers.CharField(
        source="get_notification_type_display",
        read_only=True,
    )
    updated_by_email = serializers.EmailField(
        source="updated_by.email",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = NotificationTemplate
        fields = (
            "id",
            "notification_type",
            "notification_type_label",
            "title_template",
            "message_template",
            "is_active",
            "updated_by",
            "updated_by_email",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "notification_type_label",
            "updated_by",
            "updated_by_email",
            "created_at",
            "updated_at",
        )

    def validate_title_template(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Notification title cannot be empty.")
        return value

    def validate_message_template(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Notification message cannot be empty.")
        return value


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
