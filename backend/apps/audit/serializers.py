from rest_framework import serializers

from apps.audit.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True)
    actor_username = serializers.CharField(source="actor.username", read_only=True)
    action_label = serializers.CharField(source="get_action_type_display", read_only=True)
    severity_label = serializers.CharField(source="get_severity_display", read_only=True)

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "actor",
            "actor_email",
            "actor_username",
            "action_type",
            "action_label",
            "severity",
            "severity_label",
            "target_model",
            "target_id",
            "target_display",
            "message",
            "ip_address",
            "user_agent",
            "metadata",
            "created_at",
            "updated_at",
        )