import json
import csv
import hashlib
import hmac
from datetime import date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
from io import BytesIO, StringIO
from zipfile import ZIP_DEFLATED, ZipFile

from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Spacer, Table, TableStyle, Paragraph

from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from apps.common.permissions import IsAdminStepUp, IsCharityUser, IsNormalUser, IsSuperAdmin
from apps.common.pagination import PlatformPageNumberPagination
from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.notifications.models import Notification
from apps.notifications.services import create_notification, notify_superadmins

from .models import (
    Donation,
    DonationTransaction,
    RefundRequest,
    PublicLedgerEntry,
    RazorpayWebhookEvent,
    DonationReminderPreference,
    RecurringDonation,
    TaxComplianceRecord,
    FCRADonorVerification,
    PaymentReconciliationAlert,
    PaymentDispute,
)
from .serializers import (
    DonationCreateSerializer,
    DonationDetailSerializer,
    DonationListSerializer,
    DonationRecordSerializer,
    PublicLedgerSerializer,
    DonationReminderPreferenceSerializer,
    RecurringDonationCreateSerializer,
    RecurringDonationSerializer,
    RazorpayRecurringVerifySerializer,
    TaxComplianceRecordSerializer,
)
from .payment_modes import PaymentModeError, payment_capabilities

from django.conf import settings


def apply_ledger_date_filters(queryset, params):
    for parameter, lookup in (
        ("date_from", "donated_at__date__gte"),
        ("date_to", "donated_at__date__lte"),
    ):
        raw_value = params.get(parameter, "").strip()
        if not raw_value:
            continue
        try:
            parsed_value = date.fromisoformat(raw_value)
        except ValueError:
            continue
        queryset = queryset.filter(**{lookup: parsed_value})
    return queryset


def build_donor_segments(user, successful_donations):
    """Return explainable segments for the authenticated donor only."""
    historical = Donation.objects.filter(
        donor=user,
        status=Donation.DonationStatus.SUCCESS,
    )
    historical_summary = historical.aggregate(
        count=Count("id"),
        amount=Sum("amount"),
    )
    count = historical_summary["count"] or 0
    amount = historical_summary["amount"] or Decimal("0.00")
    segments = []
    if count == 1:
        segments.append(
            {
                "code": "NEW_DONOR",
                "label": "New donor",
                "reason": "One successful donation is recorded.",
            }
        )
    if count >= 2:
        segments.append(
            {
                "code": "REPEAT_DONOR",
                "label": "Repeat donor",
                "reason": f"{count} successful donations are recorded.",
            }
        )
    if amount >= Decimal("50000.00"):
        segments.append(
            {
                "code": "HIGH_VALUE",
                "label": "High-value donor",
                "reason": "Lifetime successful giving is at least INR 50,000.",
            }
        )
    if historical.filter(recurring_donation__isnull=False).exists():
        segments.append(
            {
                "code": "RECURRING_SUPPORTER",
                "label": "Recurring supporter",
                "reason": "At least one successful donation came from a recurring plan.",
            }
        )
    if successful_donations.filter(
        donated_at__gte=timezone.now() - timedelta(days=90)
    ).exists():
        segments.append(
            {
                "code": "RECENTLY_ACTIVE",
                "label": "Recently active",
                "reason": "A successful donation was made in the last 90 days.",
            }
        )
    return segments

from .serializers import (
    DonationCreateSerializer,
    DonationDetailSerializer,
    DonationListSerializer,
    DonationRecordSerializer,
    PublicLedgerSerializer,
    RazorpayOrderCreateSerializer,
    RazorpayPaymentVerifySerializer,
    FCRADonorVerificationSerializer,
    FCRADonorVerificationReviewSerializer,
    PaymentDisputeSerializer,
    PaymentDisputeUpdateSerializer,
)

from .services import (
    amount_to_paise,
    checkout_idempotency_data,
    create_razorpay_order_for_donation,
    create_razorpay_subscription_for_recurring,
    mark_donation_failed_after_payment,
    mark_donation_successful_after_payment,
    verify_razorpay_signature,
    verify_razorpay_subscription_signature,
    refund_donation,
    reconcile_pending_donation_payment,
    reconcile_razorpay_payment,
    verify_razorpay_webhook_signature,
    mark_recurring_donation_authorized,
    mark_recurring_charge_failed,
    record_recurring_charge,
    update_razorpay_subscription,
)
from .tax_compliance import ensure_tax_compliance_record
from .receipt_pdf import build_tax_receipt_pdf
from .reconciliation import build_settlement_reconciliation
from .payouts import build_charity_payout_ledger
from .settlement import SettlementExecutionError, execute_charity_settlement


def razorpay_order_response(
    *, message, order, donation, response_status, idempotency_key=None
):
    payload = {
        "message": message,
        "key_id": settings.RAZORPAY_KEY_ID,
        "order": {
            "id": order.get("id"),
            "amount": order.get("amount"),
            "currency": order.get("currency"),
            "receipt": order.get("receipt"),
            "status": order.get("status"),
        },
        "donation": DonationRecordSerializer(donation).data,
    }
    if idempotency_key:
        payload["idempotency_key"] = idempotency_key
    return Response(payload, status=response_status)


def fcra_verification_queryset_for(request):
    queryset = FCRADonorVerification.objects.select_related(
        "donation",
        "donation__donor",
        "donation__charity",
        "donation__campaign",
        "donation__campaign__charity",
        "reviewer",
    )
    role = getattr(request.user, "role", None)

    if role == "NORMAL_USER":
        return queryset.filter(donation__donor=request.user)

    if role == "CHARITY":
        charity = getattr(request.user, "charity_profile", None)
        if not charity:
            return queryset.none()
        return queryset.filter(
            Q(donation__charity=charity)
            | Q(donation__campaign__charity=charity)
        ).distinct()

    if role in {"SUPERADMIN", "VERIFICATION_OFFICER"}:
        return queryset

    return queryset.none()


class FCRADonorVerificationListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if getattr(request.user, "role", None) not in {
            "NORMAL_USER",
            "CHARITY",
            "SUPERADMIN",
            "VERIFICATION_OFFICER",
        }:
            return Response(
                {"detail": "You do not have permission to view FCRA records."},
                status=status.HTTP_403_FORBIDDEN,
            )

        records = fcra_verification_queryset_for(request)
        data = FCRADonorVerificationSerializer(records, many=True).data
        return Response(
            {
                "results": data,
                "summary": {
                    "total": len(data),
                    "pending": sum(item["status"] == "PENDING" for item in data),
                    "approved": sum(item["status"] == "APPROVED" for item in data),
                    "rejected": sum(item["status"] == "REJECTED" for item in data),
                },
            },
            status=status.HTTP_200_OK,
        )


class FCRADonorVerificationReviewAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        reviewer_role = getattr(request.user, "role", None)
        if reviewer_role not in {"CHARITY", "SUPERADMIN", "VERIFICATION_OFFICER"}:
            return Response(
                {"detail": "Only the receiving charity or an authorized reviewer can review FCRA records."},
                status=status.HTTP_403_FORBIDDEN,
            )

        record = generics.get_object_or_404(
            FCRADonorVerification.objects.select_related(
                "donation",
                "donation__charity",
                "donation__campaign",
                "donation__campaign__charity",
            ),
            pk=pk,
        )

        if reviewer_role == "CHARITY":
            charity = getattr(request.user, "charity_profile", None)
            receiving_charity = record.donation.charity
            if (
                record.donation.campaign
                and record.donation.campaign.charity_id
            ):
                receiving_charity = record.donation.campaign.charity
            if not charity or receiving_charity != charity:
                return Response(
                    {"detail": "This FCRA record is not for your charity."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if record.status != FCRADonorVerification.Status.PENDING:
            return Response(
                {"detail": "This FCRA record has already been reviewed."},
                status=status.HTTP_409_CONFLICT,
            )

        review_serializer = FCRADonorVerificationReviewSerializer(data=request.data)
        review_serializer.is_valid(raise_exception=True)
        values = review_serializer.validated_data
        approved = values["action"] == "APPROVE"

        record.status = (
            FCRADonorVerification.Status.APPROVED
            if approved
            else FCRADonorVerification.Status.REJECTED
        )
        record.document_reference = values.get("document_reference", "").strip()
        record.review_note = values.get("review_note", "").strip()
        record.reviewer = request.user
        record.reviewed_at = timezone.now()
        record.save(
            update_fields=[
                "status",
                "document_reference",
                "review_note",
                "reviewer",
                "reviewed_at",
                "updated_at",
            ]
        )

        if not approved and record.donation.status == Donation.DonationStatus.PENDING:
            record.donation.status = Donation.DonationStatus.FAILED
            record.donation.save(update_fields=["status", "updated_at"])

        create_audit_log(
            request=request,
            target=record.donation,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=(
                f"FCRA donor verification {record.status.lower()} for "
                f"donation {record.donation.transaction_id}."
            ),
            metadata={
                "fcra_verification_id": record.id,
                "donation_id": record.donation_id,
                "status": record.status,
                "reviewer_id": request.user.id,
            },
        )

        return Response(
            FCRADonorVerificationSerializer(record).data,
            status=status.HTTP_200_OK,
        )


class PaymentCapabilitiesAPIView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "payment"

    def get(self, request):
        return Response(payment_capabilities(), status=status.HTTP_200_OK)


class DonationCreateAPIView(generics.CreateAPIView):
    serializer_class = DonationCreateSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "payment"

    def create(self, request, *args, **kwargs):
        if not settings.DEBUG:
            return Response(
                {
                    "message": "Mock donations are disabled outside development."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.get_serializer(
            data=request.data,
            context={"request": request},
        )
        try:
            serializer.is_valid(raise_exception=True)
        except serializers.ValidationError:
            create_audit_log(
                request=request,
                action_type=AuditLog.ActionType.DONATION_VALIDATION_FAILED,
                severity=AuditLog.Severity.MEDIUM,
                target_model="Donation",
                target_display="Mock donation",
                message="Mock donation validation failed.",
                metadata={"donation_type": request.data.get("donation_type", "")},
            )
            raise

        donation = serializer.save()

        if donation.donor_source_classification == Donation.SourceClassification.FOREIGN:
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_VALIDATION_FAILED,
                severity=AuditLog.Severity.HIGH,
                message=(
                    f"Mock foreign-source donation {donation.transaction_id} is "
                    "pending FCRA donor verification."
                ),
                metadata={
                    "donation_id": donation.id,
                    "fcra_verification_id": donation.fcra_verification.id,
                    "status": donation.fcra_verification.status,
                },
            )
            return Response(
                {
                    "message": "Foreign-source donation is pending FCRA donor verification.",
                    "fcra_verification_required": True,
                    "donation": DonationRecordSerializer(donation).data,
                },
                status=status.HTTP_202_ACCEPTED,
            )

        create_audit_log(
            request=request,
            target=donation,
            action_type=AuditLog.ActionType.DONATION_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Mock donation {donation.transaction_id} was created.",
            metadata={
                "donation_id": donation.id,
                "amount": str(donation.amount),
                "donation_type": donation.donation_type,
                "gateway": "MOCK",
            },
        )

        create_notification(
            recipient=request.user,
            notification_type=Notification.NotificationType.DONATION_SUCCESSFUL,
            title="Donation successful",
            message=f"Your donation of ₹{donation.amount} was completed successfully.",
            target=donation,
            target_url="/user/donations",
            metadata={
                "donation_id": donation.id,
                "transaction_id": donation.transaction_id,
                "amount": str(donation.amount),
                "donation_type": donation.donation_type,
            },
        )

        if (
            donation.donation_type == Donation.DonationType.HELP_REQUEST
            and donation.help_request
        ):
            create_notification(
                recipient=donation.help_request.requester,
                notification_type=Notification.NotificationType.DONATION_RECEIVED,
                title="Donation received for your help request",
                message=f"Your help request received ₹{donation.amount}.",
                target=donation,
                target_url="/user/help-requests",
                metadata={
                    "donation_id": donation.id,
                    "transaction_id": donation.transaction_id,
                    "amount": str(donation.amount),
                    "help_request_id": donation.help_request_id,
                },
            )

        if (
            donation.donation_type == Donation.DonationType.CHARITY
            and donation.charity
        ):
            create_notification(
                recipient=donation.charity.user,
                notification_type=Notification.NotificationType.DONATION_RECEIVED,
                title="Donation received for your charity",
                message=f"Your charity received ₹{donation.amount}.",
                target=donation,
                target_url="/charity/donations",
                metadata={
                    "donation_id": donation.id,
                    "transaction_id": donation.transaction_id,
                    "amount": str(donation.amount),
                    "charity_id": donation.charity_id,
                },
            )

        if (
            donation.donation_type == Donation.DonationType.CAMPAIGN
            and donation.campaign
            and donation.campaign.charity
        ):
            create_notification(
                recipient=donation.campaign.charity.user,
                notification_type=Notification.NotificationType.DONATION_RECEIVED,
                title="Donation received for your campaign",
                message=f"Campaign '{donation.campaign.title}' received ₹{donation.amount}.",
                target=donation,
                target_url="/charity/donations",
                metadata={
                    "donation_id": donation.id,
                    "transaction_id": donation.transaction_id,
                    "amount": str(donation.amount),
                    "campaign_id": donation.campaign_id,
                    "campaign_title": donation.campaign.title,
                },
            )

        notify_superadmins(
            notification_type=Notification.NotificationType.DONATION_SUCCESSFUL,
            title="New donation recorded",
            message=f"Donation {donation.transaction_id} of ₹{donation.amount} was recorded.",
            target=donation,
            target_url="/superadmin/donations",
            metadata={
                "donation_id": donation.id,
                "transaction_id": donation.transaction_id,
                "amount": str(donation.amount),
                "donation_type": donation.donation_type,
            },
        )

        return Response(
            {
                "message": "Donation completed successfully.",
                "donation": DonationRecordSerializer(donation).data,
            },
            status=status.HTTP_201_CREATED,
        )


class MyDonationHistoryAPIView(generics.ListAPIView):
    serializer_class = DonationListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            Donation.objects.filter(donor=self.request.user)
            .select_related(
                "donor",
                "charity",
                "campaign",
                "campaign__charity",
                "help_request",
            )
            .order_by("-created_at")
        )

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_HISTORY_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Donation",
            target_display="My donation history",
            message="User donation history was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data)},
        )
        return response


class DonorAnalyticsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]

    def get(self, request):
        try:
            period_days = int(request.query_params.get("days", 365))
        except (TypeError, ValueError):
            period_days = 365

        if period_days not in {30, 90, 365}:
            period_days = 365

        now = timezone.now()
        period_start = now - timedelta(days=period_days - 1)
        donations = Donation.objects.filter(
            donor=request.user,
            donated_at__gte=period_start,
        ).select_related("charity", "campaign", "help_request")
        successful = donations.filter(status=Donation.DonationStatus.SUCCESS)

        successful_summary = successful.aggregate(
            count=Count("id"),
            amount=Sum("amount"),
        )
        refunded_summary = donations.filter(
            status=Donation.DonationStatus.REFUNDED,
        ).aggregate(amount=Sum("amount"))

        type_labels = dict(Donation.DonationType.choices)
        donation_mix = [
            {
                "type": row["donation_type"],
                "label": type_labels.get(row["donation_type"], row["donation_type"]),
                "count": row["count"],
                "amount": str(row["amount"] or 0),
            }
            for row in successful.values("donation_type")
            .annotate(count=Count("id"), amount=Sum("amount"))
            .order_by("-amount", "donation_type")
        ]

        monthly_trend = []
        for row in (
            successful.annotate(month=TruncMonth("donated_at"))
            .values("month")
            .annotate(count=Count("id"), amount=Sum("amount"))
            .order_by("month")
        ):
            month = row["month"]
            monthly_trend.append(
                {
                    "month": month.date().isoformat() if month else None,
                    "label": month.strftime("%b %Y") if month else "Unknown",
                    "count": row["count"],
                    "amount": str(row["amount"] or 0),
                }
            )

        destination_totals = {}
        for donation in successful:
            if donation.campaign_id and donation.campaign:
                key = f"campaign:{donation.campaign_id}"
                destination = {
                    "type": "CAMPAIGN",
                    "id": donation.campaign_id,
                    "name": donation.campaign.title,
                }
            elif donation.charity_id and donation.charity:
                key = f"charity:{donation.charity_id}"
                destination = {
                    "type": "CHARITY",
                    "id": donation.charity_id,
                    "name": donation.charity.organization_name,
                }
            elif donation.help_request_id and donation.help_request:
                key = f"help_request:{donation.help_request_id}"
                destination = {
                    "type": "HELP_REQUEST",
                    "id": donation.help_request_id,
                    "name": donation.help_request.title,
                }
            else:
                key = "platform"
                destination = {"type": "OTHER", "id": None, "name": "HopeLedger"}

            item = destination_totals.setdefault(
                key,
                {**destination, "count": 0, "amount": 0},
            )
            item["count"] += 1
            item["amount"] += donation.amount

        top_destinations = sorted(
            destination_totals.values(),
            key=lambda item: (item["amount"], item["count"]),
            reverse=True,
        )[:5]
        for item in top_destinations:
            item["amount"] = str(item["amount"])

        giving_months = {
            (month.year, month.month)
            for month in successful.values_list("donated_at", flat=True)
            if month
        }
        current_month = (now.year, now.month)
        current_streak = 0
        cursor = current_month
        while cursor in giving_months:
            current_streak += 1
            year, month = cursor
            cursor = (year - 1, 12) if month == 1 else (year, month - 1)

        sorted_months = sorted(giving_months)
        best_streak = 0
        run = 0
        previous = None
        for year, month in sorted_months:
            if previous is not None:
                previous_year, previous_month = previous
                is_next = (year == previous_year and month == previous_month + 1) or (
                    previous_month == 12 and year == previous_year + 1 and month == 1
                )
                if not is_next:
                    run = 0
            run += 1
            best_streak = max(best_streak, run)
            previous = (year, month)

        successful_count = successful.count()
        receipt_queryset = successful.filter(tax_receipt_number__isnull=False)
        receipt_summary = {
            "issued": receipt_queryset.count(),
            "sent": receipt_queryset.filter(
                tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.SENT,
            ).count(),
            "pending": receipt_queryset.filter(
                tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.PENDING,
            ).count(),
            "failed": receipt_queryset.filter(
                tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.FAILED,
            ).count(),
        }

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_HISTORY_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="DonorAnalytics",
            target_display="Donor giving analytics",
            message="A donor viewed their giving analytics.",
            metadata={"period_days": period_days},
        )

        return Response(
            {
                "message": "Donor analytics loaded successfully.",
                "period_days": period_days,
                "period_start": period_start.date().isoformat(),
                "overview": {
                    "successful_count": successful_count,
                    "successful_amount": str(successful_summary["amount"] or 0),
                    "average_amount": str(
                        (successful_summary["amount"] or 0) / successful_count
                        if successful_count
                        else 0
                    ),
                    "refunded_amount": str(refunded_summary["amount"] or 0),
                },
                "monthly_trend": monthly_trend,
                "donation_mix": donation_mix,
                "top_destinations": top_destinations,
                "giving_streak": {
                    "current_months": current_streak,
                    "best_months": best_streak,
                    "active_months": len(giving_months),
                },
                "receipt_summary": receipt_summary,
                "segments": build_donor_segments(request.user, successful),
            },
            status=status.HTTP_200_OK,
        )


class DonorAnalyticsExportAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]

    def get(self, request):
        try:
            period_days = int(request.query_params.get("days", 365))
        except (TypeError, ValueError):
            period_days = 365
        if period_days not in {30, 90, 365}:
            period_days = 365

        now = timezone.now()
        period_start = now - timedelta(days=period_days - 1)
        successful = Donation.objects.filter(
            donor=request.user,
            status=Donation.DonationStatus.SUCCESS,
            donated_at__gte=period_start,
        ).select_related("charity", "campaign", "help_request")
        summary = successful.aggregate(count=Count("id"), amount=Sum("amount"))

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="hopeledger-donor-analytics-{period_days}d.csv"'
        )
        writer = csv.writer(response)
        writer.writerow(
            [
                "record_type",
                "period_days",
                "period_start",
                "segment_code",
                "segment_label",
                "month",
                "destination_type",
                "destination_id",
                "destination_name",
                "donation_count",
                "amount",
            ]
        )
        writer.writerow(
            [
                "SUMMARY",
                period_days,
                period_start.date().isoformat(),
                "",
                "",
                "",
                "",
                "",
                "",
                summary["count"] or 0,
                str(summary["amount"] or 0),
            ]
        )
        for segment in build_donor_segments(request.user, successful):
            writer.writerow(
                [
                    "SEGMENT",
                    period_days,
                    period_start.date().isoformat(),
                    segment["code"],
                    segment["label"],
                    "",
                    "",
                    "",
                    segment["reason"],
                    "",
                    "",
                ]
            )
        for row in (
            successful.annotate(month=TruncMonth("donated_at"))
            .values("month")
            .annotate(count=Count("id"), amount=Sum("amount"))
            .order_by("month")
        ):
            writer.writerow(
                [
                    "MONTH",
                    period_days,
                    period_start.date().isoformat(),
                    "",
                    "",
                    row["month"].date().isoformat() if row["month"] else "",
                    "",
                    "",
                    "",
                    row["count"],
                    str(row["amount"] or 0),
                ]
            )
        for donation in successful.order_by("donated_at", "id"):
            if donation.campaign_id and donation.campaign:
                destination = ("CAMPAIGN", donation.campaign_id, donation.campaign.title)
            elif donation.charity_id and donation.charity:
                destination = (
                    "CHARITY",
                    donation.charity_id,
                    donation.charity.organization_name,
                )
            elif donation.help_request_id and donation.help_request:
                destination = (
                    "HELP_REQUEST",
                    donation.help_request_id,
                    donation.help_request.title,
                )
            else:
                destination = ("OTHER", "", "HopeLedger")
            writer.writerow(
                [
                    "DONATION",
                    period_days,
                    period_start.date().isoformat(),
                    "",
                    "",
                    "",
                    destination[0],
                    destination[1],
                    destination[2],
                    1,
                    str(donation.amount),
                ]
            )
        return response


class MyDonationExportAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        donations = Donation.objects.filter(donor=request.user).select_related(
            "charity", "campaign", "help_request"
        ).order_by("-created_at")
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="my-donations.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "Transaction ID",
                "Donation Date",
                "Donation Type",
                "Receiver",
                "Amount",
                "Status",
                "Anonymous",
                "Public Ledger",
            ]
        )
        for donation in donations:
            writer.writerow(
                [
                    donation.transaction_id,
                    donation.donated_at or donation.created_at,
                    donation.get_donation_type_display(),
                    donation.receiver_name,
                    donation.amount,
                    donation.get_status_display(),
                    "YES" if donation.is_anonymous else "NO",
                    "YES" if donation.is_public else "NO",
                ]
            )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Donation",
            target_display="My donation CSV export",
            message="A donor downloaded their donation history export.",
            metadata={"record_count": donations.count(), "export": "csv"},
        )
        return response


class MyDonationDetailAPIView(generics.RetrieveAPIView):
    serializer_class = DonationDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            Donation.objects.filter(donor=self.request.user)
            .select_related(
                "donor",
                "charity",
                "campaign",
                "campaign__charity",
                "help_request",
            )
        )

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        donation = self.get_object()

        create_audit_log(
            request=request,
            target=donation,
            action_type=AuditLog.ActionType.DONATION_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Donor viewed donation {donation.transaction_id}.",
            metadata={"donation_id": donation.id, "transaction_id": donation.transaction_id},
        )

        return response


class DonationReceiptAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        donation = generics.get_object_or_404(
            Donation.objects.select_related(
                "donor", "charity", "campaign", "help_request"
            ),
            pk=pk,
            donor=request.user,
        )

        if donation.status not in {
            Donation.DonationStatus.SUCCESS,
            Donation.DonationStatus.REFUNDED,
        }:
            return Response(
                {"message": "A receipt is available only for completed donations."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        receipt_status = "Refunded" if donation.status == Donation.DonationStatus.REFUNDED else "Successful"
        content = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Donation Receipt {escape(donation.transaction_id)}</title>
<style>body{{font-family:Arial,sans-serif;color:#102a43;max-width:720px;margin:40px auto;padding:24px}}h1{{color:#164e7a}}.card{{border:1px solid #d9e2ec;border-radius:16px;padding:24px}}.row{{display:flex;justify-content:space-between;border-bottom:1px solid #e6edf3;padding:12px 0}}.label{{color:#627d98}}.amount{{font-size:24px;font-weight:700;color:#c98a00}}</style>
</head><body><div class="card"><h1>Charity Trust Donation Receipt</h1>
<p>Thank you for supporting verified social impact.</p>
<div class="row"><span class="label">Transaction ID</span><strong>{escape(donation.transaction_id)}</strong></div>
<div class="row"><span class="label">Donor</span><strong>{escape(donation.donor.get_full_name() or donation.donor.email)}</strong></div>
<div class="row"><span class="label">Purpose</span><strong>{escape(donation.receiver_name)}</strong></div>
<div class="row"><span class="label">Donation date</span><strong>{escape(str(donation.donated_at or donation.created_at))}</strong></div>
<div class="row"><span class="label">Status</span><strong>{receipt_status}</strong></div>
<p class="amount">₹{donation.amount}</p>
<p>This receipt is generated from the platform transaction record. Tax-deduction eligibility depends on the receiving organization’s applicable registration and certificate.</p>
</div></body></html>"""

        response = HttpResponse(content, content_type="text/html; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="receipt-{donation.transaction_id}.html"'
        )
        return response


class DonationReceiptPdfAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        donation = generics.get_object_or_404(
            Donation.objects.select_related(
                "donor", "charity", "campaign", "help_request"
            ),
            pk=pk,
            donor=request.user,
        )

        if donation.status not in {
            Donation.DonationStatus.SUCCESS,
            Donation.DonationStatus.REFUNDED,
        }:
            return Response(
                {"message": "A receipt is available only for completed donations."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        buffer = BytesIO()
        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=20 * mm,
            leftMargin=20 * mm,
            topMargin=20 * mm,
            bottomMargin=20 * mm,
        )
        styles = getSampleStyleSheet()
        status_label = "Refunded" if donation.status == Donation.DonationStatus.REFUNDED else "Successful"
        story = [
            Paragraph("Charity Trust Donation Receipt", styles["Title"]),
            Spacer(1, 8 * mm),
            Paragraph("Thank you for supporting verified social impact.", styles["BodyText"]),
            Spacer(1, 8 * mm),
            Table(
                [
                    ["Transaction ID", donation.transaction_id],
                    ["Donor", donation.donor.get_full_name() or donation.donor.email],
                    ["Purpose", donation.receiver_name],
                    ["Donation date", str(donation.donated_at or donation.created_at)],
                    ["Status", status_label],
                    ["Amount", f"INR {donation.amount}"],
                ],
                colWidths=[45 * mm, 115 * mm],
                style=TableStyle([
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eaf2f8")),
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#bcccdc")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d9e2ec")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 8),
                ]),
            ),
            Spacer(1, 8 * mm),
            Paragraph(
                "Tax-deduction eligibility depends on the receiving organization’s applicable registration and certificate.",
                styles["BodyText"],
            ),
        ]
        document.build(story)
        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="receipt-{donation.transaction_id}.pdf"'
        )
        return response


class MyTaxReceiptBundleAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, financial_year):
        parts = financial_year.split("-")
        try:
            valid_year = (
                len(parts) == 2
                and len(parts[0]) == 4
                and len(parts[1]) == 2
                and int(parts[1]) == (int(parts[0]) + 1) % 100
            )
        except ValueError:
            valid_year = False
        if not valid_year:
            return Response(
                {"detail": "financial_year must use the YYYY-YY format."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        donations = (
            Donation.objects.filter(
                donor=request.user,
                status=Donation.DonationStatus.SUCCESS,
                tax_receipt_number__isnull=False,
                tax_compliance__financial_year=financial_year,
            )
            .select_related(
                "donor",
                "charity",
                "campaign",
                "campaign__charity",
                "help_request",
            )
            .order_by("donated_at", "id")
        )
        if not donations.exists():
            return Response(
                {"detail": "No issued tax receipts were found for this financial year."},
                status=status.HTTP_404_NOT_FOUND,
            )

        bundle = BytesIO()
        manifest = StringIO()
        writer = csv.writer(manifest)
        writer.writerow(
            [
                "Financial Year",
                "Tax Receipt Number",
                "Transaction ID",
                "Donation Date",
                "Amount",
                "Receiving Charity",
            ]
        )
        with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as archive:
            for donation in donations:
                receipt_number = donation.tax_receipt_number or donation.transaction_id
                safe_receipt_number = "".join(
                    character
                    for character in receipt_number
                    if character.isalnum() or character in {"-", "_"}
                )
                archive.writestr(
                    f"receipts/{safe_receipt_number}.pdf",
                    build_tax_receipt_pdf(donation),
                )
                writer.writerow(
                    [
                        financial_year,
                        receipt_number,
                        donation.transaction_id,
                        (donation.donated_at or donation.created_at).isoformat(),
                        donation.amount,
                        donation.receiver_name,
                    ]
                )
            archive.writestr("manifest.csv", manifest.getvalue().encode("utf-8-sig"))

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.MEDIUM,
            target_model="TaxComplianceRecord",
            target_display="Donor tax receipt bundle",
            message="A donor downloaded a financial-year tax receipt bundle.",
            metadata={
                "financial_year": financial_year,
                "receipt_count": donations.count(),
                "export": "tax_receipt_bundle",
            },
        )
        response = HttpResponse(bundle.getvalue(), content_type="application/zip")
        response["Content-Disposition"] = (
            f'attachment; filename="hopeledger-tax-receipts-{financial_year}.zip"'
        )
        return response


def receipt_delivery_data(donation):
    return {
        "id": donation.id,
        "transaction_id": donation.transaction_id,
        "donor_email": donation.donor.email if donation.donor else None,
        "amount": str(donation.amount),
        "tax_receipt_number": donation.tax_receipt_number,
        "delivery_status": donation.tax_receipt_delivery_status,
        "delivery_attempts": donation.tax_receipt_delivery_attempts,
        "next_attempt_at": donation.tax_receipt_delivery_next_attempt_at,
        "delivered_at": donation.tax_receipt_delivered_at,
        "delivery_error": donation.tax_receipt_delivery_error,
        "can_retry": bool(donation.tax_receipt_number and donation.status == Donation.DonationStatus.SUCCESS),
    }


def receipt_delivery_reconciliation_summary():
    """Return counts used by the admin receipt failure dashboard."""
    issued = Donation.objects.filter(
        status=Donation.DonationStatus.SUCCESS,
        tax_receipt_number__isnull=False,
    )
    eligible_filter = (
        Q(
            charity__is_80g_eligible=True,
            charity__tax_approval_number__gt="",
        )
        | Q(
            campaign__charity__is_80g_eligible=True,
            campaign__charity__tax_approval_number__gt="",
        )
    )
    eligible = Donation.objects.filter(
        status=Donation.DonationStatus.SUCCESS,
    ).filter(eligible_filter)
    counts = issued.aggregate(
        issued=Count("id"),
        pending=Count(
            "id",
            filter=Q(
                tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.PENDING
            ),
        ),
        sent=Count(
            "id",
            filter=Q(
                tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.SENT
            ),
        ),
        failed=Count(
            "id",
            filter=Q(
                tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.FAILED
            ),
        ),
        sent_without_timestamp=Count(
            "id",
            filter=Q(
                tax_receipt_delivery_status=Donation.TaxReceiptDeliveryStatus.SENT,
                tax_receipt_delivered_at__isnull=True,
            ),
        ),
    )
    return {
        "eligible_successful_donations": eligible.count(),
        "issued": counts["issued"],
        "missing_receipt_number": eligible.filter(
            tax_receipt_number__isnull=True
        ).count(),
        "pending": counts["pending"],
        "sent": counts["sent"],
        "failed": counts["failed"],
        "sent_without_timestamp": counts["sent_without_timestamp"],
    }


class MyReceiptDeliveryStatusAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        donation = generics.get_object_or_404(
            Donation.objects.select_related("donor"),
            pk=pk,
            donor=request.user,
        )
        return Response(receipt_delivery_data(donation), status=status.HTTP_200_OK)


class MyReceiptDeliveryRetryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        donation = generics.get_object_or_404(
            Donation.objects.select_related("donor"),
            pk=pk,
            donor=request.user,
        )
        if not donation.tax_receipt_number or donation.status != Donation.DonationStatus.SUCCESS:
            return Response({"detail": "An issued receipt is required before delivery can be retried."}, status=status.HTTP_400_BAD_REQUEST)
        donation.tax_receipt_delivery_status = Donation.TaxReceiptDeliveryStatus.PENDING
        donation.tax_receipt_delivery_next_attempt_at = timezone.now()
        donation.tax_receipt_delivery_error = ""
        donation.save(update_fields=["tax_receipt_delivery_status", "tax_receipt_delivery_next_attempt_at", "tax_receipt_delivery_error", "updated_at"])
        return Response(receipt_delivery_data(donation), status=status.HTTP_200_OK)


class AdminReceiptDeliveryListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        receipts = Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS,
            tax_receipt_number__isnull=False,
        ).select_related("donor", "charity").order_by("-updated_at")
        receipt_status = request.query_params.get("status", "").strip()
        if receipt_status:
            receipts = receipts.filter(tax_receipt_delivery_status=receipt_status)
        results = [receipt_delivery_data(donation) for donation in receipts[:500]]
        return Response(
            {
                "summary": {
                    "records": len(results),
                    **receipt_delivery_reconciliation_summary(),
                },
                "results": results,
            },
            status=status.HTTP_200_OK,
        )


class AdminReceiptDeliveryRetryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        donation = generics.get_object_or_404(
            Donation.objects.select_related("donor"),
            pk=pk,
            status=Donation.DonationStatus.SUCCESS,
            tax_receipt_number__isnull=False,
        )
        donation.tax_receipt_delivery_status = Donation.TaxReceiptDeliveryStatus.PENDING
        donation.tax_receipt_delivery_next_attempt_at = timezone.now()
        donation.tax_receipt_delivery_error = ""
        donation.save(update_fields=["tax_receipt_delivery_status", "tax_receipt_delivery_next_attempt_at", "tax_receipt_delivery_error", "updated_at"])
        create_audit_log(
            request=request,
            target=donation,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Receipt delivery retry queued for donation {donation.transaction_id}.",
            metadata={"donation_id": donation.id, "receipt_number": donation.tax_receipt_number},
        )
        return Response(receipt_delivery_data(donation), status=status.HTTP_200_OK)


class TaxDonationExportAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        donations = Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS,
            charity__is_80g_eligible=True,
            charity__tax_approval_number__gt="",
        ).select_related("donor", "charity").order_by("donated_at")
        for donation in donations:
            ensure_tax_compliance_record(donation)

        records = TaxComplianceRecord.objects.filter(
            donation__status=Donation.DonationStatus.SUCCESS,
        ).select_related("donation").order_by("donation_date")
        financial_year = request.query_params.get("financial_year", "").strip()
        if financial_year:
            records = records.filter(financial_year=financial_year)

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="hopeledger-form-10bd-preparation.csv"'
        writer = csv.writer(response)
        writer.writerow([
            "Financial Year",
            "Transaction ID",
            "Donation Date",
            "Donor Name",
            "Donor Email",
            "Donor PAN",
            "Donation Amount",
            "Donee Name",
            "Donee PAN",
            "Donee Registration Number",
            "80G Approval Number",
            "Form 10BD Status",
            "Form 10BD Reference",
            "Form 10BE Number",
        ])
        for record in records:
            donation = record.donation
            writer.writerow([
                record.financial_year,
                donation.transaction_id,
                record.donation_date.isoformat(),
                record.donor_name,
                record.donor_email,
                record.donor_pan_number,
                record.donation_amount,
                record.donee_name,
                record.donee_pan_number,
                record.donee_registration_number,
                record.donee_80g_approval_number,
                record.form_10bd_status,
                record.form_10bd_reference,
                record.form_10be_number,
            ])
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.HIGH,
            target_model="TaxComplianceRecord",
            target_display="Form 10BD preparation export",
            message="A Form 10BD preparation export was downloaded.",
            metadata={"record_count": records.count(), "financial_year": financial_year},
        )
        return response


class TaxComplianceIssueForm10BEAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        record = generics.get_object_or_404(
            TaxComplianceRecord.objects.select_related("donation"),
            donation_id=pk,
        )
        form_10bd_reference = str(request.data.get("form_10bd_reference", "")).strip()
        form_10be_number = str(request.data.get("form_10be_number", "")).strip()
        if not form_10bd_reference or not form_10be_number:
            return Response(
                {
                    "message": (
                        "The filed Form 10BD reference and official Form 10BE number "
                        "are required before issuing the donor document."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        record.form_10bd_status = TaxComplianceRecord.Form10BDStatus.REPORTED
        record.form_10bd_reference = form_10bd_reference
        record.form_10be_status = TaxComplianceRecord.Form10BEStatus.ISSUED
        record.form_10be_number = form_10be_number
        record.form_10be_issued_at = timezone.now()
        record.save(
            update_fields=[
                "form_10bd_status",
                "form_10bd_reference",
                "form_10be_status",
                "form_10be_number",
                "form_10be_issued_at",
                "updated_at",
            ]
        )
        create_audit_log(
            request=request,
            target=record.donation,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.HIGH,
            message=f"Form 10BE {record.form_10be_number} was recorded for donation {record.donation.transaction_id}.",
            metadata={
                "donation_id": record.donation_id,
                "form_10bd_reference": record.form_10bd_reference,
                "form_10be_number": record.form_10be_number,
            },
        )
        return Response(TaxComplianceRecordSerializer(record).data, status=status.HTTP_200_OK)


def charity_tax_records_for(request):
    charity = getattr(request.user, "charity_profile", None)
    if not charity:
        return charity, TaxComplianceRecord.objects.none()
    eligible_donations = Donation.objects.filter(
        Q(charity=charity) | Q(campaign__charity=charity),
        status=Donation.DonationStatus.SUCCESS,
        charity__is_80g_eligible=True,
        charity__tax_approval_number__gt="",
    ).select_related("donor", "charity")
    for donation in eligible_donations:
        ensure_tax_compliance_record(donation)
    records = TaxComplianceRecord.objects.filter(
        Q(donation__charity=charity) | Q(donation__campaign__charity=charity),
        donation__status=Donation.DonationStatus.SUCCESS,
    ).select_related("donation").order_by("-donation_date")
    return charity, records


class CharityTaxComplianceListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get(self, request):
        charity, records = charity_tax_records_for(request)
        if not charity:
            return Response({"detail": "Charity profile is required."}, status=status.HTTP_404_NOT_FOUND)
        serializer = TaxComplianceRecordSerializer(records, many=True)
        create_audit_log(
            request=request,
            target=charity,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.HIGH,
            target_display="Charity Form 10BD/10BE dashboard",
            message="A charity viewed its tax compliance preparation records.",
            metadata={"record_count": records.count()},
        )
        return Response({"results": serializer.data, "charity": {"id": charity.id, "name": charity.organization_name, "is_80g_eligible": charity.is_80g_eligible, "tax_approval_number": charity.tax_approval_number}}, status=status.HTTP_200_OK)


class CharityTaxComplianceExportAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get(self, request):
        charity, records = charity_tax_records_for(request)
        if not charity:
            return Response({"detail": "Charity profile is required."}, status=status.HTTP_404_NOT_FOUND)
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="charity-form-10bd-10be-preparation.csv"'
        writer = csv.writer(response)
        writer.writerow(["Financial Year", "Transaction ID", "Donation Date", "Donor Name", "Donor Email", "Donor PAN", "Donation Amount", "Form 10BD Status", "Form 10BD Reference", "Form 10BE Status", "Form 10BE Number"])
        for record in records:
            writer.writerow([record.financial_year, record.donation.transaction_id, record.donation_date.isoformat(), record.donor_name, record.donor_email, record.donor_pan_number, record.donation_amount, record.form_10bd_status, record.form_10bd_reference, record.form_10be_status, record.form_10be_number])
        return response


class CharityTaxComplianceFileAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def post(self, request, pk):
        charity = getattr(request.user, "charity_profile", None)
        record = generics.get_object_or_404(
            TaxComplianceRecord.objects.select_related("donation", "donation__charity", "donation__campaign__charity"),
            donation_id=pk,
        )
        record_charity = record.donation.charity or getattr(record.donation.campaign, "charity", None)
        if not charity or record_charity != charity:
            return Response({"detail": "This tax record is not assigned to your charity."}, status=status.HTTP_403_FORBIDDEN)
        if record.form_10bd_status == TaxComplianceRecord.Form10BDStatus.PENDING_DATA:
            return Response({"detail": "Complete donor PAN and donee approval data before filing."}, status=status.HTTP_400_BAD_REQUEST)
        form_10bd_reference = str(request.data.get("form_10bd_reference", "")).strip()
        form_10be_number = str(request.data.get("form_10be_number", "")).strip()
        if not form_10bd_reference or not form_10be_number:
            return Response({"detail": "Form 10BD filing reference and official Form 10BE number are required."}, status=status.HTTP_400_BAD_REQUEST)
        record.form_10bd_status = TaxComplianceRecord.Form10BDStatus.REPORTED
        record.form_10bd_reference = form_10bd_reference
        record.form_10be_status = TaxComplianceRecord.Form10BEStatus.ISSUED
        record.form_10be_number = form_10be_number
        record.form_10be_issued_at = timezone.now()
        record.save(update_fields=["form_10bd_status", "form_10bd_reference", "form_10be_status", "form_10be_number", "form_10be_issued_at", "updated_at"])
        create_audit_log(
            request=request,
            target=record.donation,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.HIGH,
            message=f"Charity recorded Form 10BD reference {form_10bd_reference} and Form 10BE {form_10be_number}.",
            metadata={"donation_id": record.donation_id, "form_10bd_reference": form_10bd_reference, "form_10be_number": form_10be_number},
        )
        return Response(TaxComplianceRecordSerializer(record).data, status=status.HTTP_200_OK)


class MyDonationForm10BEAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        record = generics.get_object_or_404(
            TaxComplianceRecord.objects.select_related("donation", "donation__charity"),
            donation_id=pk,
            donation__donor=request.user,
            form_10be_status=TaxComplianceRecord.Form10BEStatus.ISSUED,
        )
        content = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Form 10BE {escape(record.form_10be_number)}</title>
<style>body{{font-family:Arial,sans-serif;color:#102a43;max-width:760px;margin:40px auto;padding:24px}}h1{{color:#164e7a}}.card{{border:1px solid #d9e2ec;border-radius:16px;padding:24px}}.row{{display:flex;justify-content:space-between;border-bottom:1px solid #e6edf3;padding:12px 0;gap:24px}}.label{{color:#627d98}}</style>
</head><body><div class="card"><h1>Form 10BE</h1>
<p>This donor document records the Form 10BD filing reference supplied by the eligible donee.</p>
<div class="row"><span class="label">Form 10BE number</span><strong>{escape(record.form_10be_number)}</strong></div>
<div class="row"><span class="label">Form 10BD reference</span><strong>{escape(record.form_10bd_reference)}</strong></div>
<div class="row"><span class="label">Donor</span><strong>{escape(record.donor_name)}</strong></div>
<div class="row"><span class="label">Donor PAN</span><strong>{escape(record.donor_pan_number)}</strong></div>
<div class="row"><span class="label">Donee</span><strong>{escape(record.donee_name)}</strong></div>
<div class="row"><span class="label">Donee PAN</span><strong>{escape(record.donee_pan_number)}</strong></div>
<div class="row"><span class="label">80G approval</span><strong>{escape(record.donee_80g_approval_number)}</strong></div>
<div class="row"><span class="label">Donation amount</span><strong>INR {record.donation_amount}</strong></div>
<div class="row"><span class="label">Donation date</span><strong>{escape(str(record.donation_date))}</strong></div>
</div></body></html>"""
        response = HttpResponse(content, content_type="text/html; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="form-10be-{record.form_10be_number}.html"'
        )
        return response


class RefundDonationAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        donation = generics.get_object_or_404(
            Donation.objects.select_related(
                "donor", "charity", "campaign", "campaign__charity", "help_request"
            ),
            pk=pk,
        )

        return Response(
            {
                "message": "Direct refunds are disabled. Approve a refund request through the refund workflow.",
                "donation_id": donation.id,
            },
            status=status.HTTP_409_CONFLICT,
        )


def refund_request_data(refund_request):
    donation = refund_request.donation
    return {
        "id": refund_request.id,
        "donation_id": donation.id,
        "transaction_id": donation.transaction_id,
        "amount": str(donation.amount),
        "donation_status": donation.status,
        "requester_email": refund_request.requester.email if refund_request.requester else None,
        "reason": refund_request.reason,
        "status": refund_request.status,
        "charity_review_note": refund_request.charity_review_note,
        "admin_review_note": refund_request.admin_review_note,
        "gateway_refund_id": refund_request.gateway_refund_id or None,
        "failure_message": refund_request.failure_message,
        "created_at": refund_request.created_at,
        "updated_at": refund_request.updated_at,
    }


class RefundRequestCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]

    def post(self, request, pk):
        donation = generics.get_object_or_404(
            Donation.objects.select_related("charity", "campaign__charity"),
            pk=pk,
            donor=request.user,
        )
        if donation.status != Donation.DonationStatus.SUCCESS:
            return Response({"detail": "Only successful donations can be refunded."}, status=status.HTTP_400_BAD_REQUEST)
        reason = str(request.data.get("reason", "")).strip()
        if len(reason) < 10:
            return Response({"detail": "Please provide a refund reason of at least 10 characters."}, status=status.HTTP_400_BAD_REQUEST)
        if RefundRequest.objects.filter(
            donation=donation,
            status__in=[
                RefundRequest.Status.REQUESTED,
                RefundRequest.Status.CHARITY_APPROVED,
                RefundRequest.Status.ADMIN_APPROVED,
                RefundRequest.Status.PROCESSING,
            ],
        ).exists():
            return Response({"detail": "A refund request is already in progress."}, status=status.HTTP_409_CONFLICT)
        refund_request = RefundRequest.objects.create(
            donation=donation,
            requester=request.user,
            reason=reason,
        )
        create_notification(
            recipient=request.user,
            notification_type=Notification.NotificationType.REFUND_REQUESTED,
            title="Refund request submitted",
            message=f"Your refund request for donation {donation.transaction_id} is awaiting review.",
            target=refund_request,
            target_url="/user/donations",
            metadata={"donation_id": donation.id, "refund_request_id": refund_request.id},
        )
        create_audit_log(
            request=request,
            target=refund_request,
            action_type=AuditLog.ActionType.DONATION_VIEWED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Refund requested for donation {donation.transaction_id}.",
            metadata={"donation_id": donation.id, "refund_request_id": refund_request.id},
        )
        return Response({"refund_request": refund_request_data(refund_request)}, status=status.HTTP_201_CREATED)


class MyRefundRequestListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]

    def get(self, request):
        requests = RefundRequest.objects.filter(requester=request.user).select_related("donation", "requester")
        return Response({"results": [refund_request_data(item) for item in requests]}, status=status.HTTP_200_OK)


class CharityRefundRequestListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_queryset(self, request):
        charity = getattr(request.user, "charity_profile", None)
        if not charity:
            return RefundRequest.objects.none()
        return RefundRequest.objects.filter(
            Q(donation__charity=charity) | Q(donation__campaign__charity=charity),
            status=RefundRequest.Status.REQUESTED,
        ).select_related("donation", "requester")

    def get(self, request):
        return Response({"results": [refund_request_data(item) for item in self.get_queryset(request)]}, status=status.HTTP_200_OK)


class CharityRefundRequestReviewAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def post(self, request, pk):
        charity = getattr(request.user, "charity_profile", None)
        refund_request = generics.get_object_or_404(
            RefundRequest.objects.select_related("donation", "donation__charity", "donation__campaign__charity"),
            pk=pk,
            status=RefundRequest.Status.REQUESTED,
        )
        donation_charity = refund_request.donation.charity or getattr(refund_request.donation.campaign, "charity", None)
        if not charity or donation_charity != charity:
            return Response({"detail": "This refund request is not assigned to your charity."}, status=status.HTTP_403_FORBIDDEN)
        action = str(request.data.get("action", "")).lower()
        if action not in {"approve", "reject"}:
            return Response({"detail": "Action must be approve or reject."}, status=status.HTTP_400_BAD_REQUEST)
        refund_request.status = RefundRequest.Status.CHARITY_APPROVED if action == "approve" else RefundRequest.Status.CHARITY_REJECTED
        refund_request.charity_reviewer = request.user
        refund_request.charity_review_note = str(request.data.get("note", "")).strip()
        refund_request.charity_reviewed_at = timezone.now()
        refund_request.save(update_fields=["status", "charity_reviewer", "charity_review_note", "charity_reviewed_at", "updated_at"])
        create_notification(
            recipient=refund_request.requester,
            notification_type=(
                Notification.NotificationType.REFUND_APPROVED
                if action == "approve"
                else Notification.NotificationType.REFUND_REJECTED
            ),
            title="Refund request reviewed",
            message=(
                f"The receiving charity {action}d your refund request for "
                f"donation {refund_request.donation.transaction_id}."
            ),
            target=refund_request,
            target_url="/user/donations",
            metadata={"refund_request_id": refund_request.id, "action": action},
        )
        create_audit_log(
            request=request,
            target=refund_request,
            action_type=AuditLog.ActionType.DONATION_VIEWED,
            severity=AuditLog.Severity.HIGH,
            message=f"Charity {action}d refund request {refund_request.id}.",
            metadata={"refund_request_id": refund_request.id, "action": action},
        )
        return Response({"refund_request": refund_request_data(refund_request)}, status=status.HTTP_200_OK)


class AdminRefundRequestListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        requests = RefundRequest.objects.filter(
            status__in=[RefundRequest.Status.REQUESTED, RefundRequest.Status.CHARITY_APPROVED, RefundRequest.Status.FAILED]
        ).select_related("donation", "requester")
        return Response({"results": [refund_request_data(item) for item in requests]}, status=status.HTTP_200_OK)


class AdminRefundRequestDecisionAPIView(APIView):
    permission_classes = [IsSuperAdmin, IsAdminStepUp]

    def post(self, request, pk):
        refund_request = generics.get_object_or_404(
            RefundRequest.objects.select_related("donation", "donation__transaction"),
            pk=pk,
        )
        action = str(request.data.get("action", "")).lower()
        if action == "reject":
            if refund_request.status not in {RefundRequest.Status.REQUESTED, RefundRequest.Status.CHARITY_APPROVED, RefundRequest.Status.FAILED}:
                return Response({"detail": "This refund request cannot be rejected in its current state."}, status=status.HTTP_409_CONFLICT)
            refund_request.status = RefundRequest.Status.ADMIN_REJECTED
            refund_request.admin_approver = request.user
            refund_request.admin_review_note = str(request.data.get("note", "")).strip()
            refund_request.admin_reviewed_at = timezone.now()
            refund_request.save(update_fields=["status", "admin_approver", "admin_review_note", "admin_reviewed_at", "updated_at"])
            create_notification(
                recipient=refund_request.requester,
                notification_type=Notification.NotificationType.REFUND_REJECTED,
                title="Refund request declined",
                message=f"Your refund request for donation {refund_request.donation.transaction_id} was declined.",
                target=refund_request,
                target_url="/user/donations",
                metadata={"refund_request_id": refund_request.id, "action": action},
            )
            return Response({"refund_request": refund_request_data(refund_request)}, status=status.HTTP_200_OK)
        donation_charity = refund_request.donation.charity or getattr(refund_request.donation.campaign, "charity", None)
        if (
            action != "approve"
            or refund_request.status not in {RefundRequest.Status.CHARITY_APPROVED, RefundRequest.Status.REQUESTED, RefundRequest.Status.FAILED}
            or (refund_request.status == RefundRequest.Status.REQUESTED and donation_charity)
        ):
            return Response({"detail": "Only a pending refund request can be approved."}, status=status.HTTP_409_CONFLICT)
        refund_request.status = RefundRequest.Status.PROCESSING
        refund_request.admin_approver = request.user
        refund_request.admin_review_note = str(request.data.get("note", "")).strip()
        refund_request.admin_reviewed_at = timezone.now()
        refund_request.save(update_fields=["status", "admin_approver", "admin_review_note", "admin_reviewed_at", "updated_at"])
        try:
            donation = refund_donation(donation=refund_request.donation, requested_by=request.user)
        except Exception as exc:
            refund_request.status = RefundRequest.Status.FAILED
            refund_request.failure_message = str(exc)
            refund_request.save(update_fields=["status", "failure_message", "updated_at"])
            return Response({"detail": str(exc), "refund_request": refund_request_data(refund_request)}, status=status.HTTP_400_BAD_REQUEST)
        refund_request.status = RefundRequest.Status.COMPLETED
        refund_request.gateway_refund_id = getattr(donation, "transaction", None).refund_reference if getattr(donation, "transaction", None) else ""
        refund_request.processed_at = timezone.now()
        refund_request.save(update_fields=["status", "gateway_refund_id", "processed_at", "updated_at"])
        create_audit_log(
            request=request,
            target=refund_request,
            action_type=AuditLog.ActionType.DONATION_REFUNDED,
            severity=AuditLog.Severity.HIGH,
            message=f"Refund request {refund_request.id} completed for donation {donation.transaction_id}.",
            metadata={"refund_request_id": refund_request.id, "donation_id": donation.id, "amount": str(donation.amount)},
        )
        create_notification(
            recipient=donation.donor,
            notification_type=Notification.NotificationType.REFUND_COMPLETED,
            title="Donation refunded",
            message=f"Your donation {donation.transaction_id} was refunded.",
            target=donation,
            target_url="/user/donations",
            metadata={"donation_id": donation.id, "refund_request_id": refund_request.id},
        )
        return Response({"refund_request": refund_request_data(refund_request), "donation": DonationRecordSerializer(donation).data}, status=status.HTTP_200_OK)


class CharityDonationListAPIView(generics.ListAPIView):
    serializer_class = DonationListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        charity = getattr(user, "charity_profile", None)

        if not charity:
            return Donation.objects.none()

        return (
            Donation.objects.filter(
                Q(charity=charity)
                | Q(campaign__charity=charity)
            )
            .select_related(
                "donor",
                "charity",
                "campaign",
                "campaign__charity",
                "help_request",
            )
            .order_by("-created_at")
        )

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Donation",
            target_display="Charity donation list",
            message="Charity donation list was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data), "charity_view": True},
        )
        return response


class CharityPayoutLedgerAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get(self, request):
        charity = getattr(request.user, "charity_profile", None)
        if not charity:
            return Response(
                {"detail": "Charity profile is required to view payout settlement."},
                status=status.HTTP_404_NOT_FOUND,
            )
        report = build_charity_payout_ledger(
            charity=charity,
            limit=request.query_params.get("limit", 200),
        )
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.MEDIUM,
            target=charity,
            target_display="Charity payout ledger",
            message="A charity viewed its payout settlement ledger.",
            metadata={"record_count": report["summary"]["records"]},
        )
        return Response(report, status=status.HTTP_200_OK)


class AdminDonationSettlementAPIView(APIView):
    permission_classes = [IsSuperAdmin, IsAdminStepUp]

    def post(self, request, pk):
        donation = generics.get_object_or_404(
            Donation.objects.select_related(
                "donor", "charity", "campaign__charity", "transaction"
            ),
            pk=pk,
        )
        try:
            transfer = execute_charity_settlement(donation=donation)
        except SettlementExecutionError as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_409_CONFLICT,
            )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            target=transfer,
            message=f"SuperAdmin requested settlement transfer #{transfer.id}.",
            metadata={
                "settlement_transfer_id": transfer.id,
                "donation_id": donation.id,
                "status": transfer.status,
            },
        )
        return Response(
            {
                "id": transfer.id,
                "donation_id": transfer.donation_id,
                "merchant_account_id": transfer.merchant_account_id,
                "amount": str(transfer.amount),
                "status": transfer.status,
                "gateway_transfer_id": transfer.gateway_transfer_id,
                "failure_message": transfer.failure_message,
                "retry_count": transfer.retry_count,
                "next_retry_at": transfer.next_retry_at,
                "last_failure_at": transfer.last_failure_at,
                "settled_at": transfer.settled_at,
            },
            status=status.HTTP_200_OK,
        )


class CharityDonationExportAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        charity = getattr(request.user, "charity_profile", None)
        donations = Donation.objects.none()
        if charity:
            donations = Donation.objects.filter(
                Q(charity=charity) | Q(campaign__charity=charity)
            ).select_related(
                "donor", "charity", "campaign", "help_request"
            ).order_by("-created_at")

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="charity-donations.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "Transaction ID",
                "Donation Date",
                "Donor",
                "Donation Type",
                "Purpose",
                "Amount",
                "Status",
                "Message",
            ]
        )
        for donation in donations:
            writer.writerow(
                [
                    donation.transaction_id,
                    donation.donated_at or donation.created_at,
                    "Anonymous donor" if donation.is_anonymous else donation.donor.email,
                    donation.get_donation_type_display(),
                    donation.receiver_name,
                    donation.amount,
                    donation.get_status_display(),
                    donation.message or "",
                ]
            )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Donation",
            target_display="Charity donation CSV export",
            message="A charity downloaded its received donation export.",
            metadata={"record_count": donations.count(), "export": "csv"},
        )
        return response


class SuperAdminDonationListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        donations = Donation.objects.select_related(
            "donor",
            "charity",
            "campaign",
            "campaign__charity",
            "help_request",
        ).order_by("-created_at")

        search = request.query_params.get("search", "").strip()
        donation_type = request.query_params.get("donation_type", "").strip()
        status_filter = request.query_params.get("status", "").strip()

        if search:
            donations = donations.filter(
                Q(transaction_id__icontains=search)
                | Q(donor__email__icontains=search)
                | Q(donor__username__icontains=search)
                | Q(message__icontains=search)
                | Q(charity__organization_name__icontains=search)
                | Q(campaign__title__icontains=search)
                | Q(help_request__title__icontains=search)
                | Q(help_request__full_name__icontains=search)
            )

        if donation_type:
            donations = donations.filter(donation_type=donation_type)

        if status_filter:
            donations = donations.filter(status=status_filter)

        successful_donations = donations.filter(
            status=Donation.DonationStatus.SUCCESS
        )

        pending_donations = donations.filter(
            status=Donation.DonationStatus.PENDING
        )

        failed_donations = donations.filter(
            status=Donation.DonationStatus.FAILED
        )

        total_amount = (
            successful_donations.aggregate(total=Sum("amount"))["total"] or 0
        )

        help_request_amount = (
            successful_donations.filter(
                donation_type=Donation.DonationType.HELP_REQUEST
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        charity_amount = (
            successful_donations.filter(
                donation_type=Donation.DonationType.CHARITY
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        campaign_queryset = successful_donations.filter(
            donation_type=Donation.DonationType.CAMPAIGN
        )
        campaign_amount = (
            campaign_queryset.aggregate(total=Sum("amount"))["total"] or 0
        )
        campaign_donations = campaign_queryset.count()

        paginator = PlatformPageNumberPagination()
        page = paginator.paginate_queryset(donations, request, view=self)

        response = Response(
            {
                "message": "Donation records loaded successfully.",
                "summary": {
                    "total_count": donations.count(),
                    "successful_count": successful_donations.count(),
                    "pending_count": pending_donations.count(),
                    "failed_count": failed_donations.count(),
                    "total_amount": total_amount,
                    "help_request_amount": help_request_amount,
                    "charity_amount": charity_amount,
                    "campaign_amount": campaign_amount,
                    "campaign_donations": campaign_donations,
                },
                "results": DonationRecordSerializer(page, many=True).data,
                "count": paginator.page.paginator.count,
                "next": paginator.get_next_link(),
                "previous": paginator.get_previous_link(),
            },
            status=status.HTTP_200_OK,
        )
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Donation",
            target_display="SuperAdmin donation list",
            message="SuperAdmin donation list was viewed.",
            metadata={
                "result_count": donations.count(),
                "search_used": bool(search),
                "donation_type": donation_type,
                "status": status_filter,
            },
        )
        return response


class SuperAdminDonationSummaryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_SUMMARY_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Donation",
            target_display="Donation summary",
            message="Donation summary was viewed.",
        )
        donations = Donation.objects.all()
        successful_donations = donations.filter(
            status=Donation.DonationStatus.SUCCESS
        )

        total_amount = (
            successful_donations.aggregate(total=Sum("amount"))["total"] or 0
        )

        help_request_amount = (
            successful_donations.filter(
                donation_type=Donation.DonationType.HELP_REQUEST
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        charity_amount = (
            successful_donations.filter(
                donation_type=Donation.DonationType.CHARITY
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        campaign_amount = (
            successful_donations.filter(
                donation_type=Donation.DonationType.CAMPAIGN
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        return Response(
            {
                "message": "Donation summary loaded successfully.",
                "summary": {
                    "total_donations": donations.count(),
                    "successful_donations": successful_donations.count(),
                    "pending_donations": donations.filter(
                        status=Donation.DonationStatus.PENDING
                    ).count(),
                    "failed_donations": donations.filter(
                        status=Donation.DonationStatus.FAILED
                    ).count(),
                    "total_amount": total_amount,
                    "total_help_request_donations": help_request_amount,
                    "total_charity_donations": charity_amount,
                    "total_campaign_donations": campaign_amount,
                },
            },
            status=status.HTTP_200_OK,
        )


class SettlementReconciliationAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        report = build_settlement_reconciliation(
            limit=request.query_params.get("limit", 100),
            status_filter=request.query_params.get("status", ""),
        )
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.MEDIUM,
            target_model="DonationTransaction",
            target_display="Settlement reconciliation",
            message="SuperAdmin settlement reconciliation report was viewed.",
            metadata={"record_count": report["summary"]["records"], "exceptions": report["summary"]["exceptions"]},
        )
        return Response(report, status=status.HTTP_200_OK)


def payment_reconciliation_alert_data(alert):
    return {
        "id": alert.id,
        "alert_key": alert.alert_key,
        "issue_code": alert.issue_code,
        "severity": alert.severity,
        "status": alert.status,
        "details": alert.details,
        "review_note": alert.review_note,
        "donation_id": alert.donation_id,
        "transaction_id": alert.donation.transaction_id,
        "first_seen_at": alert.first_seen_at,
        "last_seen_at": alert.last_seen_at,
        "acknowledged_at": alert.acknowledged_at,
        "acknowledged_by": alert.acknowledged_by_id,
        "resolved_at": alert.resolved_at,
        "resolved_by": alert.resolved_by_id,
    }


class PaymentReconciliationAlertListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        try:
            limit = max(1, min(int(request.query_params.get("limit", 100)), 200))
        except (TypeError, ValueError):
            limit = 100
        alerts = PaymentReconciliationAlert.objects.select_related(
            "donation",
            "donation_transaction",
            "acknowledged_by",
            "resolved_by",
        )
        status_filter = request.query_params.get("status", "").strip().upper()
        issue_code = request.query_params.get("issue_code", "").strip()
        if status_filter:
            alerts = alerts.filter(status=status_filter)
        if issue_code:
            alerts = alerts.filter(issue_code=issue_code)
        alerts = list(alerts[:limit])
        summary = {
            "open": PaymentReconciliationAlert.objects.filter(
                status=PaymentReconciliationAlert.Status.OPEN
            ).count(),
            "acknowledged": PaymentReconciliationAlert.objects.filter(
                status=PaymentReconciliationAlert.Status.ACKNOWLEDGED
            ).count(),
            "resolved": PaymentReconciliationAlert.objects.filter(
                status=PaymentReconciliationAlert.Status.RESOLVED
            ).count(),
            "critical_open": PaymentReconciliationAlert.objects.filter(
                status=PaymentReconciliationAlert.Status.OPEN,
                severity=PaymentReconciliationAlert.Severity.CRITICAL,
            ).count(),
        }
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.MEDIUM,
            target_model="PaymentReconciliationAlert",
            target_display="Payment reconciliation alerts",
            message="Payment reconciliation alerts were viewed.",
            metadata={"record_count": len(alerts), "status": status_filter, "issue_code": issue_code},
        )
        return Response(
            {
                "summary": summary,
                "results": [payment_reconciliation_alert_data(alert) for alert in alerts],
            },
            status=status.HTTP_200_OK,
        )


class PaymentReconciliationAlertUpdateAPIView(APIView):
    permission_classes = [IsSuperAdmin, IsAdminStepUp]

    def patch(self, request, pk):
        alert = generics.get_object_or_404(PaymentReconciliationAlert, pk=pk)
        next_status = str(request.data.get("status", "")).strip().upper()
        if next_status not in {
            PaymentReconciliationAlert.Status.OPEN,
            PaymentReconciliationAlert.Status.ACKNOWLEDGED,
            PaymentReconciliationAlert.Status.RESOLVED,
        }:
            return Response(
                {"detail": "status must be OPEN, ACKNOWLEDGED, or RESOLVED."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        alert.status = next_status
        alert.review_note = str(request.data.get("review_note", alert.review_note)).strip()
        update_fields = ["status", "review_note", "updated_at"]
        if next_status == PaymentReconciliationAlert.Status.ACKNOWLEDGED:
            alert.acknowledged_at = now
            alert.acknowledged_by = request.user
            update_fields.extend(["acknowledged_at", "acknowledged_by"])
        elif next_status == PaymentReconciliationAlert.Status.RESOLVED:
            alert.resolved_at = now
            alert.resolved_by = request.user
            update_fields.extend(["resolved_at", "resolved_by"])
        else:
            alert.acknowledged_at = None
            alert.acknowledged_by = None
            alert.resolved_at = None
            alert.resolved_by = None
            update_fields.extend(
                ["acknowledged_at", "acknowledged_by", "resolved_at", "resolved_by"]
            )
        alert.save(update_fields=update_fields)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            target=alert,
            message=f"Payment reconciliation alert {alert.id} was marked {next_status}.",
            metadata={"alert_id": alert.id, "status": next_status},
        )
        return Response(payment_reconciliation_alert_data(alert), status=status.HTTP_200_OK)


class SuperAdminDonationExportAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        donations = Donation.objects.select_related(
            "donor", "charity", "campaign", "help_request"
        ).order_by("-created_at")
        search = request.query_params.get("search", "").strip()
        donation_type = request.query_params.get("donation_type", "").strip()
        status_filter = request.query_params.get("status", "").strip()

        if search:
            donations = donations.filter(
                Q(transaction_id__icontains=search)
                | Q(donor__email__icontains=search)
                | Q(charity__organization_name__icontains=search)
                | Q(campaign__title__icontains=search)
                | Q(help_request__title__icontains=search)
            )
        if donation_type:
            donations = donations.filter(donation_type=donation_type)
        if status_filter:
            donations = donations.filter(status=status_filter)

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="admin-donations.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "Transaction ID",
                "Donation Date",
                "Donor",
                "Donation Type",
                "Receiver",
                "Amount",
                "Status",
                "Anonymous",
                "Public Ledger",
            ]
        )
        for donation in donations:
            writer.writerow(
                [
                    donation.transaction_id,
                    donation.donated_at or donation.created_at,
                    donation.donor.email,
                    donation.get_donation_type_display(),
                    donation.receiver_name,
                    donation.amount,
                    donation.get_status_display(),
                    "YES" if donation.is_anonymous else "NO",
                    "YES" if donation.is_public else "NO",
                ]
            )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.MEDIUM,
            target_model="Donation",
            target_display="SuperAdmin donation CSV export",
            message="SuperAdmin exported donation records.",
            metadata={
                "record_count": donations.count(),
                "export": "csv",
                "search_used": bool(search),
                "donation_type": donation_type,
                "status": status_filter,
            },
        )
        return response


class DonationStatsAPIView(SuperAdminDonationSummaryAPIView):
    pass


class PublicLedgerListAPIView(generics.ListAPIView):
    serializer_class = PublicLedgerSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = PublicLedgerEntry.objects.filter(
            is_public=True
        ).select_related("donation").order_by("-donated_at")
        queryset = apply_ledger_date_filters(queryset, self.request.query_params)

        search = self.request.query_params.get("search", "").strip()
        donation_type = self.request.query_params.get("donation_type", "").strip()

        if search:
            queryset = queryset.filter(
                Q(transaction_id__icontains=search)
                | Q(donor_display_name__icontains=search)
                | Q(receiver_display_name__icontains=search)
                | Q(donation__message__icontains=search)
            )

        if donation_type:
            queryset = queryset.filter(donation_type=donation_type)

        return queryset

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="PublicLedgerEntry",
            target_display="Public donation ledger",
            message="Public donation ledger list was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data), "public_view": True},
        )
        return response


class PublicLedgerExportAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        queryset = PublicLedgerEntry.objects.filter(
            is_public=True
        ).select_related("donation").order_by("-donated_at")
        queryset = apply_ledger_date_filters(queryset, request.query_params)
        search = request.query_params.get("search", "").strip()
        donation_type = request.query_params.get("donation_type", "").strip()

        if search:
            queryset = queryset.filter(
                Q(transaction_id__icontains=search)
                | Q(donor_display_name__icontains=search)
                | Q(receiver_display_name__icontains=search)
                | Q(donation__message__icontains=search)
            )
        if donation_type:
            queryset = queryset.filter(donation_type=donation_type)

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="public-donation-ledger.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "Transaction ID",
                "Donation Date",
                "Donor Display Name",
                "Receiver",
                "Donation Type",
                "Amount",
            ]
        )
        for entry in queryset:
            writer.writerow(
                [
                    entry.transaction_id,
                    entry.donated_at,
                    entry.donor_display_name,
                    entry.receiver_display_name,
                    entry.donation.get_donation_type_display(),
                    entry.amount,
                ]
            )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DONATION_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="PublicLedgerEntry",
            target_display="Public ledger CSV export",
            message="The public donation ledger was exported.",
            metadata={"record_count": queryset.count(), "export": "csv"},
        )
        return response


class PublicLedgerDetailAPIView(generics.RetrieveAPIView):
    serializer_class = PublicLedgerSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return PublicLedgerEntry.objects.filter(is_public=True).select_related("donation")

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        entry = self.get_object()

        create_audit_log(
            request=request,
            target=entry.donation,
            action_type=AuditLog.ActionType.DONATION_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Public ledger donation {entry.transaction_id} was viewed.",
            metadata={
                "ledger_entry_id": entry.id,
                "donation_id": entry.donation_id,
                "transaction_id": entry.transaction_id,
                "public_view": True,
            },
        )

        return response
    lookup_field = "transaction_id"

    def get_queryset(self):
        return PublicLedgerEntry.objects.filter(
            is_public=True
        ).select_related("donation")
        
        
        
class RazorpayOrderCreateAPIView(generics.CreateAPIView):
    throttle_scope = "payment"
    serializer_class = RazorpayOrderCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _replay_existing_checkout(self, request, existing, idempotency):
        if existing.checkout_request_fingerprint != idempotency["fingerprint"]:
            return Response(
                {"message": "This Idempotency-Key was already used with different checkout data."},
                status=status.HTTP_409_CONFLICT,
            )

        transaction_obj = getattr(existing, "transaction", None)
        if transaction_obj and transaction_obj.gateway_order_id:
            return razorpay_order_response(
                message="The existing Razorpay order was returned for this checkout retry.",
                order=transaction_obj.raw_response or {
                    "id": transaction_obj.gateway_order_id,
                    "status": "created",
                },
                donation=existing,
                response_status=status.HTTP_200_OK,
                idempotency_key=idempotency["raw_key"],
            )

        return Response(
            {
                "message": "The previous checkout attempt did not create a reusable payment order. Use a new Idempotency-Key.",
                "donation": DonationRecordSerializer(existing).data,
            },
            status=status.HTTP_409_CONFLICT,
        )

    def create(self, request, *args, **kwargs):
        try:
            idempotency = checkout_idempotency_data(request)
        except ValueError as error:
            return Response({"message": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        if idempotency:
            existing = Donation.objects.filter(
                donor=request.user,
                checkout_idempotency_key_hash=idempotency["key_hash"],
            ).first()
            if existing:
                return self._replay_existing_checkout(request, existing, idempotency)

        capabilities = payment_capabilities()
        donation_type = request.data.get("donation_type", "")
        if donation_type not in capabilities["supported_one_time_types"]:
            return Response(
                {"message": capabilities["message"]},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.get_serializer(
            data=request.data,
            context={"request": request},
        )
        try:
            serializer.is_valid(raise_exception=True)
        except serializers.ValidationError:
            create_audit_log(
                request=request,
                action_type=AuditLog.ActionType.PAYMENT_VALIDATION_FAILED,
                severity=AuditLog.Severity.HIGH,
                target_model="Donation",
                target_display="Razorpay order",
                message="Razorpay order validation failed.",
                metadata={"donation_type": request.data.get("donation_type", "")},
            )
            raise

        try:
            donation = serializer.save()
        except IntegrityError:
            if idempotency:
                existing = Donation.objects.filter(
                    donor=request.user,
                    checkout_idempotency_key_hash=idempotency["key_hash"],
                ).first()
                if existing:
                    return self._replay_existing_checkout(request, existing, idempotency)
            raise
        if donation.donor_source_classification == Donation.SourceClassification.FOREIGN:
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_VALIDATION_FAILED,
                severity=AuditLog.Severity.HIGH,
                message=(
                    f"Foreign-source donation {donation.transaction_id} is "
                    "pending FCRA donor verification."
                ),
                metadata={
                    "donation_id": donation.id,
                    "fcra_verification_id": donation.fcra_verification.id,
                    "status": donation.fcra_verification.status,
                },
            )
            return Response(
                {
                    "message": "Foreign-source donation is pending FCRA donor verification.",
                    "fcra_verification_required": True,
                    "donation": DonationRecordSerializer(donation).data,
                },
                status=status.HTTP_202_ACCEPTED,
            )

        try:
            order = create_razorpay_order_for_donation(donation)
        except PaymentModeError as exc:
            donation.status = Donation.DonationStatus.FAILED
            donation.save(update_fields=["status", "updated_at"])
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_VALIDATION_FAILED,
                severity=AuditLog.Severity.HIGH,
                message=f"Payment mode blocked donation {donation.transaction_id}.",
                metadata={
                    "donation_id": donation.id,
                    "error_type": exc.__class__.__name__,
                },
            )
            return Response(
                {"message": str(exc)},
                status=status.HTTP_403_FORBIDDEN,
            )
        except Exception as exc:
            donation.status = Donation.DonationStatus.FAILED
            donation.save(update_fields=["status", "updated_at"])
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_GATEWAY_FAILED,
                severity=AuditLog.Severity.CRITICAL,
                message=f"Razorpay order creation failed for donation {donation.transaction_id}.",
                metadata={
                    "donation_id": donation.id,
                    "transaction_id": donation.transaction_id,
                    "gateway": "RAZORPAY",
                    "error_type": exc.__class__.__name__,
                },
            )
            return Response(
                {
                    "message": "Unable to start the payment. Please try again.",
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        create_audit_log(
            request=request,
            target=donation,
            action_type=AuditLog.ActionType.PAYMENT_ORDER_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Razorpay order was created for donation {donation.transaction_id}.",
            metadata={
                "donation_id": donation.id,
                "transaction_id": donation.transaction_id,
                "gateway_order_id": order.get("id"),
                "amount": str(donation.amount),
                "gateway": "RAZORPAY",
            },
        )

        return razorpay_order_response(
            message="Razorpay order created successfully.",
            order=order,
            donation=donation,
            response_status=status.HTTP_201_CREATED,
            idempotency_key=idempotency["raw_key"] if idempotency else None,
        )


class DonationReminderPreferenceAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = DonationReminderPreferenceSerializer
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]

    def get_object(self):
        preference, _created = DonationReminderPreference.objects.get_or_create(
            donor=self.request.user
        )
        return preference

    def perform_update(self, serializer):
        preference = serializer.save()
        create_audit_log(
            request=self.request,
            target=preference,
            action_type=AuditLog.ActionType.PROFILE_UPDATED,
            severity=AuditLog.Severity.LOW,
            message=f"Donation reminder preferences for {self.request.user.email} were updated.",
            metadata={
                "preference_id": preference.id,
                "enabled": preference.enabled,
                "cadence": preference.cadence,
                "reminder_day": preference.reminder_day,
            },
        )


class RecurringDonationListCreateAPIView(APIView):
    throttle_scope = "payment"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        recurring = (
            RecurringDonation.objects.filter(donor=request.user)
            .select_related("help_request", "charity", "campaign")
            .order_by("-created_at")
        )
        return Response(
            {"results": RecurringDonationSerializer(recurring, many=True).data},
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = RecurringDonationCreateSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        recurring = serializer.save()

        try:
            subscription = create_razorpay_subscription_for_recurring(recurring)
        except PaymentModeError as exc:
            recurring.status = RecurringDonation.Status.CANCELLED
            recurring.save(update_fields=["status", "updated_at"])
            recurring.installment_donations.update(
                status=Donation.DonationStatus.FAILED,
                updated_at=timezone.now(),
            )
            return Response(
                {"message": str(exc)},
                status=status.HTTP_403_FORBIDDEN,
            )
        except Exception as exc:
            create_audit_log(
                request=request,
                target=recurring,
                action_type=AuditLog.ActionType.PAYMENT_GATEWAY_FAILED,
                severity=AuditLog.Severity.CRITICAL,
                message=f"Recurring subscription creation failed for schedule {recurring.id}.",
                metadata={
                    "recurring_donation_id": recurring.id,
                    "gateway": "RAZORPAY",
                    "error_type": exc.__class__.__name__,
                },
            )
            return Response(
                {
                    "message": "Unable to start recurring authorization. Please try again.",
                    "recurring_donation": RecurringDonationSerializer(recurring).data,
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        create_audit_log(
            request=request,
            target=recurring,
            action_type=AuditLog.ActionType.PAYMENT_ORDER_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Recurring Razorpay subscription was created for schedule {recurring.id}.",
            metadata={
                "recurring_donation_id": recurring.id,
                "gateway_subscription_id": subscription.get("id"),
                "gateway_plan_id": recurring.gateway_plan_id,
            },
        )
        return Response(
            {
                "message": "Recurring authorization is ready.",
                "key_id": settings.RAZORPAY_KEY_ID,
                "subscription": {
                    "id": subscription.get("id"),
                    "status": subscription.get("status"),
                },
                "recurring_donation": RecurringDonationSerializer(recurring).data,
            },
            status=status.HTTP_201_CREATED,
        )


class RazorpayRecurringVerifyAPIView(APIView):
    throttle_scope = "payment"
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = RazorpayRecurringVerifySerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        recurring = serializer.context["recurring_donation"]
        subscription_id = serializer.validated_data["razorpay_subscription_id"]
        payment_id = serializer.validated_data["razorpay_payment_id"]
        signature = serializer.validated_data["razorpay_signature"]

        if recurring.gateway_subscription_id != subscription_id:
            return Response(
                {"message": "Razorpay subscription does not match this schedule."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not verify_razorpay_subscription_signature(
            subscription_id=subscription_id,
            payment_id=payment_id,
            signature=signature,
        ):
            create_audit_log(
                request=request,
                target=recurring,
                action_type=AuditLog.ActionType.PAYMENT_FAILED,
                severity=AuditLog.Severity.HIGH,
                message=f"Recurring authorization signature failed for schedule {recurring.id}.",
                metadata={"recurring_donation_id": recurring.id},
            )
            return Response(
                {"message": "Recurring authorization could not be verified."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            recurring, donation = mark_recurring_donation_authorized(
                recurring=recurring,
                payment_id=payment_id,
                signature=signature,
                raw_response={
                    "razorpay_subscription_id": subscription_id,
                    "razorpay_payment_id": payment_id,
                },
            )
        except ValueError as exc:
            return Response({"message": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "message": "Recurring donation activated successfully.",
                "recurring_donation": RecurringDonationSerializer(recurring).data,
                "donation": DonationRecordSerializer(donation).data,
            },
            status=status.HTTP_200_OK,
        )


class RecurringDonationActionAPIView(APIView):
    throttle_scope = "payment"
    permission_classes = [permissions.IsAuthenticated]
    action = None

    def post(self, request, pk):
        recurring = generics.get_object_or_404(
            RecurringDonation.objects.select_related(
                "help_request", "charity", "campaign"
            ),
            pk=pk,
            donor=request.user,
        )
        if self.action == "pause" and recurring.status != RecurringDonation.Status.ACTIVE:
            return Response(
                {"message": "Only an active recurring donation can be paused."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if self.action == "resume" and recurring.status != RecurringDonation.Status.PAUSED:
            return Response(
                {"message": "Only a paused recurring donation can be resumed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if self.action == "cancel" and recurring.status in {
            RecurringDonation.Status.CANCELLED,
            RecurringDonation.Status.COMPLETED,
        }:
            return Response(
                {
                    "message": "This recurring donation is already inactive.",
                    "recurring_donation": RecurringDonationSerializer(recurring).data,
                },
                status=status.HTTP_200_OK,
            )

        try:
            recurring = update_razorpay_subscription(recurring, self.action)
        except Exception:
            return Response(
                {"message": "Unable to update the recurring donation right now."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        action_message = {
            "pause": "paused",
            "resume": "resumed",
            "cancel": "cancelled",
        }[self.action]

        return Response(
            {
                "message": f"Recurring donation {action_message} successfully.",
                "recurring_donation": RecurringDonationSerializer(recurring).data,
            },
            status=status.HTTP_200_OK,
        )


class RecurringDonationPauseAPIView(RecurringDonationActionAPIView):
    action = "pause"


class RecurringDonationResumeAPIView(RecurringDonationActionAPIView):
    action = "resume"


class RecurringDonationCancelAPIView(RecurringDonationActionAPIView):
    action = "cancel"


class RazorpayPaymentRetryAPIView(APIView):
    throttle_scope = "payment"
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        donation = generics.get_object_or_404(
            Donation.objects.select_related(
                "donor", "charity", "campaign", "campaign__charity", "help_request"
            ),
            pk=pk,
            donor=request.user,
        )

        if donation.status == Donation.DonationStatus.SUCCESS:
            return Response(
                {
                    "message": "This donation has already been completed.",
                    "donation": DonationRecordSerializer(donation).data,
                },
                status=status.HTTP_200_OK,
            )

        if donation.status not in {
            Donation.DonationStatus.PENDING,
            Donation.DonationStatus.FAILED,
            Donation.DonationStatus.CANCELLED,
        }:
            return Response(
                {"message": "This donation cannot be retried."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        transaction_obj = getattr(donation, "transaction", None)
        if transaction_obj and transaction_obj.gateway_payment_id:
            return Response(
                {
                    "message": (
                        "This payment already has a gateway payment ID. "
                        "Check its status before retrying."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        donation.status = Donation.DonationStatus.PENDING
        donation.save(update_fields=["status", "updated_at"])

        try:
            order = create_razorpay_order_for_donation(donation)
        except Exception as exc:
            mark_donation_failed_after_payment(donation=donation)
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_GATEWAY_FAILED,
                severity=AuditLog.Severity.CRITICAL,
                message=f"Razorpay recovery order failed for donation {donation.transaction_id}.",
                metadata={
                    "donation_id": donation.id,
                    "transaction_id": donation.transaction_id,
                    "gateway": "RAZORPAY",
                    "error_type": exc.__class__.__name__,
                    "recovery": True,
                },
            )
            return Response(
                {"message": "Unable to restart the payment. Please try again."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        create_audit_log(
            request=request,
            target=donation,
            action_type=AuditLog.ActionType.PAYMENT_ORDER_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Razorpay recovery order was created for donation {donation.transaction_id}.",
            metadata={
                "donation_id": donation.id,
                "transaction_id": donation.transaction_id,
                "gateway_order_id": order.get("id"),
                "gateway": "RAZORPAY",
                "recovery": True,
            },
        )

        return razorpay_order_response(
            message="Razorpay recovery order created successfully.",
            order=order,
            donation=donation,
            response_status=status.HTTP_201_CREATED,
        )


class RazorpayPaymentReconcileAPIView(APIView):
    throttle_scope = "payment"
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        donation = generics.get_object_or_404(
            Donation.objects.select_related(
                "donor", "charity", "campaign", "campaign__charity", "help_request"
            ),
            pk=pk,
            donor=request.user,
        )

        try:
            donation, payment = reconcile_pending_donation_payment(
                donation=donation,
            )
        except Exception as exc:
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_GATEWAY_FAILED,
                severity=AuditLog.Severity.HIGH,
                message=f"Razorpay payment reconciliation failed for donation {donation.transaction_id}.",
                metadata={
                    "donation_id": donation.id,
                    "transaction_id": donation.transaction_id,
                    "gateway": "RAZORPAY",
                    "error_type": exc.__class__.__name__,
                    "manual_reconciliation": True,
                },
            )
            return Response(
                {"message": "Unable to check this payment with Razorpay."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        payment_status = payment.get("status") if payment else None
        if donation.status == Donation.DonationStatus.SUCCESS:
            message = "Payment confirmed successfully."
        elif donation.status == Donation.DonationStatus.FAILED:
            message = "Razorpay reported that this payment failed."
        elif payment_status:
            message = f"Razorpay payment is currently {payment_status}."
        else:
            message = "This donation is still waiting for payment confirmation."

        return Response(
            {
                "message": message,
                "payment_status": payment_status,
                "donation": DonationRecordSerializer(donation).data,
            },
            status=status.HTTP_200_OK,
        )


class RazorpayPaymentVerifyAPIView(APIView):
    throttle_scope = "payment"
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = RazorpayPaymentVerifySerializer(
            data=request.data,
            context={"request": request},
        )
        try:
            serializer.is_valid(raise_exception=True)
        except serializers.ValidationError:
            create_audit_log(
                request=request,
                action_type=AuditLog.ActionType.PAYMENT_VALIDATION_FAILED,
                severity=AuditLog.Severity.HIGH,
                target_model="Donation",
                target_display="Razorpay verification",
                message="Razorpay payment verification payload was invalid.",
                metadata={
                    "donation_id": request.data.get("donation_id"),
                    "has_order_id": bool(request.data.get("razorpay_order_id")),
                    "has_payment_id": bool(request.data.get("razorpay_payment_id")),
                    "has_signature": bool(request.data.get("razorpay_signature")),
                },
            )
            raise

        donation = serializer.context["donation"]

        razorpay_order_id = serializer.validated_data["razorpay_order_id"]
        razorpay_payment_id = serializer.validated_data["razorpay_payment_id"]
        razorpay_signature = serializer.validated_data["razorpay_signature"]

        transaction_obj = getattr(donation, "transaction", None)

        if not transaction_obj:
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_FAILED,
                severity=AuditLog.Severity.HIGH,
                message=f"Payment verification failed because transaction was missing for donation {donation.transaction_id}.",
                metadata={"donation_id": donation.id, "gateway": "RAZORPAY"},
            )
            return Response(
                {
                    "message": "Payment transaction not found for this donation.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if transaction_obj.gateway_order_id != razorpay_order_id:
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_FAILED,
                severity=AuditLog.Severity.HIGH,
                message=f"Payment verification failed because the Razorpay order did not match donation {donation.transaction_id}.",
                metadata={
                    "donation_id": donation.id,
                    "expected_order_id": transaction_obj.gateway_order_id,
                    "received_order_id": razorpay_order_id,
                    "gateway": "RAZORPAY",
                },
            )
            return Response(
                {
                    "message": "Razorpay order ID does not match donation transaction.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if donation.status == Donation.DonationStatus.SUCCESS:
            if transaction_obj.gateway_payment_id == razorpay_payment_id:
                return Response(
                    {
                        "message": "Payment was already verified.",
                        "donation": DonationRecordSerializer(donation).data,
                    },
                    status=status.HTTP_200_OK,
                )
            return Response(
                {"message": "This donation has already been completed."},
                status=status.HTTP_409_CONFLICT,
            )

        is_valid_signature = verify_razorpay_signature(
            order_id=razorpay_order_id,
            payment_id=razorpay_payment_id,
            signature=razorpay_signature,
        )

        if not is_valid_signature:
            donation.status = Donation.DonationStatus.FAILED
            donation.save(update_fields=["status", "updated_at"])

            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_FAILED,
                severity=AuditLog.Severity.HIGH,
                message=f"Razorpay signature verification failed for donation {donation.transaction_id}.",
                metadata={
                    "donation_id": donation.id,
                    "gateway_order_id": razorpay_order_id,
                    "gateway_payment_id": razorpay_payment_id,
                    "gateway": "RAZORPAY",
                },
            )

            return Response(
                {
                    "message": "Payment verification failed. Invalid signature.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            gateway_payment = reconcile_razorpay_payment(
                payment_id=razorpay_payment_id,
                expected_order_id=razorpay_order_id,
                expected_amount=donation.amount,
            )
        except Exception as exc:
            donation.status = Donation.DonationStatus.FAILED
            donation.save(update_fields=["status", "updated_at"])
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_FAILED,
                severity=AuditLog.Severity.HIGH,
                message=f"Razorpay payment reconciliation failed for donation {donation.transaction_id}.",
                metadata={
                    "donation_id": donation.id,
                    "gateway_payment_id": razorpay_payment_id,
                    "error_type": exc.__class__.__name__,
                    "gateway": "RAZORPAY",
                },
            )
            return Response(
                {"message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            donation = mark_donation_successful_after_payment(
                donation=donation,
                gateway_payment_id=razorpay_payment_id,
                gateway_signature=razorpay_signature,
                raw_response={
                    "callback": request.data,
                    "gateway_payment": gateway_payment,
                },
            )
        except Exception as exc:
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_GATEWAY_FAILED,
                severity=AuditLog.Severity.CRITICAL,
                message=f"Razorpay payment processing failed for donation {donation.transaction_id}.",
                metadata={
                    "donation_id": donation.id,
                    "transaction_id": donation.transaction_id,
                    "gateway_order_id": razorpay_order_id,
                    "gateway_payment_id": razorpay_payment_id,
                    "gateway": "RAZORPAY",
                    "error_type": exc.__class__.__name__,
                },
            )
            raise

        create_audit_log(
            request=request,
            target=donation,
            action_type=AuditLog.ActionType.PAYMENT_VERIFIED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Razorpay payment was verified for donation {donation.transaction_id}.",
            metadata={
                "donation_id": donation.id,
                "transaction_id": donation.transaction_id,
                "gateway_order_id": razorpay_order_id,
                "gateway_payment_id": razorpay_payment_id,
                "amount": str(donation.amount),
                "gateway": "RAZORPAY",
            },
        )

        create_notification(
            recipient=request.user,
            notification_type=Notification.NotificationType.DONATION_SUCCESSFUL,
            title="Donation successful",
            message=f"Your donation of ₹{donation.amount} was completed successfully.",
            target=donation,
            target_url="/user/donations",
            metadata={
                "donation_id": donation.id,
                "transaction_id": donation.transaction_id,
                "amount": str(donation.amount),
                "donation_type": donation.donation_type,
            },
        )

        if donation.help_request:
            create_notification(
                recipient=donation.help_request.requester,
                notification_type=Notification.NotificationType.DONATION_RECEIVED,
                title="Donation received for your help request",
                message=f"Your help request received ₹{donation.amount}.",
                target=donation,
                target_url="/user/help-requests",
                metadata={
                    "donation_id": donation.id,
                    "transaction_id": donation.transaction_id,
                    "amount": str(donation.amount),
                    "help_request_id": donation.help_request_id,
                },
            )

        if donation.donation_type == Donation.DonationType.CHARITY and donation.charity:
            create_notification(
                recipient=donation.charity.user,
                notification_type=Notification.NotificationType.DONATION_RECEIVED,
                title="Donation received for your charity",
                message=f"Your charity received ₹{donation.amount}.",
                target=donation,
                target_url="/charity/donations",
                metadata={
                    "donation_id": donation.id,
                    "transaction_id": donation.transaction_id,
                    "amount": str(donation.amount),
                    "charity_id": donation.charity_id,
                },
            )

        if donation.donation_type == Donation.DonationType.CAMPAIGN and donation.campaign:
            create_notification(
                recipient=donation.campaign.charity.user,
                notification_type=Notification.NotificationType.DONATION_RECEIVED,
                title="Donation received for your campaign",
                message=f"Campaign '{donation.campaign.title}' received ₹{donation.amount}.",
                target=donation,
                target_url="/charity/donations",
                metadata={
                    "donation_id": donation.id,
                    "transaction_id": donation.transaction_id,
                    "amount": str(donation.amount),
                    "campaign_id": donation.campaign_id,
                },
            )

        notify_superadmins(
            notification_type=Notification.NotificationType.DONATION_SUCCESSFUL,
            title="New Razorpay donation recorded",
            message=f"Donation {donation.transaction_id} of ₹{donation.amount} was verified through Razorpay.",
            target=donation,
            target_url="/superadmin/donations",
            metadata={
                "donation_id": donation.id,
                "transaction_id": donation.transaction_id,
                "amount": str(donation.amount),
                "donation_type": donation.donation_type,
                "gateway": "RAZORPAY",
            },
        )

        return Response(
            {
                "message": "Payment verified successfully.",
                "donation": DonationRecordSerializer(donation).data,
            },
            status=status.HTTP_200_OK,
        )


class RazorpayWebhookAPIView(APIView):
    throttle_scope = "webhook"
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raw_payload = request.body
        signature = request.headers.get("X-Razorpay-Signature", "")

        if not verify_razorpay_webhook_signature(
            payload=raw_payload,
            signature=signature,
        ):
            create_audit_log(
                request=request,
                action_type=AuditLog.ActionType.PAYMENT_FAILED,
                severity=AuditLog.Severity.CRITICAL,
                target_model="DonationTransaction",
                target_display="Razorpay webhook",
                message="Razorpay webhook signature validation failed.",
                metadata={"event_id": request.headers.get("X-Razorpay-Event-Id", "")},
            )
            return Response({"message": "Invalid webhook signature."}, status=400)

        try:
            event = json.loads(raw_payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return Response({"message": "Invalid webhook payload."}, status=400)

        event_id = str(
            request.headers.get("X-Razorpay-Event-Id", "")
            or event.get("id", "")
            or ""
        ).strip()
        if not event_id:
            create_audit_log(
                request=request,
                action_type=AuditLog.ActionType.PAYMENT_FAILED,
                severity=AuditLog.Severity.CRITICAL,
                target_model="RazorpayWebhookEvent",
                target_display="Razorpay webhook",
                message="Razorpay webhook event ID was missing.",
            )
            return Response(
                {"message": "Webhook event ID is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        event_name = event.get("event", "")
        payment = event.get("payload", {}).get("payment", {}).get("entity", {})
        dispute = event.get("payload", {}).get("dispute", {}).get("entity", {})
        subscription = event.get("payload", {}).get("subscription", {}).get("entity", {})
        payment_id = payment.get("id") or dispute.get("payment_id")
        order_id = payment.get("order_id") or dispute.get("order_id")
        subscription_id = subscription.get("id") or payment.get("subscription_id")
        webhook_event, created = RazorpayWebhookEvent.objects.get_or_create(
            event_id=event_id,
            defaults={
                "event_name": event_name,
                "raw_payload": event,
            },
        )
        if not created and webhook_event.processing_status in {
            RazorpayWebhookEvent.ProcessingStatus.PROCESSED,
            RazorpayWebhookEvent.ProcessingStatus.IGNORED,
            RazorpayWebhookEvent.ProcessingStatus.REJECTED,
        }:
            return Response({"message": "Webhook already processed."}, status=200)

        webhook_event.event_name = event_name
        webhook_event.raw_payload = event
        webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.RECEIVED
        webhook_event.error_message = None
        webhook_event.save(
            update_fields=[
                "event_name",
                "raw_payload",
                "processing_status",
                "error_message",
                "updated_at",
            ]
        )

        recurring = (
            RecurringDonation.objects.select_related(
                "help_request", "charity", "campaign"
            )
            .filter(gateway_subscription_id=subscription_id)
            .first()
            if subscription_id
            else None
        )
        recurring_events = {
            "subscription.charged",
            "subscription.pending",
            "subscription.halted",
            "subscription.paused",
            "subscription.resumed",
            "subscription.cancelled",
            "subscription.completed",
        }
        if recurring and event_name in recurring_events:
            webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.RECEIVED
            try:
                if event_name == "subscription.charged":
                    try:
                        payment_amount = int(payment.get("amount", 0))
                    except (TypeError, ValueError):
                        payment_amount = -1
                    if (
                        not payment_id
                        or payment_amount != amount_to_paise(recurring.amount)
                    ):
                        raise ValueError(
                            "Razorpay recurring charge did not match the scheduled amount."
                        )
                    recurring, donation = record_recurring_charge(
                        recurring=recurring,
                        payment_id=payment_id,
                        raw_response=event,
                    )
                    webhook_event.donation_transaction = DonationTransaction.objects.filter(
                        donation=donation
                    ).first()
                elif event_name == "subscription.pending":
                    if recurring.status == RecurringDonation.Status.ACTIVE:
                        recurring.status = RecurringDonation.Status.PAST_DUE
                        recurring.save(update_fields=["status", "updated_at"])
                elif event_name == "subscription.halted":
                    recurring = mark_recurring_charge_failed(
                        recurring=recurring,
                        raw_response=event,
                    )
                else:
                    status_map = {
                        "subscription.paused": RecurringDonation.Status.PAUSED,
                        "subscription.resumed": RecurringDonation.Status.ACTIVE,
                        "subscription.cancelled": RecurringDonation.Status.CANCELLED,
                        "subscription.completed": RecurringDonation.Status.COMPLETED,
                    }
                    recurring.status = status_map[event_name]
                    if event_name == "subscription.paused":
                        recurring.paused_at = timezone.now()
                    elif event_name == "subscription.resumed":
                        recurring.paused_at = None
                    elif event_name == "subscription.cancelled":
                        recurring.cancelled_at = timezone.now()
                    recurring.gateway_response = {
                        **(recurring.gateway_response or {}),
                        "last_webhook": event,
                    }
                    recurring.save(
                        update_fields=[
                            "status",
                            "paused_at",
                            "cancelled_at",
                            "gateway_response",
                            "updated_at",
                        ]
                    )
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.PROCESSED
                webhook_event.processed_at = timezone.now()
                webhook_event.save(
                    update_fields=[
                        "donation_transaction",
                        "processing_status",
                        "processed_at",
                        "updated_at",
                    ]
                )
                return Response({"message": "Recurring webhook processed."}, status=200)
            except ValueError as exc:
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.REJECTED
                webhook_event.error_message = str(exc)
                webhook_event.processed_at = timezone.now()
                webhook_event.save(
                    update_fields=[
                        "processing_status",
                        "error_message",
                        "processed_at",
                        "updated_at",
                    ]
                )
                return Response(
                    {"message": str(exc)},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            except Exception as exc:
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.FAILED
                webhook_event.error_message = str(exc)
                webhook_event.save(
                    update_fields=["processing_status", "error_message", "updated_at"]
                )
                return Response(
                    {"message": "Recurring webhook processing failed."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

        transaction_lookup = Q()
        has_transaction_lookup = False
        if payment_id:
            transaction_lookup |= Q(gateway_payment_id=payment_id)
            has_transaction_lookup = True
        if order_id:
            transaction_lookup |= Q(gateway_order_id=order_id)
            has_transaction_lookup = True

        transaction_obj = (
            DonationTransaction.objects.filter(transaction_lookup)
            .select_related("donation")
            .first()
            if has_transaction_lookup
            else None
        )

        if not transaction_obj:
            webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.IGNORED
            webhook_event.processed_at = timezone.now()
            webhook_event.save(update_fields=["processing_status", "processed_at", "updated_at"])
            return Response({"message": "Webhook acknowledged."}, status=200)

        donation = transaction_obj.donation
        webhook_event.donation_transaction = transaction_obj
        webhook_event.save(update_fields=["donation_transaction", "updated_at"])

        dispute_statuses = {
            "payment.dispute.created": PaymentDispute.Status.OPEN,
            "payment.dispute.under_review": PaymentDispute.Status.UNDER_REVIEW,
            "payment.dispute.won": PaymentDispute.Status.WON,
            "payment.dispute.lost": PaymentDispute.Status.LOST,
            "payment.dispute.closed": PaymentDispute.Status.CLOSED,
        }
        if event_name in dispute_statuses:
            dispute_id = str(dispute.get("id") or "").strip()
            if not dispute_id:
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.REJECTED
                webhook_event.error_message = "Razorpay dispute ID was missing."
                webhook_event.processed_at = timezone.now()
                webhook_event.save(
                    update_fields=[
                        "processing_status",
                        "error_message",
                        "processed_at",
                        "updated_at",
                    ]
                )
                return Response(
                    {"message": "Razorpay dispute ID is required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                raw_amount = dispute.get("amount")
                dispute_amount = (
                    Decimal(str(raw_amount)) / Decimal("100")
                    if raw_amount is not None
                    else donation.amount
                )
                response_deadline = None
                if dispute.get("respond_by"):
                    response_deadline = datetime.fromtimestamp(
                        float(dispute["respond_by"]), tz=dt_timezone.utc
                    )
                dispute_obj, _ = PaymentDispute.objects.update_or_create(
                    gateway_dispute_id=dispute_id,
                    defaults={
                        "donation": donation,
                        "donation_transaction": transaction_obj,
                        "amount": dispute_amount,
                        "currency": str(dispute.get("currency") or "INR"),
                        "reason": str(dispute.get("reason") or "").strip(),
                        "status": dispute_statuses[event_name],
                        "response_deadline": response_deadline,
                        "raw_payload": event,
                        "resolved_at": (
                            timezone.now()
                            if dispute_statuses[event_name]
                            in {
                                PaymentDispute.Status.WON,
                                PaymentDispute.Status.LOST,
                                PaymentDispute.Status.CLOSED,
                            }
                            else None
                        ),
                    },
                )
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.PROCESSED
                webhook_event.processed_at = timezone.now()
                webhook_event.save(
                    update_fields=["processing_status", "processed_at", "updated_at"]
                )
                create_audit_log(
                    request=request,
                    target=dispute_obj,
                    action_type=AuditLog.ActionType.PAYMENT_FAILED,
                    severity=AuditLog.Severity.HIGH,
                    message=f"Razorpay payment dispute {dispute_id} is {dispute_obj.status}.",
                    metadata={
                        "event_id": event_id,
                        "dispute_id": dispute_id,
                        "donation_id": donation.id,
                        "status": dispute_obj.status,
                    },
                )
                create_notification(
                    recipient=donation.donor,
                    notification_type=Notification.NotificationType.SYSTEM_ALERT,
                    title="Payment dispute update",
                    message=(
                        f"Your donation {donation.transaction_id} has a payment dispute "
                        f"update: {dispute_obj.get_status_display()}."
                    ),
                    target=dispute_obj,
                    target_url="/user/donations",
                    metadata={
                        "dispute_id": dispute_id,
                        "donation_id": donation.id,
                        "status": dispute_obj.status,
                    },
                )
                notify_superadmins(
                    notification_type=Notification.NotificationType.SYSTEM_ALERT,
                    title="Razorpay payment dispute update",
                    message=(
                        f"Dispute {dispute_id} for donation {donation.transaction_id} "
                        f"is {dispute_obj.get_status_display()}."
                    ),
                    target=dispute_obj,
                    target_url="/superadmin/donations/disputes",
                    metadata={
                        "dispute_id": dispute_id,
                        "donation_id": donation.id,
                        "status": dispute_obj.status,
                    },
                )
                return Response({"message": "Payment dispute webhook processed."}, status=200)
            except (TypeError, ValueError, ArithmeticError) as exc:
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.REJECTED
                webhook_event.error_message = str(exc)
                webhook_event.processed_at = timezone.now()
                webhook_event.save(
                    update_fields=[
                        "processing_status",
                        "error_message",
                        "processed_at",
                        "updated_at",
                    ]
                )
                return Response({"message": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
            except Exception as exc:
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.FAILED
                webhook_event.error_message = str(exc)
                webhook_event.save(
                    update_fields=["processing_status", "error_message", "updated_at"]
                )
                return Response(
                    {"message": "Payment dispute processing failed."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

        if event_name == "payment.captured":
            try:
                payment_amount = int(payment.get("amount", 0))
            except (TypeError, ValueError):
                payment_amount = -1
            if (
                not payment_id
                or not order_id
                or transaction_obj.gateway_order_id != order_id
                or payment_amount != amount_to_paise(donation.amount)
            ):
                message = "Razorpay captured payment did not match the donation order or amount."
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.REJECTED
                webhook_event.error_message = message
                webhook_event.processed_at = timezone.now()
                webhook_event.save(
                    update_fields=[
                        "processing_status",
                        "error_message",
                        "processed_at",
                        "updated_at",
                    ]
                )
                create_audit_log(
                    request=request,
                    target=donation,
                    action_type=AuditLog.ActionType.PAYMENT_FAILED,
                    severity=AuditLog.Severity.CRITICAL,
                    message=f"Razorpay webhook amount/order mismatch for donation {donation.transaction_id}.",
                    metadata={
                        "event_id": event_id,
                        "gateway_payment_id": payment_id,
                        "gateway_order_id": order_id,
                    },
                )
                return Response(
                    {"message": message},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        transaction_obj.gateway_payment_id = payment_id or transaction_obj.gateway_payment_id
        transaction_obj.gateway_event_id = event_id
        transaction_obj.raw_response = {
            **(transaction_obj.raw_response or {}),
            "last_webhook": event,
        }
        transaction_obj.save(
            update_fields=["gateway_payment_id", "gateway_event_id", "raw_response", "updated_at"]
        )

        try:
            if event_name == "payment.captured":
                if donation.status == Donation.DonationStatus.PENDING:
                    donation = mark_donation_successful_after_payment(
                        donation=donation,
                        gateway_payment_id=payment_id,
                        gateway_signature="webhook-verified",
                        raw_response=event,
                    )
                create_audit_log(
                    request=request,
                    target=donation,
                    action_type=AuditLog.ActionType.PAYMENT_VERIFIED,
                    severity=AuditLog.Severity.MEDIUM,
                    message=f"Razorpay webhook reconciled donation {donation.transaction_id}.",
                    metadata={"event_id": event_id, "gateway_payment_id": payment_id},
                )
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.PROCESSED
            elif event_name == "payment.failed":
                if donation.status == Donation.DonationStatus.PENDING:
                    donation = mark_donation_failed_after_payment(
                        donation=donation,
                        raw_response=event,
                    )
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.PROCESSED
            else:
                webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.IGNORED
            webhook_event.processed_at = timezone.now()
            webhook_event.save(update_fields=["processing_status", "processed_at", "updated_at"])
        except Exception as exc:
            webhook_event.processing_status = RazorpayWebhookEvent.ProcessingStatus.FAILED
            webhook_event.error_message = str(exc)
            webhook_event.save(
                update_fields=["processing_status", "error_message", "updated_at"]
            )
            create_audit_log(
                request=request,
                target=donation,
                action_type=AuditLog.ActionType.PAYMENT_GATEWAY_FAILED,
                severity=AuditLog.Severity.CRITICAL,
                message=f"Razorpay webhook processing failed for donation {donation.transaction_id}.",
                metadata={"event_id": event_id, "error_type": exc.__class__.__name__},
            )
            return Response(
                {"message": "Webhook processing failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response({"message": "Webhook processed."}, status=200)


@extend_schema_view(get=extend_schema(operation_id="admin_payment_disputes_list"))
class AdminPaymentDisputeListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        disputes = PaymentDispute.objects.select_related(
            "donation",
            "donation__donor",
            "donation_transaction",
            "assigned_to",
        )
        status_filter = str(request.query_params.get("status", "")).strip().upper()
        if status_filter:
            disputes = disputes.filter(status=status_filter)
        return Response(
            {"results": PaymentDisputeSerializer(disputes[:200], many=True).data},
            status=status.HTTP_200_OK,
        )


@extend_schema_view(
    get=extend_schema(operation_id="admin_payment_dispute_detail"),
    patch=extend_schema(operation_id="admin_payment_dispute_update"),
)
class AdminPaymentDisputeDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin, IsAdminStepUp]

    def get(self, request, pk):
        dispute = generics.get_object_or_404(
            PaymentDispute.objects.select_related(
                "donation",
                "donation__donor",
                "donation_transaction",
                "assigned_to",
            ),
            pk=pk,
        )
        return Response(PaymentDisputeSerializer(dispute).data, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        dispute = generics.get_object_or_404(
            PaymentDispute.objects.select_related("donation", "donation__donor"),
            pk=pk,
        )
        serializer = PaymentDisputeUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]
        dispute.status = new_status
        dispute.assigned_to = request.user
        dispute.resolution_note = serializer.validated_data.get("resolution_note", "")
        if new_status in {
            PaymentDispute.Status.WON,
            PaymentDispute.Status.LOST,
            PaymentDispute.Status.CLOSED,
        }:
            dispute.resolved_at = timezone.now()
        else:
            dispute.resolved_at = None
        dispute.save(
            update_fields=[
                "status",
                "assigned_to",
                "resolution_note",
                "resolved_at",
                "updated_at",
            ]
        )
        create_audit_log(
            request=request,
            target=dispute,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Payment dispute {dispute.gateway_dispute_id} was updated by an administrator.",
            metadata={
                "dispute_id": dispute.id,
                "gateway_dispute_id": dispute.gateway_dispute_id,
                "status": dispute.status,
                "reviewer_id": request.user.id,
            },
        )
        create_notification(
            recipient=dispute.donation.donor,
            notification_type=Notification.NotificationType.SYSTEM_ALERT,
            title="Payment dispute reviewed",
            message=(
                f"Your donation {dispute.donation.transaction_id} payment dispute "
                f"is now {dispute.get_status_display()}."
            ),
            target=dispute,
            target_url="/user/donations",
            metadata={"dispute_id": dispute.id, "status": dispute.status},
        )
        return Response(PaymentDisputeSerializer(dispute).data, status=status.HTTP_200_OK)


def webhook_event_data(webhook_event):
    transaction = webhook_event.donation_transaction
    return {
        "id": webhook_event.id,
        "event_id": webhook_event.event_id,
        "event_name": webhook_event.event_name,
        "processing_status": webhook_event.processing_status,
        "error_message": webhook_event.error_message,
        "replay_count": webhook_event.replay_count,
        "last_replayed_at": webhook_event.last_replayed_at,
        "created_at": webhook_event.created_at,
        "processed_at": webhook_event.processed_at,
        "transaction_id": transaction.donation.transaction_id if transaction else None,
        "donation_id": transaction.donation_id if transaction else None,
        "can_replay": webhook_event.processing_status == RazorpayWebhookEvent.ProcessingStatus.FAILED,
    }


class AdminWebhookReplayListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        events = RazorpayWebhookEvent.objects.filter(
            processing_status__in=[
                RazorpayWebhookEvent.ProcessingStatus.FAILED,
                RazorpayWebhookEvent.ProcessingStatus.REJECTED,
                RazorpayWebhookEvent.ProcessingStatus.RECEIVED,
            ]
        ).select_related("donation_transaction__donation")[:200]
        return Response({"results": [webhook_event_data(event) for event in events]}, status=status.HTTP_200_OK)


class AdminWebhookReplayAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        with transaction.atomic():
            webhook_event = generics.get_object_or_404(
                RazorpayWebhookEvent.objects.select_for_update(),
                pk=pk,
            )
            if webhook_event.processing_status != RazorpayWebhookEvent.ProcessingStatus.FAILED:
                return Response(
                    {"detail": "Only failed webhook events can be replayed. Processed, rejected, and in-flight events are protected by idempotency rules."},
                    status=status.HTTP_409_CONFLICT,
                )
            if not settings.RAZORPAY_WEBHOOK_SECRET:
                return Response(
                    {"detail": "Razorpay webhook secret is not configured; replay is blocked."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            payload = json.dumps(webhook_event.raw_payload, separators=(",", ":")).encode("utf-8")
            signature = hmac.new(
                settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
                payload,
                hashlib.sha256,
            ).hexdigest()
            webhook_event.replay_count += 1
            webhook_event.last_replayed_at = timezone.now()
            webhook_event.save(update_fields=["replay_count", "last_replayed_at", "updated_at"])

            replay_request = APIRequestFactory().post(
                "/api/donations/razorpay/webhook/",
                payload,
                content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=signature,
                HTTP_X_RAZORPAY_EVENT_ID=webhook_event.event_id,
            )
            force_authenticate(replay_request, user=request.user)
            replay_response = RazorpayWebhookAPIView.as_view()(replay_request)

            return Response(
                {
                    "message": "Webhook replay submitted.",
                    "replay_status_code": replay_response.status_code,
                    "webhook_event": webhook_event_data(
                        RazorpayWebhookEvent.objects.select_related("donation_transaction__donation").get(pk=webhook_event.pk)
                    ),
                },
                status=replay_response.status_code,
            )
