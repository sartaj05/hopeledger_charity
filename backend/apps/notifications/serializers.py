from rest_framework import serializers

from apps.notifications.models import Notification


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