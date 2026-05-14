from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.accounts.models import User
from apps.charities.models import CharityOrganization
from apps.help_requests.models import HelpRequest

from .models import Donation, DonationTransaction, PublicLedgerEntry


class DonationCreateSerializer(serializers.Serializer):
    donation_type = serializers.ChoiceField(
        choices=Donation.DonationType.choices,
    )

    help_request_id = serializers.IntegerField(required=False)
    charity_id = serializers.IntegerField(required=False)

    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("1.00"),
    )

    message = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=1000,
    )

    is_anonymous = serializers.BooleanField(default=False)
    is_public = serializers.BooleanField(default=True)

    def validate(self, attrs):
        request = self.context.get("request")
        user = request.user if request else None

        if not user or not user.is_authenticated:
            raise serializers.ValidationError("Authentication is required.")

        if user.role not in [User.UserRole.NORMAL_USER, User.UserRole.CHARITY]:
            raise serializers.ValidationError(
                "Only normal users and charity users can donate."
            )

        if user.is_blocked:
            raise serializers.ValidationError("Blocked users cannot donate.")

        donation_type = attrs.get("donation_type")
        help_request_id = attrs.get("help_request_id")
        charity_id = attrs.get("charity_id")

        if donation_type == Donation.DonationType.HELP_REQUEST:
            if not help_request_id:
                raise serializers.ValidationError(
                    {"help_request_id": "Help request ID is required."}
                )

            help_request = HelpRequest.objects.filter(id=help_request_id).first()

            if not help_request:
                raise serializers.ValidationError("Help request not found.")

            if not help_request.can_receive_donations:
                raise serializers.ValidationError(
                    "This help request cannot receive donations."
                )

            attrs["help_request"] = help_request
            attrs["charity"] = None

        elif donation_type == Donation.DonationType.CHARITY:
            if not charity_id:
                raise serializers.ValidationError(
                    {"charity_id": "Charity ID is required."}
                )

            charity = CharityOrganization.objects.filter(id=charity_id).first()

            if not charity:
                raise serializers.ValidationError("Charity not found.")

            if not charity.can_receive_donations:
                raise serializers.ValidationError(
                    "This charity cannot receive donations."
                )

            attrs["charity"] = charity
            attrs["help_request"] = None

        return attrs

    def create(self, validated_data):
        request = self.context["request"]

        help_request = validated_data.pop("help_request", None)
        charity = validated_data.pop("charity", None)

        validated_data.pop("help_request_id", None)
        validated_data.pop("charity_id", None)

        with transaction.atomic():
            donation = Donation.objects.create(
                donor=request.user,
                help_request=help_request,
                charity=charity,
                status=Donation.DonationStatus.SUCCESS,
                donated_at=timezone.now(),
                **validated_data,
            )

            DonationTransaction.objects.create(
                donation=donation,
                gateway_provider=DonationTransaction.GatewayProvider.MOCK,
                gateway_payment_id=f"MOCK-{donation.transaction_id}",
                raw_response={
                    "message": "Mock payment marked as successful for development."
                },
                is_verified=True,
                verified_at=timezone.now(),
            )

            if help_request:
                help_request.received_amount += donation.amount
                help_request.save(update_fields=["received_amount", "updated_at"])

            if charity:
                charity.total_received_amount += donation.amount
                charity.save(update_fields=["total_received_amount", "updated_at"])

            donor_display_name = (
                "Anonymous Donor"
                if donation.is_anonymous
                else donation.donor.get_full_name()
                or donation.donor.username
                or donation.donor.email
            )

            PublicLedgerEntry.objects.create(
                donation=donation,
                transaction_id=donation.transaction_id,
                donor_display_name=donor_display_name,
                receiver_display_name=donation.receiver_name,
                donation_type=donation.donation_type,
                amount=donation.amount,
                donated_at=donation.donated_at,
                is_public=donation.is_public,
            )

        return donation


class DonationListSerializer(serializers.ModelSerializer):
    donor_email = serializers.EmailField(source="donor.email", read_only=True)
    receiver_name = serializers.CharField(read_only=True)
    receiver_type = serializers.CharField(read_only=True)

    class Meta:
        model = Donation
        fields = (
            "id",
            "transaction_id",
            "donor_email",
            "donation_type",
            "receiver_name",
            "receiver_type",
            "amount",
            "message",
            "status",
            "donated_at",
            "is_anonymous",
            "is_public",
            "created_at",
        )


class DonationDetailSerializer(serializers.ModelSerializer):
    donor_email = serializers.EmailField(source="donor.email", read_only=True)
    receiver_name = serializers.CharField(read_only=True)
    receiver_type = serializers.CharField(read_only=True)

    class Meta:
        model = Donation
        fields = (
            "id",
            "transaction_id",
            "donor",
            "donor_email",
            "donation_type",
            "help_request",
            "charity",
            "receiver_name",
            "receiver_type",
            "amount",
            "message",
            "status",
            "donated_at",
            "is_anonymous",
            "is_public",
            "created_at",
            "updated_at",
        )


class PublicLedgerEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = PublicLedgerEntry
        fields = (
            "id",
            "transaction_id",
            "donor_display_name",
            "receiver_display_name",
            "donation_type",
            "amount",
            "donated_at",
            "created_at",
        )


class DonationSummarySerializer(serializers.Serializer):
    total_donations = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_help_request_donations = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_charity_donations = serializers.DecimalField(max_digits=12, decimal_places=2)