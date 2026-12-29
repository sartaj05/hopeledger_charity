from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Incident, IncidentEscalation, LaunchReadinessEvidence


class LaunchReadinessEvidenceSerializer(serializers.ModelSerializer):
    signature_valid = serializers.SerializerMethodField()
    recorded_by_email = serializers.EmailField(source="recorded_by.email", read_only=True)

    class Meta:
        model = LaunchReadinessEvidence
        fields = (
            "id",
            "environment",
            "status",
            "report",
            "git_revision",
            "report_digest",
            "signature",
            "signature_valid",
            "captured_at",
            "recorded_by",
            "recorded_by_email",
            "created_at",
        )
        read_only_fields = (
            "id",
            "report_digest",
            "signature",
            "signature_valid",
            "captured_at",
            "recorded_by",
            "recorded_by_email",
            "created_at",
        )

    @extend_schema_field(bool)
    def get_signature_valid(self, obj) -> bool:
        return obj.has_valid_signature()

    def validate_report(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Readiness report must be a JSON object.")
        return value


class IncidentSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(source="owner.email", read_only=True)
    severity_label = serializers.CharField(source="get_severity_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    escalation_count = serializers.SerializerMethodField()

    class Meta:
        model = Incident
        fields = (
            "id",
            "incident_key",
            "title",
            "summary",
            "severity",
            "severity_label",
            "status",
            "status_label",
            "runbook_url",
            "runbook_steps",
            "owner",
            "owner_email",
            "detected_at",
            "acknowledged_at",
            "resolved_at",
            "resolution_note",
            "escalation_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "owner",
            "owner_email",
            "severity_label",
            "status_label",
            "detected_at",
            "acknowledged_at",
            "resolved_at",
            "escalation_count",
            "created_at",
            "updated_at",
        )

    @extend_schema_field(int)
    def get_escalation_count(self, obj) -> int:
        return obj.escalations.count()

    def validate_runbook_steps(self, value):
        if not isinstance(value, list) or len(value) > 20:
            raise serializers.ValidationError("Runbook steps must be a list of at most 20 items.")
        if any(not isinstance(step, str) or len(step) > 500 for step in value):
            raise serializers.ValidationError("Each runbook step must be a short string.")
        return value


class IncidentEscalationSerializer(serializers.ModelSerializer):
    escalated_by_email = serializers.EmailField(
        source="escalated_by.email", read_only=True
    )
    channel_label = serializers.CharField(source="get_channel_display", read_only=True)

    class Meta:
        model = IncidentEscalation
        fields = (
            "id",
            "incident",
            "level",
            "channel",
            "channel_label",
            "target",
            "note",
            "escalated_by",
            "escalated_by_email",
            "escalated_at",
            "created_at",
        )
        read_only_fields = (
            "id",
            "incident",
            "escalated_by",
            "escalated_by_email",
            "channel_label",
            "escalated_at",
            "created_at",
        )

    def validate_level(self, value):
        if not 1 <= value <= 5:
            raise serializers.ValidationError("Escalation level must be between 1 and 5.")
        return value


class DashboardOverviewSerializer(serializers.Serializer):
    total_users = serializers.IntegerField()
    total_normal_users = serializers.IntegerField()
    total_charity_users = serializers.IntegerField()
    total_superadmins = serializers.IntegerField()

    total_charities = serializers.IntegerField()
    approved_charities = serializers.IntegerField()
    pending_charities = serializers.IntegerField()
    pending_charity_accounts = serializers.IntegerField(required=False)
    pending_charity_profiles = serializers.IntegerField(required=False)
    rejected_charities = serializers.IntegerField()

    total_campaigns = serializers.IntegerField(required=False)
    pending_campaigns = serializers.IntegerField(required=False)
    active_campaigns = serializers.IntegerField(required=False)
    rejected_campaigns = serializers.IntegerField(required=False)

    total_help_requests = serializers.IntegerField()
    verified_help_requests = serializers.IntegerField()
    pending_help_requests = serializers.IntegerField()
    rejected_help_requests = serializers.IntegerField()

    total_donations = serializers.IntegerField()
    total_donation_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_help_request_donation_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
    )
    total_charity_donation_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
    )
    total_campaign_donation_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
    )


class PendingApprovalsSerializer(serializers.Serializer):
    pending_charities = serializers.IntegerField()
    pending_charity_accounts = serializers.IntegerField(required=False)
    pending_charity_profiles = serializers.IntegerField(required=False)
    pending_help_requests = serializers.IntegerField()
    pending_campaigns = serializers.IntegerField(required=False)
    total_pending_approvals = serializers.IntegerField()


class UserStatsSerializer(serializers.Serializer):
    total_users = serializers.IntegerField()
    active_users = serializers.IntegerField()
    blocked_users = serializers.IntegerField()
    verified_users = serializers.IntegerField()
    normal_users = serializers.IntegerField()
    charity_users = serializers.IntegerField()
    superadmins = serializers.IntegerField()
    pending_charity_accounts = serializers.IntegerField(required=False)


class DonationStatsSerializer(serializers.Serializer):
    total_donations = serializers.IntegerField()
    successful_donations = serializers.IntegerField()
    pending_donations = serializers.IntegerField()
    failed_donations = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    help_request_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    charity_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    campaign_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
    )
    campaign_donations = serializers.IntegerField(required=False)


class RecentActivitySerializer(serializers.Serializer):
    activity_type = serializers.CharField()
    title = serializers.CharField()
    description = serializers.CharField()
    created_at = serializers.DateTimeField()
