import csv
from datetime import date
from decimal import Decimal
from io import BytesIO, StringIO

from django.http import HttpResponse
from django.db.models import Sum
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.donations.models import (
    Donation,
    FCRADonorVerification,
    RefundRequest,
    TaxComplianceRecord,
)
from apps.donations.reconciliation import build_settlement_reconciliation


REPORT_TYPES = {
    "SUMMARY",
    "DONATIONS",
    "REFUNDS",
    "TAX",
    "FCRA",
    "SETTLEMENTS",
}


def _money(value):
    return str(value if value is not None else Decimal("0.00"))


def _date_filter(queryset, field, start_date, end_date):
    if start_date:
        queryset = queryset.filter(**{f"{field}__date__gte": start_date})
    if end_date:
        queryset = queryset.filter(**{f"{field}__date__lte": end_date})
    return queryset


def parse_report_dates(params):
    errors = {}
    parsed = {"date_from": None, "date_to": None}
    for name in ("date_from", "date_to"):
        raw_value = (params.get(name) or "").strip()
        if not raw_value:
            parsed[name] = None
            continue
        try:
            parsed[name] = date.fromisoformat(raw_value)
        except ValueError:
            errors[name] = "Use YYYY-MM-DD format."

    if not errors and parsed["date_from"] and parsed["date_to"]:
        if parsed["date_from"] > parsed["date_to"]:
            errors["date_to"] = "date_to must be on or after date_from."

    return parsed["date_from"], parsed["date_to"], errors


def _date_text(value):
    if not value:
        return ""
    if timezone.is_aware(value):
        value = timezone.localtime(value)
    return value.isoformat()


def _donation_rows(queryset):
    return [
        {
            "transaction_id": donation.transaction_id,
            "donation_date": _date_text(donation.donated_at or donation.created_at),
            "donor_email": donation.donor.email,
            "donation_type": donation.donation_type,
            "receiver": donation.receiver_name,
            "amount": _money(donation.amount),
            "status": donation.status,
            "source_classification": donation.donor_source_classification,
            "tax_receipt_number": donation.tax_receipt_number or "",
            "is_anonymous": "YES" if donation.is_anonymous else "NO",
        }
        for donation in queryset
    ]


def _refund_rows(queryset):
    return [
        {
            "transaction_id": refund.donation.transaction_id,
            "refund_requested_at": _date_text(refund.created_at),
            "donor_email": refund.donation.donor.email,
            "amount": _money(refund.donation.amount),
            "donation_status": refund.donation.status,
            "refund_status": refund.status,
            "reason": refund.reason,
            "gateway_refund_id": refund.gateway_refund_id,
            "processed_at": _date_text(refund.processed_at),
            "failure_message": refund.failure_message,
        }
        for refund in queryset
    ]


def _tax_rows(queryset):
    return [
        {
            "financial_year": record.financial_year,
            "transaction_id": record.donation.transaction_id,
            "donor_name": record.donor_name,
            "donor_email": record.donor_email,
            "donor_pan_number": record.donor_pan_number,
            "donee_name": record.donee_name,
            "donee_pan_number": record.donee_pan_number,
            "donation_amount": _money(record.donation_amount),
            "donation_date": _date_text(record.donation_date),
            "form_10bd_status": record.form_10bd_status,
            "form_10bd_reference": record.form_10bd_reference,
            "form_10be_status": record.form_10be_status,
            "form_10be_number": record.form_10be_number,
            "form_10be_issued_at": _date_text(record.form_10be_issued_at),
        }
        for record in queryset
    ]


def _fcra_rows(queryset):
    return [
        {
            "transaction_id": verification.donation.transaction_id,
            "created_at": _date_text(verification.created_at),
            "donor_email": verification.donation.donor.email,
            "source_country_code": verification.source_country_code,
            "donation_amount": _money(verification.donation.amount),
            "status": verification.status,
            "document_reference": verification.document_reference,
            "reviewer_email": verification.reviewer.email if verification.reviewer else "",
            "reviewed_at": _date_text(verification.reviewed_at),
            "review_note": verification.review_note,
        }
        for verification in queryset
    ]


def _settlement_rows(start_date, end_date):
    report = build_settlement_reconciliation(limit=200)
    rows = report["results"]
    if start_date or end_date:
        donation_ids = set(
            Donation.objects.filter(
                **{
                    **(
                        {"donated_at__date__gte": start_date}
                        if start_date
                        else {}
                    ),
                    **(
                        {"donated_at__date__lte": end_date}
                        if end_date
                        else {}
                    ),
                }
            ).values_list("id", flat=True)
        )
        rows = [row for row in rows if row["donation_id"] in donation_ids]

    return [
        {
            **row,
            "updated_at": _date_text(row.get("updated_at")),
            "issues": ", ".join(row.get("issues") or []),
        }
        for row in rows
    ], report["summary"]


def build_advanced_report(*, report_type="SUMMARY", start_date=None, end_date=None):
    report_type = (report_type or "SUMMARY").upper()
    donations = Donation.objects.select_related(
        "donor", "charity", "campaign", "campaign__charity", "help_request"
    ).order_by("-created_at")
    donation_queryset = _date_filter(donations, "donated_at", start_date, end_date)

    refunds = RefundRequest.objects.select_related(
        "donation", "donation__donor"
    ).order_by("-created_at")
    refund_queryset = _date_filter(refunds, "created_at", start_date, end_date)

    tax_records = TaxComplianceRecord.objects.select_related(
        "donation", "donation__donor"
    ).order_by("-donation_date")
    tax_queryset = _date_filter(tax_records, "donation_date", start_date, end_date)

    fcra_records = FCRADonorVerification.objects.select_related(
        "donation", "donation__donor", "reviewer"
    ).order_by("-created_at")
    fcra_queryset = _date_filter(fcra_records, "created_at", start_date, end_date)

    settlement_rows, settlement_summary = _settlement_rows(start_date, end_date)
    successful = donation_queryset.filter(status=Donation.DonationStatus.SUCCESS)

    summary = {
        "period": {
            "date_from": start_date.isoformat() if start_date else None,
            "date_to": end_date.isoformat() if end_date else None,
        },
        "donations": {
            "records": donation_queryset.count(),
            "successful": successful.count(),
            "pending": donation_queryset.filter(status=Donation.DonationStatus.PENDING).count(),
            "failed": donation_queryset.filter(status=Donation.DonationStatus.FAILED).count(),
            "refunded": donation_queryset.filter(status=Donation.DonationStatus.REFUNDED).count(),
            "successful_amount": _money(successful.aggregate(total=Sum("amount"))["total"]),
        },
        "refunds": {
            "records": refund_queryset.count(),
            "completed": refund_queryset.filter(status=RefundRequest.Status.COMPLETED).count(),
            "pending_review": refund_queryset.filter(
                status__in=[RefundRequest.Status.REQUESTED, RefundRequest.Status.CHARITY_APPROVED]
            ).count(),
            "amount_requested": _money(refund_queryset.aggregate(total=Sum("donation__amount"))["total"]),
        },
        "tax": {
            "records": tax_queryset.count(),
            "form_10bd_ready": tax_queryset.filter(form_10bd_status=TaxComplianceRecord.Form10BDStatus.READY).count(),
            "form_10bd_reported": tax_queryset.filter(form_10bd_status=TaxComplianceRecord.Form10BDStatus.REPORTED).count(),
            "form_10be_issued": tax_queryset.filter(form_10be_status=TaxComplianceRecord.Form10BEStatus.ISSUED).count(),
        },
        "fcra": {
            "records": fcra_queryset.count(),
            "pending": fcra_queryset.filter(status=FCRADonorVerification.Status.PENDING).count(),
            "approved": fcra_queryset.filter(status=FCRADonorVerification.Status.APPROVED).count(),
            "rejected": fcra_queryset.filter(status=FCRADonorVerification.Status.REJECTED).count(),
            "blocked": fcra_queryset.filter(status=FCRADonorVerification.Status.BLOCKED).count(),
        },
        "settlements": settlement_summary,
    }

    rows_by_type = {
        "DONATIONS": _donation_rows(donation_queryset),
        "REFUNDS": _refund_rows(refund_queryset),
        "TAX": _tax_rows(tax_queryset),
        "FCRA": _fcra_rows(fcra_queryset),
        "SETTLEMENTS": settlement_rows,
    }
    return {
        "report_type": report_type,
        "available_reports": sorted(REPORT_TYPES),
        "summary": summary,
        "results": rows_by_type.get(report_type, []),
    }


def _flatten_summary(summary):
    rows = []
    for section, values in summary.items():
        if section == "period":
            continue
        for metric, value in values.items():
            rows.append({"section": section, "metric": metric, "value": value})
    return rows


def report_download_response(report, download_format):
    download_format = (download_format or "json").lower()
    rows = report["results"] or _flatten_summary(report["summary"])
    report_name = report["report_type"].lower()

    if download_format == "csv":
        output = StringIO()
        fieldnames = []
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
        writer = csv.DictWriter(output, fieldnames=fieldnames or ["message"])
        writer.writeheader()
        if rows:
            writer.writerows(rows)
        else:
            writer.writerow({"message": "No records found for this report."})
        response = HttpResponse(output.getvalue(), content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="hopeledger-{report_name}-report.csv"'
        return response

    if download_format == "pdf":
        buffer = BytesIO()
        document = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            rightMargin=10 * mm,
            leftMargin=10 * mm,
            topMargin=10 * mm,
            bottomMargin=10 * mm,
        )
        styles = getSampleStyleSheet()
        story = [
            Paragraph(f"HopeLedger {report['report_type'].title()} Report", styles["Title"]),
            Spacer(1, 5 * mm),
        ]
        columns = list(rows[0].keys()) if rows else ["message"]
        table_rows = [columns]
        for row in rows:
            table_rows.append([str(row.get(column, ""))[:120] for column in columns])
        table = Table(table_rows, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1d4ed8")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                    ("FONTSIZE", (0, 0), (-1, -1), 7),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ]
            )
        )
        story.append(table)
        document.build(story)
        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="hopeledger-{report_name}-report.pdf"'
        return response

    return None
