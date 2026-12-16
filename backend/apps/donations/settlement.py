from django.conf import settings
from django.db import transaction
from django.utils import timezone
from datetime import timedelta

from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.fraud.models import SettlementHold

from .models import Donation, SettlementTransfer
from .payment_modes import current_payment_mode, recipient_charity, validate_live_payment
from .services import amount_to_paise, get_razorpay_client


class SettlementExecutionError(ValueError):
    """Raised when a charity transfer cannot be safely executed."""


def _transfer_id(response):
    if not isinstance(response, dict):
        return ""
    if response.get("id"):
        return str(response["id"])
    items = response.get("items") or response.get("transfers") or []
    if isinstance(items, dict):
        items = items.get("items") or []
    if isinstance(items, list) and items and isinstance(items[0], dict):
        return str(items[0].get("id") or "")
    return ""


def execute_charity_settlement(*, donation):
    """Execute one guarded Razorpay Route transfer for a successful donation."""
    blocked_message = None
    execution_error = None
    transfer = None
    with transaction.atomic():
        Donation.objects.select_for_update().get(pk=donation.pk)
        locked = Donation.objects.select_related(
            "donor", "charity", "campaign__charity", "transaction"
        ).get(pk=donation.pk)
        if locked.status != Donation.DonationStatus.SUCCESS:
            raise SettlementExecutionError("Only successful donations can be settled.")

        transfer, _created = SettlementTransfer.objects.select_for_update().get_or_create(
            donation=locked,
            defaults={
                "merchant_account_id": "pending",
                "amount": locked.amount,
            },
        )
        if transfer.status == SettlementTransfer.Status.SETTLED:
            return transfer
        if transfer.status == SettlementTransfer.Status.FAILED:
            max_retries = max(0, int(getattr(settings, "SETTLEMENT_MAX_RETRIES", 3)))
            if transfer.retry_count >= max_retries:
                raise SettlementExecutionError("Settlement retry limit has been reached.")
            if transfer.next_retry_at and transfer.next_retry_at > timezone.now():
                raise SettlementExecutionError(
                    "Settlement retry is scheduled for a later time."
                )

        hold = SettlementHold.objects.filter(
            donation=locked,
            status__in=[SettlementHold.Status.ACTIVE, SettlementHold.Status.CONFIRMED],
        ).first()
        if hold:
            transfer.status = SettlementTransfer.Status.BLOCKED
            blocked_message = f"Settlement hold #{hold.id} requires reviewer approval."
            transfer.failure_message = blocked_message
            transfer.save(update_fields=["status", "failure_message", "updated_at"])
        else:
            if current_payment_mode() != getattr(
                settings,
                "PAYMENT_MODE_CHARITY_MERCHANT",
                "CHARITY_MERCHANT",
            ):
                raise SettlementExecutionError(
                    "Charity settlement requires PAYMENT_OPERATING_MODE=CHARITY_MERCHANT."
                )
            if not getattr(settings, "PAYMENT_MERCHANT_SETTLEMENT_ENABLED", False):
                raise SettlementExecutionError("Charity settlement is disabled.")

            charity = recipient_charity(locked)
            if not charity:
                raise SettlementExecutionError("A receiving charity is required.")
            try:
                validate_live_payment(locked)
            except ValueError as error:
                raise SettlementExecutionError(str(error)) from error

            transaction_record = getattr(locked, "transaction", None)
            if not transaction_record or not transaction_record.is_verified:
                raise SettlementExecutionError(
                    "The payment must be verified before settlement."
                )
            if not transaction_record.gateway_payment_id:
                raise SettlementExecutionError("The verified payment ID is missing.")

            merchant_account_id = str(charity.payment_merchant_account_id or "").strip()
            if not merchant_account_id:
                raise SettlementExecutionError("The charity merchant account is missing.")

            transfer.merchant_account_id = merchant_account_id
            transfer.amount = locked.amount
            transfer.status = SettlementTransfer.Status.PROCESSING
            transfer.failure_message = ""
            transfer.retry_count += 1
            transfer.next_retry_at = None
            transfer.last_failure_at = None
            transfer.requested_at = timezone.now()
            transfer.save(
                update_fields=[
                    "merchant_account_id",
                    "amount",
                    "status",
                    "failure_message",
                    "retry_count",
                    "next_retry_at",
                    "last_failure_at",
                    "requested_at",
                    "updated_at",
                ]
            )

            try:
                response = get_razorpay_client().payment.transfer(
                    transaction_record.gateway_payment_id,
                    {
                        "transfers": [
                            {
                                "account": merchant_account_id,
                                "amount": amount_to_paise(locked.amount),
                                "currency": settings.RAZORPAY_CURRENCY,
                            }
                        ]
                    },
                )
            except Exception as error:
                execution_error = str(error)
                failed_at = timezone.now()
                max_retries = max(0, int(getattr(settings, "SETTLEMENT_MAX_RETRIES", 3)))
                base_delay = max(
                    0,
                    int(getattr(settings, "SETTLEMENT_RETRY_BASE_DELAY_SECONDS", 300)),
                )
                next_retry_at = None
                if transfer.retry_count < max_retries:
                    next_retry_at = failed_at + timedelta(
                        seconds=base_delay * (2 ** max(transfer.retry_count - 1, 0))
                    )
                transfer.status = SettlementTransfer.Status.FAILED
                transfer.failure_message = execution_error
                transfer.last_failure_at = failed_at
                transfer.next_retry_at = next_retry_at
                transfer.save(
                    update_fields=[
                        "status",
                        "failure_message",
                        "last_failure_at",
                        "next_retry_at",
                        "updated_at",
                    ]
                )
            else:
                transfer.status = SettlementTransfer.Status.SETTLED
                transfer.gateway_transfer_id = _transfer_id(response)
                transfer.provider_response = response if isinstance(response, dict) else {}
                transfer.settled_at = timezone.now()
                transfer.save(
                    update_fields=[
                        "status",
                        "gateway_transfer_id",
                        "provider_response",
                        "settled_at",
                        "updated_at",
                    ]
                )
                create_audit_log(
                    target=transfer,
                    action_type=AuditLog.ActionType.OTHER,
                    severity=AuditLog.Severity.HIGH,
                    message=f"Charity settlement transfer #{transfer.id} completed.",
                    metadata={
                        "settlement_transfer_id": transfer.id,
                        "donation_id": locked.id,
                        "merchant_account_id": merchant_account_id,
                        "amount": str(locked.amount),
                        "gateway_transfer_id": transfer.gateway_transfer_id,
                    },
                )

    if blocked_message:
        raise SettlementExecutionError(blocked_message)
    if execution_error:
        raise SettlementExecutionError(execution_error)
    return transfer
