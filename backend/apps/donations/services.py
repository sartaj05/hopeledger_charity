import hmac
import hashlib

import razorpay
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import Donation, DonationTransaction, PublicLedgerEntry


def get_razorpay_client():
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        raise ValueError("Razorpay keys are missing in settings.")

    return razorpay.Client(
        auth=(
            settings.RAZORPAY_KEY_ID,
            settings.RAZORPAY_KEY_SECRET,
        )
    )


def amount_to_paise(amount):
    return int(amount * 100)


def create_pending_donation(*, user, validated_data):
    help_request = validated_data.pop("help_request", None)
    charity = validated_data.pop("charity", None)
    campaign = validated_data.pop("campaign", None)

    validated_data.pop("help_request_id", None)
    validated_data.pop("charity_id", None)
    validated_data.pop("campaign_id", None)

    donation = Donation.objects.create(
        donor=user,
        help_request=help_request,
        charity=charity,
        campaign=campaign,
        status=Donation.DonationStatus.PENDING,
        **validated_data,
    )

    return donation


def create_razorpay_order_for_donation(donation):
    client = get_razorpay_client()

    order_data = {
        "amount": amount_to_paise(donation.amount),
        "currency": settings.RAZORPAY_CURRENCY,
        "receipt": donation.transaction_id,
        "payment_capture": 1,
        "notes": {
            "donation_id": str(donation.id),
            "transaction_id": donation.transaction_id,
            "donation_type": donation.donation_type,
            "donor_id": str(donation.donor_id),
        },
    }

    order = client.order.create(data=order_data)

    DonationTransaction.objects.create(
        donation=donation,
        gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
        gateway_order_id=order.get("id"),
        raw_response=order,
        is_verified=False,
    )

    return order


def verify_razorpay_signature(*, order_id, payment_id, signature):
    message = f"{order_id}|{payment_id}".encode("utf-8")
    secret = settings.RAZORPAY_KEY_SECRET.encode("utf-8")

    generated_signature = hmac.new(
        secret,
        message,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(generated_signature, signature)


def mark_donation_successful_after_payment(
    *,
    donation,
    gateway_payment_id,
    gateway_signature,
    raw_response=None,
):
    with transaction.atomic():
        donation.status = Donation.DonationStatus.SUCCESS
        donation.donated_at = timezone.now()
        donation.save(update_fields=["status", "donated_at", "updated_at"])

        transaction_obj = donation.transaction
        transaction_obj.gateway_payment_id = gateway_payment_id
        transaction_obj.gateway_signature = gateway_signature
        transaction_obj.raw_response = raw_response or {}
        transaction_obj.is_verified = True
        transaction_obj.verified_at = timezone.now()
        transaction_obj.save(
            update_fields=[
                "gateway_payment_id",
                "gateway_signature",
                "raw_response",
                "is_verified",
                "verified_at",
                "updated_at",
            ]
        )

        if donation.help_request:
            donation.help_request.received_amount += donation.amount
            donation.help_request.save(
                update_fields=["received_amount", "updated_at"]
            )

        if donation.campaign:
            donation.campaign.collected_amount += donation.amount
            donation.campaign.save(
                update_fields=["collected_amount", "updated_at"]
            )

            donation.campaign.charity.total_received_amount += donation.amount
            donation.campaign.charity.save(
                update_fields=["total_received_amount", "updated_at"]
            )

        elif donation.charity:
            donation.charity.total_received_amount += donation.amount
            donation.charity.save(
                update_fields=["total_received_amount", "updated_at"]
            )

        donor_display_name = (
            "Anonymous Donor"
            if donation.is_anonymous
            else donation.donor.get_full_name()
            or donation.donor.username
            or donation.donor.email
        )

        PublicLedgerEntry.objects.get_or_create(
            donation=donation,
            defaults={
                "transaction_id": donation.transaction_id,
                "donor_display_name": donor_display_name,
                "receiver_display_name": donation.receiver_name,
                "donation_type": donation.donation_type,
                "amount": donation.amount,
                "donated_at": donation.donated_at,
                "is_public": donation.is_public,
            },
        )

    return donation