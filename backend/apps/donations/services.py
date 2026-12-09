import hmac
import hashlib
import uuid

import razorpay
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.charities.models import CharityCampaign, CharityOrganization
from apps.help_requests.models import HelpRequest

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

    transaction_obj, _ = DonationTransaction.objects.get_or_create(
        donation=donation,
        defaults={
            "gateway_provider": DonationTransaction.GatewayProvider.RAZORPAY,
        },
    )
    transaction_obj.gateway_provider = DonationTransaction.GatewayProvider.RAZORPAY
    transaction_obj.gateway_order_id = order.get("id")
    transaction_obj.gateway_payment_id = None
    transaction_obj.gateway_event_id = None
    transaction_obj.gateway_signature = None
    transaction_obj.raw_response = order
    transaction_obj.is_verified = False
    transaction_obj.verified_at = None
    transaction_obj.save(
        update_fields=[
            "gateway_provider",
            "gateway_order_id",
            "gateway_payment_id",
            "gateway_event_id",
            "gateway_signature",
            "raw_response",
            "is_verified",
            "verified_at",
            "updated_at",
        ]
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


def verify_razorpay_webhook_signature(*, payload, signature):
    secret = settings.RAZORPAY_WEBHOOK_SECRET
    if not secret or not signature:
        return False

    generated_signature = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(generated_signature, signature)


def reconcile_razorpay_payment(*, payment_id, expected_order_id, expected_amount):
    payment = fetch_razorpay_payment(
        payment_id=payment_id,
        expected_order_id=expected_order_id,
        expected_amount=expected_amount,
    )

    if payment.get("status") != "captured":
        raise ValueError("Razorpay payment is not captured yet.")

    return payment


def fetch_razorpay_payment(*, payment_id, expected_order_id, expected_amount):
    payment = get_razorpay_client().payment.fetch(payment_id)

    if payment.get("order_id") != expected_order_id:
        raise ValueError("Razorpay payment order does not match the donation order.")

    if int(payment.get("amount", 0)) != amount_to_paise(expected_amount):
        raise ValueError("Razorpay payment amount does not match the donation amount.")

    return payment


def mark_donation_successful_after_payment(
    *,
    donation,
    gateway_payment_id,
    gateway_signature,
    raw_response=None,
):
    with transaction.atomic():
        donation = (
            Donation.objects.select_for_update()
            .select_related("donor")
            .get(pk=donation.pk)
        )

        if donation.status == Donation.DonationStatus.SUCCESS:
            return donation

        if donation.status != Donation.DonationStatus.PENDING:
            raise ValueError("Only pending donations can be marked successful.")

        help_request = None
        charity = None
        campaign = None

        if donation.help_request_id:
            help_request = HelpRequest.objects.select_for_update().get(
                pk=donation.help_request_id
            )
            donation.help_request = help_request

        if donation.campaign_id:
            campaign = CharityCampaign.objects.select_for_update().get(
                pk=donation.campaign_id
            )
            charity = CharityOrganization.objects.select_for_update().get(
                pk=campaign.charity_id
            )
            campaign.charity = charity
            donation.campaign = campaign
            donation.charity = charity
        elif donation.charity_id:
            charity = CharityOrganization.objects.select_for_update().get(
                pk=donation.charity_id
            )
            donation.charity = charity

        donation.status = Donation.DonationStatus.SUCCESS
        donation.donated_at = timezone.now()
        if charity and charity.is_80g_eligible and charity.tax_approval_number:
            donation.tax_receipt_number = f"HL-{timezone.now().year}-{uuid.uuid4().hex[:12].upper()}"
            donation.tax_receipt_issued_at = timezone.now()
        donation.save(
            update_fields=[
                "status", "donated_at", "tax_receipt_number",
                "tax_receipt_issued_at", "updated_at",
            ]
        )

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

        if help_request:
            help_request.received_amount += donation.amount
            help_request.save(
                update_fields=["received_amount", "updated_at"]
            )

        if campaign:
            campaign.collected_amount += donation.amount
            campaign.save(
                update_fields=["collected_amount", "updated_at"]
            )

            charity.total_received_amount += donation.amount
            charity.save(
                update_fields=["total_received_amount", "updated_at"]
            )

        elif charity:
            charity.total_received_amount += donation.amount
            charity.save(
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


def mark_donation_failed_after_payment(*, donation, raw_response=None):
    with transaction.atomic():
        donation = Donation.objects.select_for_update().get(pk=donation.pk)

        if donation.status in {
            Donation.DonationStatus.SUCCESS,
            Donation.DonationStatus.REFUNDED,
        }:
            return donation

        donation.status = Donation.DonationStatus.FAILED
        donation.save(update_fields=["status", "updated_at"])

        transaction_obj = getattr(donation, "transaction", None)
        if transaction_obj and raw_response is not None:
            transaction_obj.raw_response = raw_response
            transaction_obj.save(update_fields=["raw_response", "updated_at"])

    return donation


def reconcile_pending_donation_payment(*, donation):
    if donation.status in {
        Donation.DonationStatus.SUCCESS,
        Donation.DonationStatus.REFUNDED,
    }:
        return donation, None

    transaction_obj = getattr(donation, "transaction", None)
    if not transaction_obj:
        return donation, None

    if transaction_obj.gateway_provider != DonationTransaction.GatewayProvider.RAZORPAY:
        raise ValueError("This donation does not use Razorpay.")

    if not transaction_obj.gateway_payment_id:
        return donation, None

    payment = fetch_razorpay_payment(
        payment_id=transaction_obj.gateway_payment_id,
        expected_order_id=transaction_obj.gateway_order_id,
        expected_amount=donation.amount,
    )
    payment_status = payment.get("status")

    if payment_status == "captured":
        donation = mark_donation_successful_after_payment(
            donation=donation,
            gateway_payment_id=transaction_obj.gateway_payment_id,
            gateway_signature=transaction_obj.gateway_signature or "reconciled",
            raw_response={"reconciliation": payment},
        )
    elif payment_status in {"failed", "cancelled"}:
        donation = mark_donation_failed_after_payment(
            donation=donation,
            raw_response={"reconciliation": payment},
        )

    return donation, payment


def refund_donation(*, donation, requested_by):
    if donation.status == Donation.DonationStatus.REFUNDED:
        return donation

    if donation.status != Donation.DonationStatus.SUCCESS:
        raise ValueError("Only successful donations can be refunded.")

    transaction_obj = getattr(donation, "transaction", None)
    if not transaction_obj:
        raise ValueError("Payment transaction not found for this donation.")

    refund_response = {
        "id": f"manual-{donation.transaction_id}",
        "status": "processed",
        "amount": amount_to_paise(donation.amount),
    }

    if transaction_obj.gateway_provider == DonationTransaction.GatewayProvider.RAZORPAY:
        if not transaction_obj.gateway_payment_id:
            raise ValueError("Razorpay payment ID is missing for this donation.")

        client = get_razorpay_client()
        refund_response = client.payment.refund(
            transaction_obj.gateway_payment_id,
            {"amount": amount_to_paise(donation.amount)},
        )

    with transaction.atomic():
        refunded_at = timezone.now()
        donation.status = Donation.DonationStatus.REFUNDED
        donation.refunded_at = refunded_at
        donation.save(update_fields=["status", "refunded_at", "updated_at"])

        transaction_obj.refund_reference = refund_response.get("id")
        transaction_obj.refunded_at = refunded_at
        transaction_obj.raw_response = {
            **(transaction_obj.raw_response or {}),
            "refund": refund_response,
        }
        transaction_obj.save(
            update_fields=[
                "refund_reference",
                "refunded_at",
                "raw_response",
                "updated_at",
            ]
        )

        if donation.help_request:
            donation.help_request.received_amount = max(
                donation.help_request.received_amount - donation.amount,
                0,
            )
            donation.help_request.save(update_fields=["received_amount", "updated_at"])

        if donation.campaign:
            donation.campaign.collected_amount = max(
                donation.campaign.collected_amount - donation.amount,
                0,
            )
            donation.campaign.save(update_fields=["collected_amount", "updated_at"])
            charity = donation.campaign.charity
            charity.total_received_amount = max(
                charity.total_received_amount - donation.amount,
                0,
            )
            charity.save(update_fields=["total_received_amount", "updated_at"])
        elif donation.charity:
            donation.charity.total_received_amount = max(
                donation.charity.total_received_amount - donation.amount,
                0,
            )
            donation.charity.save(update_fields=["total_received_amount", "updated_at"])

        PublicLedgerEntry.objects.filter(donation=donation).update(is_public=False)

    return donation
