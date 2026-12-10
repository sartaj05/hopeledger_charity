from django.utils import timezone
from rest_framework import serializers

from apps.accounts.models import User

from apps.audit.models import AuditLog, ReviewAssignment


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


class ReviewAssignmentSerializer(serializers.ModelSerializer):
    assigned_to_id = serializers.PrimaryKeyRelatedField(
        source="assigned_to",
        queryset=User.objects.filter(
            role__in=[User.UserRole.SUPERADMIN, User.UserRole.VERIFICATION_OFFICER],
            is_active=True,
        ),
        write_only=True,
        required=False,
        allow_null=True,
    )
    assigned_to_email = serializers.EmailField(
        source="assigned_to.email",
        read_only=True,
    )
    target_type_label = serializers.CharField(
        source="get_target_type_display",
        read_only=True,
    )
    status_label = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )
    target_display = serializers.SerializerMethodField()
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = ReviewAssignment
        validators = []
        fields = (
            "id",
            "target_type",
            "target_type_label",
            "target_id",
            "target_display",
            "assigned_to_id",
            "assigned_to_email",
            "assigned_at",
            "due_at",
            "status",
            "status_label",
            "priority",
            "notes",
            "is_overdue",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "target_display",
            "target_type_label",
            "assigned_to_email",
            "assigned_at",
            "is_overdue",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        target_type = attrs.get(
            "target_type",
            self.instance.target_type if self.instance else None,
        )
        target_id = attrs.get(
            "target_id",
            self.instance.target_id if self.instance else None,
        )
        if self.instance is None and not _pending_target_exists(target_type, target_id):
            raise serializers.ValidationError(
                {"target_id": "The selected record is not pending review."}
            )
        if "assigned_to" in attrs:
            assigned_to = attrs["assigned_to"]
            if assigned_to and not assigned_to.is_active:
                raise serializers.ValidationError(
                    {"assigned_to_id": "The reviewer account is inactive."}
                )
        return attrs

    def create(self, validated_data):
        target_type = validated_data.pop("target_type")
        target_id = validated_data.pop("target_id")
        assigned_to = validated_data.get("assigned_to")
        if assigned_to:
            validated_data["assigned_at"] = timezone.now()
            validated_data.setdefault("status", ReviewAssignment.Status.IN_PROGRESS)
        assignment, _ = ReviewAssignment.objects.update_or_create(
            target_type=target_type,
            target_id=target_id,
            defaults=validated_data,
        )
        return assignment

    def update(self, instance, validated_data):
        if "assigned_to" in validated_data:
            instance.assigned_at = timezone.now() if validated_data["assigned_to"] else None
        return super().update(instance, validated_data)

    def get_target_display(self, obj):
        target = _get_target(obj.target_type, obj.target_id)
        if target is None:
            return f"{obj.target_type_label} #{obj.target_id}"
        return str(target)


def _get_target(target_type, target_id):
    if target_type == ReviewAssignment.TargetType.CHARITY:
        from apps.charities.models import CharityOrganization

        return CharityOrganization.objects.filter(pk=target_id).first()
    if target_type == ReviewAssignment.TargetType.CAMPAIGN:
        from apps.charities.models import CharityCampaign

        return CharityCampaign.objects.filter(pk=target_id).first()
    if target_type == ReviewAssignment.TargetType.HELP_REQUEST:
        from apps.help_requests.models import HelpRequest

        return HelpRequest.objects.filter(pk=target_id).first()
    return None


def _pending_target_exists(target_type, target_id):
    target = _get_target(target_type, target_id)
    if target is None:
        return False
    if target_type == ReviewAssignment.TargetType.CHARITY:
        from apps.charities.models import CharityOrganization

        return target.verification_status == CharityOrganization.VerificationStatus.PENDING
    if target_type == ReviewAssignment.TargetType.CAMPAIGN:
        from apps.charities.models import CharityCampaign

        return target.status == CharityCampaign.CampaignStatus.PENDING
    if target_type == ReviewAssignment.TargetType.HELP_REQUEST:
        from apps.help_requests.models import HelpRequest

        return target.verification_status == HelpRequest.VerificationStatus.PENDING
    return False
