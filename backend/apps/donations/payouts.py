from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db.models import Q

from apps.fraud.models import SettlementHold

from .models import Donation, SettlementTransfer
from .reconciliation import _gateway_payment, _merchant_for_donation, _refund_record, _transfer_records


def _decimal(value, default=Decimal("0.00")):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return default


def _money(value):
    return str(_decimal(value).quantize(Decimal("0.01")))


def _paise_to_money(value):
    return _money(_decimal(value) / Decimal("100"))


def build_charity_payout_ledger(*, charity, limit=200):
    try:
        limit = max(1, min(int(limit), 500))
    except (TypeError, ValueError):
        limit = 200

    donations = (
        Donation.objects.filter(
            Q(charity=charity) | Q(campaign__charity=charity),
            status__in=[
                Donation.DonationStatus.SUCCESS,
                Donation.DonationStatus.REFUNDED,
            ],
        )
        .select_related(
            "charity",
            "campaign__charity",
            "transaction",
            "settlement_transfer",
        )
        .order_by("-donated_at", "-created_at")[:limit]
    )

    try:
        fee_percent = _decimal(getattr(settings, "PAYMENT_PLATFORM_FEE_PERCENT", "0"))
    except Exception:
        fee_percent = Decimal("0")

    rows = []
    for donation in donations:
        transaction = getattr(donation, "transaction", None)
        raw_response = transaction.raw_response if transaction else {}
        payment = _gateway_payment(raw_response)
        refund = _refund_record(raw_response)
        transfers = _transfer_records(raw_response, payment)
        merchant_name, merchant_id, merchant_ready = _merchant_for_donation(donation)
        gross = _decimal(donation.amount)
        gateway_fee = _decimal(payment.get("fee")) / Decimal("100")
        platform_fee = (gross * fee_percent / Decimal("100")).quantize(Decimal("0.01"))
        refund_amount = _paise_to_money(refund.get("amount", 0)) if refund else "0.00"
        transfer_amount = sum(
            (
                _decimal(transfer.get("amount", 0)) / Decimal("100")
                for transfer in transfers
                if isinstance(transfer, dict)
            ),
            Decimal("0.00"),
        ).quantize(Decimal("0.01"))

        settlement_hold = (
            SettlementHold.objects.filter(
                donation=donation,
                status__in=[
                    SettlementHold.Status.ACTIVE,
                    SettlementHold.Status.CONFIRMED,
                ],
            )
            .order_by("-created_at")
            .first()
        )
        settlement_transfer = getattr(donation, "settlement_transfer", None)

        if donation.status == Donation.DonationStatus.REFUNDED:
            settlement_status = "REFUNDED"
        elif settlement_hold:
            settlement_status = "FRAUD_HOLD"
        elif settlement_transfer and settlement_transfer.status == SettlementTransfer.Status.SETTLED:
            settlement_status = "SETTLED"
        elif settlement_transfer and settlement_transfer.status == SettlementTransfer.Status.PROCESSING:
            settlement_status = "SETTLEMENT_PROCESSING"
        elif settlement_transfer and settlement_transfer.status == SettlementTransfer.Status.FAILED:
            settlement_status = "SETTLEMENT_FAILED"
        elif not transaction or not transaction.gateway_payment_id:
            settlement_status = "PAYMENT_PENDING"
        elif not merchant_ready:
            settlement_status = "BLOCKED_MERCHANT"
        elif transfers:
            settlement_status = "SETTLED"
        else:
            settlement_status = "PENDING_SETTLEMENT"

        rows.append(
            {
                "donation_id": donation.id,
                "transaction_id": donation.transaction_id,
                "donation_date": donation.donated_at or donation.created_at,
                "donation_type": donation.donation_type,
                "campaign_title": donation.campaign.title if donation.campaign else None,
                "gross_amount": _money(gross),
                "gateway_fee": _money(gateway_fee),
                "platform_fee": _money(platform_fee),
                "total_fees": _money(gateway_fee + platform_fee),
                "refund_amount": refund_amount,
                "transfer_amount": _money(transfer_amount),
                "merchant_name": merchant_name,
                "merchant_account_id": merchant_id or None,
                "payment_id": transaction.gateway_payment_id if transaction else None,
                "refund_id": refund.get("id") or (transaction.refund_reference if transaction else None),
                "transfer_count": len(transfers),
                "settlement_status": settlement_status,
                "settlement_hold": (
                    {
                        "id": settlement_hold.id,
                        "status": settlement_hold.status,
                        "risk_score": settlement_hold.risk_score,
                        "reason": settlement_hold.reason,
                    }
                    if settlement_hold
                    else None
                ),
                "settlement_transfer": (
                    {
                        "id": settlement_transfer.id,
                        "status": settlement_transfer.status,
                        "gateway_transfer_id": settlement_transfer.gateway_transfer_id,
                        "failure_message": settlement_transfer.failure_message,
                    }
                    if settlement_transfer
                    else None
                ),
            }
        )

    gross_total = sum(_decimal(row["gross_amount"]) for row in rows)
    fee_total = sum(_decimal(row["total_fees"]) for row in rows)
    refund_total = sum(_decimal(row["refund_amount"]) for row in rows)
    settled_total = sum(
        _decimal(row["transfer_amount"])
        for row in rows
        if row["settlement_status"] == "SETTLED"
    )
    return {
        "charity": {
            "id": charity.id,
            "name": charity.organization_name,
            "merchant_account_id": charity.payment_merchant_account_id or None,
            "merchant_status": charity.payment_onboarding_status,
        },
        "fee_percent": str(fee_percent),
        "summary": {
            "records": len(rows),
            "gross_amount": _money(gross_total),
            "fees": _money(fee_total),
            "refunds": _money(refund_total),
            "settled_amount": _money(settled_total),
            "pending_amount": _money(max(gross_total - refund_total - settled_total, Decimal("0"))),
        },
        "results": rows,
    }
