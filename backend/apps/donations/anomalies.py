from django.db import transaction
from django.utils import timezone

from .models import Donation, DonationTransaction, PaymentReconciliationAlert
from .reconciliation import build_settlement_reconciliation


CRITICAL_ISSUES = {
    "amount_mismatch",
    "payment_id_mismatch",
    "order_id_mismatch",
    "refund_reference_mismatch",
}


def _severity(issue_code):
    if issue_code in CRITICAL_ISSUES:
        return PaymentReconciliationAlert.Severity.CRITICAL
    if issue_code in {"merchant_not_active", "transfer_recipient_mismatch", "transfer_not_recorded"}:
        return PaymentReconciliationAlert.Severity.HIGH
    return PaymentReconciliationAlert.Severity.MEDIUM


def _alert_details(row, issue_code):
    return {
        "issue_code": issue_code,
        "donation_id": row["donation_id"],
        "transaction_id": row["transaction_id"],
        "donation_status": row["donation_status"],
        "amount": row["amount"],
        "payment_id": row["payment_id"],
        "order_id": row["order_id"],
        "payment_status": row["payment_status"],
        "merchant_account_id": row["merchant_account_id"],
        "webhook_count": row["webhook_count"],
        "processed_webhook_count": row["processed_webhook_count"],
    }


def scan_payment_reconciliation_alerts(*, limit=200):
    report = build_settlement_reconciliation(limit=limit)
    scan_started_at = timezone.now()
    active_keys = set()
    scanned_transaction_ids = set()
    created_count = 0
    reopened_count = 0

    with transaction.atomic():
        for row in report["results"]:
            transaction_id = row["transaction_id"]
            scanned_transaction_ids.add(row["donation_id"])
            for issue_code in row["issues"]:
                alert_key = f"{transaction_id}:{issue_code}"
                active_keys.add(alert_key)
                donation = Donation.objects.get(pk=row["donation_id"])
                donation_transaction = DonationTransaction.objects.filter(
                    donation=donation
                ).first()
                alert, created = PaymentReconciliationAlert.objects.get_or_create(
                    alert_key=alert_key,
                    defaults={
                        "donation": donation,
                        "donation_transaction": donation_transaction,
                        "issue_code": issue_code,
                        "severity": _severity(issue_code),
                        "details": _alert_details(row, issue_code),
                        "first_seen_at": scan_started_at,
                        "last_seen_at": scan_started_at,
                    },
                )
                if created:
                    created_count += 1
                    continue

                update_fields = ["last_seen_at", "details", "severity", "updated_at"]
                alert.last_seen_at = scan_started_at
                alert.details = _alert_details(row, issue_code)
                alert.severity = _severity(issue_code)
                if alert.status == PaymentReconciliationAlert.Status.RESOLVED:
                    alert.status = PaymentReconciliationAlert.Status.OPEN
                    alert.resolved_at = None
                    alert.resolved_by = None
                    update_fields.extend(["status", "resolved_at", "resolved_by"])
                    reopened_count += 1
                alert.save(update_fields=update_fields)

        if scanned_transaction_ids:
            stale_alerts = PaymentReconciliationAlert.objects.filter(
                donation_id__in=scanned_transaction_ids,
                status__in=[
                    PaymentReconciliationAlert.Status.OPEN,
                    PaymentReconciliationAlert.Status.ACKNOWLEDGED,
                ],
            ).exclude(alert_key__in=active_keys)
            stale_alerts.update(
                status=PaymentReconciliationAlert.Status.RESOLVED,
                resolved_at=scan_started_at,
                last_seen_at=scan_started_at,
                updated_at=scan_started_at,
            )

    open_alerts = PaymentReconciliationAlert.objects.filter(
        status=PaymentReconciliationAlert.Status.OPEN
    )
    return {
        "scanned_records": len(report["results"]),
        "created": created_count,
        "reopened": reopened_count,
        "open": open_alerts.count(),
        "critical_open": open_alerts.filter(
            severity=PaymentReconciliationAlert.Severity.CRITICAL
        ).count(),
        "report_summary": report["summary"],
    }
