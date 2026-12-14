import hmac
import hashlib
import json
import re
import uuid
from datetime import timedelta

import razorpay
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.charities.models import CharityCampaign, CharityOrganization
from apps.help_requests.models import HelpRequest
from apps.notifications.models import Notification
from apps.notifications.services import create_notification

from .payment_modes import payment_order_extras, validate_live_payment
from .models import (
    Donation,
    DonationTransaction,
    PublicLedgerEntry,
    RecurringDonation,
)
from .tax_compliance import (
    ensure_tax_compliance_record,
    receiving_charity_for_donation,
)


IDEMPOTENCY_KEY_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")


def checkout_idempotency_data(request):
    raw_key = str(request.headers.get("Idempotency-Key", "")).strip()
    if not raw_key:
        return None
    if not IDEMPOTENCY_KEY_PATTERN.fullmatch(raw_key):
        raise ValueError("Idempotency-Key must contain 8 to 128 safe characters.")

    request_data = request.data
    if hasattr(request_data, "lists"):
        payload = {
            key: values if len(values) > 1 else values[0]
            for key, values in request_data.lists()
        }
    else:
        payload = dict(request_data)
    fingerprint = hashlib.sha256(
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        ).encode("utf-8")
    ).hexdigest()
    return {
        "raw_key": raw_key,
        "key_hash": hashlib.sha256(raw_key.encode("utf-8")).hexdigest(),
        "fingerprint": fingerprint,
    }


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
    validated_data.pop("fcra_declaration", None)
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
    order_data.update(payment_order_extras(donation))
    client = get_razorpay_client()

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


def create_pending_recurring_donation(*, user, validated_data):
    frequency = validated_data.pop("frequency")
    help_request = validated_data.pop("help_request", None)
    charity = validated_data.pop("charity", None)
    campaign = validated_data.pop("campaign", None)

    validated_data.pop("help_request_id", None)
    validated_data.pop("charity_id", None)
    validated_data.pop("campaign_id", None)
    # Recurring payments are currently disabled; keep legacy draft creation
    # compatible without persisting one-time FCRA source fields on this model.
    validated_data.pop("donor_country_code", None)
    validated_data.pop("donor_source_classification", None)
    validated_data.pop("fcra_declaration", None)
    with transaction.atomic():
        recurring = RecurringDonation.objects.create(
            donor=user,
            frequency=frequency,
            help_request=help_request,
            charity=charity,
            campaign=campaign,
            **validated_data,
        )
        donation = Donation.objects.create(
            donor=user,
            donation_type=recurring.donation_type,
            help_request=help_request,
            charity=charity,
            campaign=campaign,
            amount=recurring.amount,
            donor_pan_number=recurring.donor_pan_number,
            message=recurring.message,
            is_anonymous=recurring.is_anonymous,
            is_public=recurring.is_public,
            recurring_donation=recurring,
            status=Donation.DonationStatus.PENDING,
        )
        DonationTransaction.objects.create(
            donation=donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
        )

    return recurring


def recurring_gateway_period(frequency):
    if frequency == RecurringDonation.Frequency.YEARLY:
        return "yearly", 1
    return "monthly", 1


def create_razorpay_subscription_for_recurring(recurring):
    validate_live_payment(recurring, recurring=True)
    client = get_razorpay_client()
    period, interval = recurring_gateway_period(recurring.frequency)
    plan = client.plan.create(
        data={
            "period": period,
            "interval": interval,
            "item": {
                "name": f"HopeLedger {recurring.get_frequency_display()} donation",
                "amount": amount_to_paise(recurring.amount),
                "currency": settings.RAZORPAY_CURRENCY,
                "description": f"Recurring support for {recurring.receiver_name}",
            },
            "notes": {
                "recurring_donation_id": str(recurring.id),
                "donor_id": str(recurring.donor_id),
            },
        }
    )
    subscription = client.subscription.create(
        data={
            "plan_id": plan.get("id"),
            "total_count": getattr(settings, "RAZORPAY_RECURRING_TOTAL_COUNT", 120),
            "quantity": 1,
            "customer_notify": 1,
            "notes": {
                "recurring_donation_id": str(recurring.id),
                "donor_id": str(recurring.donor_id),
                "donation_type": recurring.donation_type,
            },
        }
    )

    if not plan.get("id") or not subscription.get("id"):
        raise ValueError("Razorpay returned an incomplete recurring subscription.")

    recurring.gateway_plan_id = plan["id"]
    recurring.gateway_subscription_id = subscription["id"]
    recurring.gateway_response = {"plan": plan, "subscription": subscription}
    recurring.save(
        update_fields=[
            "gateway_plan_id",
            "gateway_subscription_id",
            "gateway_response",
            "updated_at",
        ]
    )
    recurring.installment_donations.filter(
        status=Donation.DonationStatus.PENDING
    ).update(
        updated_at=timezone.now(),
    )
    return subscription


def verify_razorpay_signature(*, order_id, payment_id, signature):
    message = f"{order_id}|{payment_id}".encode("utf-8")
    secret = settings.RAZORPAY_KEY_SECRET.encode("utf-8")

    generated_signature = hmac.new(
        secret,
        message,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(generated_signature, signature)


def verify_razorpay_subscription_signature(
    *, subscription_id, payment_id, signature
):
    message = f"{payment_id}|{subscription_id}".encode("utf-8")
    secret = settings.RAZORPAY_KEY_SECRET.encode("utf-8")
    generated_signature = hmac.new(
        secret,
        message,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(generated_signature, signature)


def mark_recurring_donation_authorized(
    *, recurring, payment_id, signature, raw_response=None
):
    with transaction.atomic():
        recurring = RecurringDonation.objects.select_for_update().get(pk=recurring.pk)
        if recurring.status == RecurringDonation.Status.CANCELLED:
            raise ValueError("This recurring donation has been cancelled.")

        if recurring.status == RecurringDonation.Status.ACTIVE:
            existing_donation = (
                recurring.installment_donations.filter(
                    status=Donation.DonationStatus.SUCCESS,
                )
                .order_by("created_at")
                .first()
            )
            if existing_donation:
                return recurring, existing_donation

        initial_donation = (
            recurring.installment_donations.select_related("transaction")
            .filter(status=Donation.DonationStatus.PENDING)
            .order_by("created_at")
            .first()
        )
        if not initial_donation:
            raise ValueError("Recurring donation authorization record was not found.")

        initial_donation = mark_donation_successful_after_payment(
            donation=initial_donation,
            gateway_payment_id=payment_id,
            gateway_signature=signature,
            raw_response=raw_response,
        )
        now = timezone.now()
        recurring.status = RecurringDonation.Status.ACTIVE
        recurring.authorization_payment_id = payment_id
        recurring.authorized_at = recurring.authorized_at or now
        recurring.last_charge_at = initial_donation.donated_at or now
        recurring.next_charge_at = now + timedelta(
            days=365 if recurring.frequency == RecurringDonation.Frequency.YEARLY else 30
        )
        recurring.successful_charge_count = max(recurring.successful_charge_count, 1)
        recurring.save(
            update_fields=[
                "status",
                "authorization_payment_id",
                "authorized_at",
                "last_charge_at",
                "next_charge_at",
                "successful_charge_count",
                "updated_at",
            ]
        )
    return recurring, initial_donation


def record_recurring_charge(*, recurring, payment_id, raw_response):
    if not payment_id:
        raise ValueError("Recurring charge payment ID is missing.")

    with transaction.atomic():
        recurring = RecurringDonation.objects.select_for_update().get(pk=recurring.pk)
        existing_transaction = DonationTransaction.objects.filter(
            gateway_payment_id=payment_id,
        ).select_related("donation").first()
        if existing_transaction:
            return recurring, existing_transaction.donation

        if recurring.status not in {
            RecurringDonation.Status.PENDING,
            RecurringDonation.Status.ACTIVE,
            RecurringDonation.Status.PAST_DUE,
        }:
            raise ValueError("This recurring donation is not active.")

        donation = (
            recurring.installment_donations.filter(
                status=Donation.DonationStatus.PENDING,
            )
            .order_by("created_at")
            .first()
        )
        if donation is None or recurring.successful_charge_count > 0:
            donation = Donation.objects.create(
                donor=recurring.donor,
                donation_type=recurring.donation_type,
                help_request=recurring.help_request,
                charity=recurring.charity,
                campaign=recurring.campaign,
                amount=recurring.amount,
                donor_pan_number=recurring.donor_pan_number,
                message=recurring.message,
                is_anonymous=recurring.is_anonymous,
                is_public=recurring.is_public,
                recurring_donation=recurring,
                status=Donation.DonationStatus.PENDING,
            )
            DonationTransaction.objects.create(
                donation=donation,
                gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
                gateway_payment_id=payment_id,
                raw_response=raw_response or {},
            )
        else:
            donation.transaction.gateway_payment_id = payment_id
            donation.transaction.raw_response = raw_response or {}
            donation.transaction.save(
                update_fields=["gateway_payment_id", "raw_response", "updated_at"]
            )
        donation = mark_donation_successful_after_payment(
            donation=donation,
            gateway_payment_id=payment_id,
            gateway_signature="subscription-webhook-verified",
            raw_response=raw_response,
        )
        now = timezone.now()
        recurring.status = RecurringDonation.Status.ACTIVE
        recurring.last_charge_at = donation.donated_at or now
        recurring.next_charge_at = now + timedelta(
            days=365 if recurring.frequency == RecurringDonation.Frequency.YEARLY else 30
        )
        recurring.successful_charge_count += 1
        recurring.save(
            update_fields=[
                "status",
                "last_charge_at",
                "next_charge_at",
                "successful_charge_count",
                "updated_at",
            ]
        )
    return recurring, donation


def mark_recurring_charge_failed(*, recurring, raw_response=None):
    recurring.status = RecurringDonation.Status.PAST_DUE
    recurring.failed_charge_count += 1
    recurring.gateway_response = {
        **(recurring.gateway_response or {}),
        "last_charge_failure": raw_response or {},
    }
    recurring.save(
        update_fields=[
            "status",
            "failed_charge_count",
            "gateway_response",
            "updated_at",
        ]
    )
    return recurring


def update_razorpay_subscription(recurring, action):
    if not recurring.gateway_subscription_id:
        if action == "cancel":
            recurring.status = RecurringDonation.Status.CANCELLED
            recurring.cancelled_at = timezone.now()
            recurring.save(update_fields=["status", "cancelled_at", "updated_at"])
            return recurring
        raise ValueError("Razorpay subscription is not ready yet.")

    client = get_razorpay_client()
    if action == "pause":
        response = client.subscription.pause(
            recurring.gateway_subscription_id,
            {"pause_at": "now"},
        )
        recurring.status = RecurringDonation.Status.PAUSED
        recurring.paused_at = timezone.now()
    elif action == "resume":
        response = client.subscription.resume(
            recurring.gateway_subscription_id,
            {"resume_at": "now"},
        )
        recurring.status = RecurringDonation.Status.ACTIVE
        recurring.paused_at = None
    elif action == "cancel":
        response = client.subscription.cancel(
            recurring.gateway_subscription_id,
            {"cancel_at_cycle_end": 0},
        )
        recurring.status = RecurringDonation.Status.CANCELLED
        recurring.cancelled_at = timezone.now()
    else:
        raise ValueError("Unsupported recurring donation action.")

    recurring.gateway_response = {
        **(recurring.gateway_response or {}),
        f"last_{action}": response,
    }
    recurring.save(
        update_fields=["status", "paused_at", "cancelled_at", "gateway_response", "updated_at"]
    )
    return recurring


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
        donation.save(
            update_fields=[
                "status", "donated_at", "updated_at",
            ]
        )
        issue_tax_receipt_if_eligible(donation)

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

    # Score immediately after payment confirmation so settlement can never rely
    # solely on the next scheduled fraud scan.
    from apps.fraud.services import scan_donation_for_fraud

    scan_donation_for_fraud(donation)
    return donation


def issue_tax_receipt_if_eligible(donation):
    """Queue one 80G receipt for a completed donation when the charity qualifies."""
    charity = receiving_charity_for_donation(donation)
    if (
        donation.status != Donation.DonationStatus.SUCCESS
        or not charity
        or not charity.is_80g_eligible
        or not charity.tax_approval_number
    ):
        return False

    if donation.tax_receipt_number:
        ensure_tax_compliance_record(donation)
        return True

    now = timezone.now()
    donation.tax_receipt_number = f"HL-{now.year}-{uuid.uuid4().hex[:12].upper()}"
    donation.tax_receipt_issued_at = now
    donation.tax_receipt_delivery_status = (
        Donation.TaxReceiptDeliveryStatus.PENDING
    )
    donation.tax_receipt_delivery_attempts = 0
    donation.tax_receipt_delivery_next_attempt_at = now
    donation.tax_receipt_delivery_error = ""
    donation.save(
        update_fields=[
            "tax_receipt_number",
            "tax_receipt_issued_at",
            "tax_receipt_delivery_status",
            "tax_receipt_delivery_attempts",
            "tax_receipt_delivery_next_attempt_at",
            "tax_receipt_delivery_error",
            "updated_at",
        ]
    )
    ensure_tax_compliance_record(donation)
    create_notification(
        recipient=donation.donor,
        notification_type=Notification.NotificationType.RECEIPT_ISSUED,
        title="Your donation receipt is ready",
        message=(
            f"Receipt {donation.tax_receipt_number} is available for donation "
            f"{donation.transaction_id}. It will be delivered to your registered email."
        ),
        target=donation,
        target_url="/user/donations",
        metadata={"donation_id": donation.id, "receipt_number": donation.tax_receipt_number},
    )
    return True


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
