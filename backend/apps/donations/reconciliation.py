from decimal import Decimal

from django.conf import settings

from .models import Donation, RazorpayWebhookEvent


def _first_mapping(*values):
    for value in values:
        if isinstance(value, dict):
            return value
    return {}


def _gateway_payment(raw_response):
    raw_response = raw_response if isinstance(raw_response, dict) else {}
    direct = raw_response.get("gateway_payment") or raw_response.get("payment")
    if isinstance(direct, dict) and isinstance(direct.get("entity"), dict):
        direct = direct["entity"]
    if isinstance(direct, dict):
        return direct

    webhook = raw_response.get("last_webhook")
    if isinstance(webhook, dict):
        payload = webhook.get("payload") or {}
        payment = payload.get("payment") or {}
        if isinstance(payment, dict):
            return _first_mapping(payment.get("entity"), payment)
    return {}


def _refund_record(raw_response):
    raw_response = raw_response if isinstance(raw_response, dict) else {}
    refund = raw_response.get("refund") or raw_response.get("gateway_refund")
    if isinstance(refund, dict) and isinstance(refund.get("entity"), dict):
        refund = refund["entity"]
    return refund if isinstance(refund, dict) else {}


def _transfer_records(raw_response, payment):
    raw_response = raw_response if isinstance(raw_response, dict) else {}
    transfers = payment.get("transfers") or raw_response.get("transfers")
    if isinstance(transfers, dict):
        transfers = transfers.get("items") or transfers.get("data") or []
    return transfers if isinstance(transfers, list) else []


def _money_from_paise(value):
    try:
        return str((Decimal(str(value)) / Decimal("100")).quantize(Decimal("0.01")))
    except (TypeError, ValueError, ArithmeticError):
        return None


def _merchant_for_donation(donation):
    charity = donation.charity or getattr(donation.campaign, "charity", None)
    if not charity:
        return None, None, False
    return (
        charity.organization_name,
        charity.payment_merchant_account_id,
        charity.payment_onboarding_status == "ACTIVE",
    )


def build_settlement_reconciliation(*, limit=100, status_filter=""):
    """Build a read-only settlement control report from locally stored gateway evidence."""
    try:
        limit = max(1, min(int(limit), 200))
    except (TypeError, ValueError):
        limit = 100

    donations = (
        Donation.objects.filter(
            status__in=[
                Donation.DonationStatus.SUCCESS,
                Donation.DonationStatus.REFUNDED,
            ]
        )
        .select_related("charity", "campaign__charity", "transaction")
        .prefetch_related("transaction__webhook_events")
        .order_by("-updated_at")[:limit]
    )

    rows = []
    for donation in donations:
        transaction = getattr(donation, "transaction", None)
        raw_response = transaction.raw_response if transaction else {}
        payment = _gateway_payment(raw_response)
        refund = _refund_record(raw_response)
        transfers = _transfer_records(raw_response, payment)
        merchant_name, merchant_id, merchant_ready = _merchant_for_donation(donation)
        webhook_events = list(transaction.webhook_events.all()) if transaction else []
        processed_webhooks = [
            event
            for event in webhook_events
            if event.processing_status == RazorpayWebhookEvent.ProcessingStatus.PROCESSED
        ]

        expected_paise = int(donation.amount * 100)
        payment_amount = payment.get("amount")
        payment_amount_match = (
            payment_amount is None or int(payment_amount) == expected_paise
        )
        transfer_recipients = {
            transfer.get(key)
            for transfer in transfers
            if isinstance(transfer, dict)
            for key in ("recipient", "recipient_account", "account", "linked_account_id")
            if transfer.get(key)
        }
        transfer_amount = sum(
            int(transfer.get("amount", 0) or 0)
            for transfer in transfers
            if isinstance(transfer, dict)
        )

        issues = []
        if not transaction:
            issues.append("transaction_missing")
        else:
            if not transaction.gateway_order_id:
                issues.append("order_id_missing")
            if not transaction.gateway_payment_id:
                issues.append("payment_id_missing")
            if not transaction.is_verified:
                issues.append("payment_not_verified")
        if transaction and payment and payment.get("id") and payment.get("id") != transaction.gateway_payment_id:
            issues.append("payment_id_mismatch")
        if payment and payment.get("order_id") and transaction and payment.get("order_id") != transaction.gateway_order_id:
            issues.append("order_id_mismatch")
        if not payment_amount_match:
            issues.append("amount_mismatch")
        if donation.donation_type != Donation.DonationType.HELP_REQUEST:
            if settings.PAYMENT_MERCHANT_ONBOARDING_REQUIRED and not merchant_ready:
                issues.append("merchant_not_active")
            if merchant_id and transfers and merchant_id not in transfer_recipients:
                issues.append("transfer_recipient_mismatch")
            if merchant_id and not transfers:
                issues.append("transfer_not_recorded")
        if not processed_webhooks:
            issues.append("webhook_not_processed")
        if donation.status == Donation.DonationStatus.REFUNDED:
            refund_id = refund.get("id") or transaction.refund_reference if transaction else refund.get("id")
            if not refund_id:
                issues.append("refund_not_recorded")
            elif transaction and transaction.refund_reference and refund.get("id") and refund.get("id") != transaction.refund_reference:
                issues.append("refund_reference_mismatch")

        row_status = "MATCHED" if not issues else "EXCEPTION"
        if status_filter and row_status != status_filter.upper():
            continue

        rows.append(
            {
                "donation_id": donation.id,
                "transaction_id": donation.transaction_id,
                "donation_status": donation.status,
                "donation_type": donation.donation_type,
                "amount": str(donation.amount),
                "payment_id": transaction.gateway_payment_id if transaction else None,
                "order_id": transaction.gateway_order_id if transaction else None,
                "payment_status": payment.get("status") or "NOT_CAPTURED",
                "payment_amount": _money_from_paise(payment_amount),
                "merchant_name": merchant_name,
                "merchant_account_id": merchant_id or None,
                "merchant_status": "ACTIVE" if merchant_ready else "NOT_READY",
                "transfer_count": len(transfers),
                "transfer_amount": _money_from_paise(transfer_amount),
                "refund_id": refund.get("id") or (transaction.refund_reference if transaction else None),
                "webhook_count": len(webhook_events),
                "processed_webhook_count": len(processed_webhooks),
                "status": row_status,
                "issues": issues,
                "updated_at": donation.updated_at,
            }
        )

    exceptions = sum(row["status"] == "EXCEPTION" for row in rows)
    return {
        "payment_mode": getattr(settings, "PAYMENT_OPERATING_MODE", "UNKNOWN"),
        "merchant_settlement_enabled": bool(
            getattr(settings, "PAYMENT_MERCHANT_SETTLEMENT_ENABLED", False)
        ),
        "summary": {
            "records": len(rows),
            "matched": len(rows) - exceptions,
            "exceptions": exceptions,
            "refunded": sum(row["donation_status"] == Donation.DonationStatus.REFUNDED for row in rows),
        },
        "results": rows,
    }
