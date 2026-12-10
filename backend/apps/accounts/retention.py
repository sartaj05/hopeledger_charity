from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.business_support.models import SupportTicket
from apps.donations.models import (
    Donation,
    DonationTransaction,
    FCRADonorVerification,
    RazorpayWebhookEvent,
    TaxComplianceRecord,
)
from apps.notifications.models import Notification, PushDelivery

from .models import DataRightsRequest, PhoneVerificationCode


LEGAL_RECORD_EXCEPTIONS = (
    "Donation",
    "DonationTransaction",
    "TaxComplianceRecord",
    "FCRADonorVerification",
    "RazorpayWebhookEvent",
    "DataRightsRequest",
    "AuditLog",
    "SupportTicket",
)


def build_retention_report(*, retention_days=None, now=None):
    now = now or timezone.now()
    retention_days = retention_days or getattr(settings, "DATA_RETENTION_DAYS", 2555)
    cutoff = now - timedelta(days=retention_days)

    expired_verification_codes = PhoneVerificationCode.objects.filter(
        expires_at__lt=now,
    )
    old_notifications = Notification.objects.filter(created_at__lt=cutoff)
    old_push_deliveries = PushDelivery.objects.filter(created_at__lt=cutoff)

    protected_counts = {
        "donations": Donation.objects.count(),
        "donation_transactions": DonationTransaction.objects.count(),
        "tax_compliance_records": TaxComplianceRecord.objects.count(),
        "fcra_verifications": FCRADonorVerification.objects.count(),
        "razorpay_webhook_events": RazorpayWebhookEvent.objects.count(),
        "data_rights_requests": DataRightsRequest.objects.count(),
        "audit_logs": AuditLog.objects.count(),
        "support_tickets": SupportTicket.objects.count(),
    }

    return {
        "retention_days": retention_days,
        "cutoff": cutoff,
        "dry_run_only": True,
        "eligible_for_cleanup": {
            "expired_phone_verification_codes": expired_verification_codes.count(),
            "old_notifications": old_notifications.count(),
            "old_push_deliveries": old_push_deliveries.count(),
        },
        "legal_record_exceptions": {
            "models": LEGAL_RECORD_EXCEPTIONS,
            "counts": protected_counts,
            "message": (
                "Donation, payment, tax, FCRA, webhook, audit, grievance, "
                "and data-rights records are never removed by this job."
            ),
        },
        "generated_at": now,
    }


def run_retention_cleanup(*, retention_days=None, now=None, execute=False):
    report = build_retention_report(retention_days=retention_days, now=now)
    if not execute:
        return report

    now = now or timezone.now()
    retention_days = retention_days or getattr(settings, "DATA_RETENTION_DAYS", 2555)
    cutoff = now - timedelta(days=retention_days)

    deleted = {
        "expired_phone_verification_codes": PhoneVerificationCode.objects.filter(
            expires_at__lt=now,
        ).delete()[0],
        "old_push_deliveries": PushDelivery.objects.filter(
            created_at__lt=cutoff,
        ).delete()[0],
        "old_notifications": Notification.objects.filter(
            created_at__lt=cutoff,
        ).delete()[0],
    }
    report["dry_run_only"] = False
    report["deleted"] = deleted
    report["executed_at"] = now
    return report
