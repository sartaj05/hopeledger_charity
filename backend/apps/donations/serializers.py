from decimal import Decimal
import re

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.accounts.models import User
from apps.charities.models import CharityCampaign, CharityOrganization
from apps.help_requests.models import HelpRequest
from .services import (
    checkout_idempotency_data,
    create_pending_donation,
    create_pending_recurring_donation,
    issue_tax_receipt_if_eligible,
)
from .models import (
    Donation,
    DonationTransaction,
    PublicLedgerEntry,
    RecurringDonation,
    TaxComplianceRecord,
    DonationReminderPreference,
    FCRADonorVerification,
    PaymentDispute,
)


class PaymentDisputeSerializer(serializers.ModelSerializer):
    donor_email = serializers.EmailField(source="donation.donor.email", read_only=True)
    transaction_id = serializers.CharField(source="donation.transaction_id", read_only=True)
    assigned_to_email = serializers.EmailField(source="assigned_to.email", read_only=True)

    class Meta:
        model = PaymentDispute
        fields = (
            "id",
            "donation",
            "donation_transaction",
            "transaction_id",
            "donor_email",
            "gateway_dispute_id",
            "amount",
            "currency",
            "reason",
            "status",
            "response_deadline",
            "raw_payload",
            "assigned_to",
            "assigned_to_email",
            "resolution_note",
            "opened_at",
            "resolved_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "donation",
            "donation_transaction",
            "transaction_id",
            "donor_email",
            "gateway_dispute_id",
            "amount",
            "currency",
            "reason",
            "response_deadline",
            "raw_payload",
            "opened_at",
            "created_at",
            "updated_at",
        )


class PaymentDisputeUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=(
            PaymentDispute.Status.UNDER_REVIEW,
            PaymentDispute.Status.WON,
            PaymentDispute.Status.LOST,
            PaymentDispute.Status.CLOSED,
        )
    )
    resolution_note = serializers.CharField(required=False, allow_blank=True, max_length=2000)

    def validate(self, attrs):
        if attrs["status"] in {
            PaymentDispute.Status.WON,
            PaymentDispute.Status.LOST,
            PaymentDispute.Status.CLOSED,
        } and not attrs.get("resolution_note", "").strip():
            raise serializers.ValidationError({"resolution_note": "A resolution note is required."})
        attrs["resolution_note"] = attrs.get("resolution_note", "").strip()
        return attrs


class DonationCreateSerializer(serializers.Serializer):
    donation_type = serializers.ChoiceField(
        choices=Donation.DonationType.choices,
    )

    help_request_id = serializers.IntegerField(required=False)
    charity_id = serializers.IntegerField(required=False)
    campaign_id = serializers.IntegerField(required=False)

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

    is_anonymous = serializers.BooleanField(
        required=False,
        allow_null=True,
        default=None,
    )
    is_public = serializers.BooleanField(default=False)
    donor_pan_number = serializers.CharField(required=False, allow_blank=True, write_only=True)
    donor_country_code = serializers.CharField(
        required=False,
        default="IN",
        max_length=2,
        write_only=True,
    )
    fcra_declaration = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000,
        write_only=True,
    )

    def validate_donor_country_code(self, value):
        value = value.strip().upper()
        if not re.fullmatch(r"[A-Z]{2}", value):
            raise serializers.ValidationError(
                "Enter a valid two-letter donor country code."
            )
        return value

    def validate_donor_pan_number(self, value):
        value = value.strip().upper()
        if value and not re.fullmatch(r"[A-Z]{5}[0-9]{4}[A-Z]", value):
            raise serializers.ValidationError("Enter a valid 10-character PAN.")
        return value or None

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

        if attrs.get("is_anonymous") is None:
            attrs["is_anonymous"] = user.default_donation_anonymous

        donor_country_code = attrs.get("donor_country_code", "IN")
        attrs["donor_source_classification"] = (
            Donation.SourceClassification.DOMESTIC
            if donor_country_code == "IN"
            else Donation.SourceClassification.FOREIGN
        )

        donation_type = attrs.get("donation_type")
        help_request_id = attrs.get("help_request_id")
        charity_id = attrs.get("charity_id")
        campaign_id = attrs.get("campaign_id")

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
            attrs["campaign"] = None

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
            attrs["campaign"] = None

        elif donation_type == Donation.DonationType.CAMPAIGN:
            if not campaign_id:
                raise serializers.ValidationError(
                    {"campaign_id": "Campaign ID is required."}
                )

            campaign = (
                CharityCampaign.objects.filter(id=campaign_id)
                .select_related("charity")
                .first()
            )

            if not campaign:
                raise serializers.ValidationError("Campaign not found.")

            if campaign.status != CharityCampaign.CampaignStatus.ACTIVE:
                raise serializers.ValidationError("This campaign is not active.")

            if not campaign.is_public:
                raise serializers.ValidationError("This campaign is not public.")

            if not campaign.charity.can_receive_donations:
                raise serializers.ValidationError(
                    "This campaign charity cannot receive donations."
                )

            attrs["campaign"] = campaign
            attrs["charity"] = campaign.charity
            attrs["help_request"] = None

        if attrs["donor_source_classification"] == Donation.SourceClassification.FOREIGN:
            if donation_type == Donation.DonationType.HELP_REQUEST:
                raise serializers.ValidationError(
                    "Foreign-source donations cannot be routed to individual help requests."
                )
            recipient = attrs.get("charity")
            if not recipient or not recipient.can_receive_foreign_donations:
                raise serializers.ValidationError(
                    "This charity is not FCRA-enabled to receive foreign contributions."
                )
            if not attrs.get("fcra_declaration", "").strip():
                raise serializers.ValidationError(
                    {
                        "fcra_declaration": (
                            "A foreign-source donor declaration is required "
                            "before FCRA review."
                        )
                    }
                )

        return attrs

    def create(self, validated_data):
        request = self.context["request"]

        help_request = validated_data.pop("help_request", None)
        charity = validated_data.pop("charity", None)
        campaign = validated_data.pop("campaign", None)
        fcra_declaration = validated_data.pop("fcra_declaration", "").strip()

        validated_data.pop("help_request_id", None)
        validated_data.pop("charity_id", None)
        validated_data.pop("campaign_id", None)
        is_foreign = (
            validated_data.get("donor_source_classification")
            == Donation.SourceClassification.FOREIGN
        )

        with transaction.atomic():
            donation = Donation.objects.create(
                donor=request.user,
                help_request=help_request,
                charity=charity,
                campaign=campaign,
                status=(
                    Donation.DonationStatus.PENDING
                    if is_foreign
                    else Donation.DonationStatus.SUCCESS
                ),
                donated_at=None if is_foreign else timezone.now(),
                **validated_data,
            )

            if donation.donor_source_classification == Donation.SourceClassification.FOREIGN:
                FCRADonorVerification.objects.create(
                    donation=donation,
                    source_country_code=donation.donor_country_code,
                    donor_declaration=fcra_declaration,
                )

            if is_foreign:
                return donation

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

            issue_tax_receipt_if_eligible(donation)

            if help_request:
                help_request.received_amount += donation.amount
                help_request.save(update_fields=["received_amount", "updated_at"])

            if campaign:
                campaign.collected_amount += donation.amount
                campaign.save(update_fields=["collected_amount", "updated_at"])

                campaign.charity.total_received_amount += donation.amount
                campaign.charity.save(
                    update_fields=["total_received_amount", "updated_at"]
                )

            elif charity:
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

    campaign_id = serializers.IntegerField(source="campaign.id", read_only=True)
    campaign_title = serializers.CharField(source="campaign.title", read_only=True)

    charity_id = serializers.IntegerField(source="charity.id", read_only=True)
    charity_name = serializers.CharField(
        source="charity.organization_name",
        read_only=True,
    )

    help_request_id = serializers.IntegerField(source="help_request.id", read_only=True)
    help_request_title = serializers.CharField(source="help_request.title", read_only=True)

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
            "tax_receipt_number",
            "tax_receipt_issued_at",
            "tax_receipt_delivery_status",
            "status",
            "donated_at",
            "refunded_at",
            "is_anonymous",
            "is_public",
            "campaign_id",
            "campaign_title",
            "charity_id",
            "charity_name",
            "help_request_id",
            "help_request_title",
            "created_at",
        )


class DonationDetailSerializer(serializers.ModelSerializer):
    donor_email = serializers.EmailField(source="donor.email", read_only=True)
    receiver_name = serializers.CharField(read_only=True)
    receiver_type = serializers.CharField(read_only=True)

    campaign_id = serializers.IntegerField(source="campaign.id", read_only=True)
    campaign_title = serializers.CharField(source="campaign.title", read_only=True)

    charity_id = serializers.IntegerField(source="charity.id", read_only=True)
    charity_name = serializers.CharField(
        source="charity.organization_name",
        read_only=True,
    )

    help_request_id = serializers.IntegerField(source="help_request.id", read_only=True)
    help_request_title = serializers.CharField(source="help_request.title", read_only=True)

    class Meta:
        model = Donation
        fields = (
            "id",
            "transaction_id",
            "donor",
            "donor_email",
            "donation_type",
            "help_request",
            "help_request_id",
            "help_request_title",
            "charity",
            "charity_id",
            "charity_name",
            "campaign",
            "campaign_id",
            "campaign_title",
            "receiver_name",
            "receiver_type",
            "amount",
            "message",
            "tax_receipt_number",
            "tax_receipt_issued_at",
            "tax_receipt_delivery_status",
            "status",
            "donated_at",
            "refunded_at",
            "is_anonymous",
            "is_public",
            "created_at",
            "updated_at",
        )


class DonationRecordSerializer(DonationDetailSerializer):
    pass


class TaxComplianceRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxComplianceRecord
        fields = (
            "id",
            "donation",
            "financial_year",
            "donor_name",
            "donor_email",
            "donor_pan_number",
            "donee_name",
            "donee_pan_number",
            "donee_registration_number",
            "donee_80g_approval_number",
            "donation_amount",
            "donation_date",
            "form_10bd_status",
            "form_10bd_reference",
            "form_10be_status",
            "form_10be_number",
            "form_10be_issued_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class FCRADonorVerificationSerializer(serializers.ModelSerializer):
    donation_id = serializers.IntegerField(source="donation.id", read_only=True)
    transaction_id = serializers.CharField(source="donation.transaction_id", read_only=True)
    donor_email = serializers.EmailField(source="donation.donor.email", read_only=True)
    charity_name = serializers.CharField(
        source="donation.charity.organization_name",
        read_only=True,
    )
    reviewer_email = serializers.EmailField(source="reviewer.email", read_only=True)

    class Meta:
        model = FCRADonorVerification
        fields = (
            "id",
            "donation_id",
            "transaction_id",
            "donor_email",
            "charity_name",
            "source_country_code",
            "donor_declaration",
            "document_reference",
            "status",
            "reviewer_email",
            "review_note",
            "reviewed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class FCRADonorVerificationReviewSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=("APPROVE", "REJECT"))
    document_reference = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=255,
    )
    review_note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000,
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
            "is_public",
            "created_at",
        )


class PublicLedgerSerializer(PublicLedgerEntrySerializer):
    pass


class DonationSummarySerializer(serializers.Serializer):
    total_donations = serializers.IntegerField()
    successful_donations = serializers.IntegerField(required=False)
    pending_donations = serializers.IntegerField(required=False)
    failed_donations = serializers.IntegerField(required=False)

    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_help_request_donations = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
    )
    total_charity_donations = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
    )
    total_campaign_donations = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
    )
    
    
class RazorpayOrderCreateSerializer(DonationCreateSerializer):
    def create(self, validated_data):
        request = self.context["request"]
        fcra_declaration = validated_data.pop("fcra_declaration", "").strip()
        idempotency = checkout_idempotency_data(request)
        if idempotency:
            validated_data["checkout_idempotency_key_hash"] = idempotency["key_hash"]
            validated_data["checkout_request_fingerprint"] = idempotency["fingerprint"]

        donation = create_pending_donation(
            user=request.user,
            validated_data=validated_data,
        )

        if donation.donor_source_classification == Donation.SourceClassification.FOREIGN:
            FCRADonorVerification.objects.create(
                donation=donation,
                source_country_code=donation.donor_country_code,
                donor_declaration=fcra_declaration,
            )

        return donation


class RecurringDonationCreateSerializer(DonationCreateSerializer):
    frequency = serializers.ChoiceField(choices=RecurringDonation.Frequency.choices)

    def create(self, validated_data):
        request = self.context["request"]
        return create_pending_recurring_donation(
            user=request.user,
            validated_data=validated_data,
        )


class RecurringDonationSerializer(serializers.ModelSerializer):
    target_name = serializers.CharField(source="receiver_name", read_only=True)
    frequency_label = serializers.CharField(
        source="get_frequency_display", read_only=True
    )
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = RecurringDonation
        fields = (
            "id",
            "donation_type",
            "target_name",
            "amount",
            "frequency",
            "frequency_label",
            "status",
            "status_label",
            "next_charge_at",
            "last_charge_at",
            "authorized_at",
            "successful_charge_count",
            "failed_charge_count",
            "created_at",
        )


class DonationReminderPreferenceSerializer(serializers.ModelSerializer):
    cadence_label = serializers.CharField(
        source="get_cadence_display",
        read_only=True,
    )

    class Meta:
        model = DonationReminderPreference
        fields = (
            "id",
            "enabled",
            "cadence",
            "cadence_label",
            "reminder_day",
            "push_enabled",
            "email_enabled",
            "next_reminder_at",
            "last_reminded_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "cadence_label",
            "next_reminder_at",
            "last_reminded_at",
            "created_at",
            "updated_at",
        )

    def validate_reminder_day(self, value):
        if value < 1 or value > 28:
            raise serializers.ValidationError(
                "Choose a reminder day from 1 through 28."
            )
        return value

    def update(self, instance, validated_data):
        schedule_fields = {"enabled", "cadence", "reminder_day"}
        should_reschedule = bool(schedule_fields.intersection(validated_data))

        for field, value in validated_data.items():
            setattr(instance, field, value)

        if instance.enabled and (should_reschedule or not instance.next_reminder_at):
            instance.next_reminder_at = instance.next_due_after()
        elif not instance.enabled:
            instance.next_reminder_at = None

        instance.save()
        return instance


class RazorpayRecurringVerifySerializer(serializers.Serializer):
    recurring_donation_id = serializers.IntegerField()
    razorpay_subscription_id = serializers.CharField(max_length=255)
    razorpay_payment_id = serializers.CharField(max_length=255)
    razorpay_signature = serializers.CharField(max_length=500)

    def validate_recurring_donation_id(self, value):
        request = self.context.get("request")
        recurring = RecurringDonation.objects.filter(
            id=value,
            donor=request.user,
        ).first()
        if not recurring:
            raise serializers.ValidationError("Recurring donation not found.")
        self.context["recurring_donation"] = recurring
        return value


class RazorpayPaymentVerifySerializer(serializers.Serializer):
    donation_id = serializers.IntegerField()
    razorpay_order_id = serializers.CharField(max_length=255)
    razorpay_payment_id = serializers.CharField(max_length=255)
    razorpay_signature = serializers.CharField(max_length=500)

    def validate_donation_id(self, value):
        request = self.context.get("request")

        donation = Donation.objects.filter(
            id=value,
            donor=request.user,
        ).first()

        if not donation:
            raise serializers.ValidationError("Donation not found.")

        self.context["donation"] = donation

        return value
