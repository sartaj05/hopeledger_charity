from rest_framework import serializers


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