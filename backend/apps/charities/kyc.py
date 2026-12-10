from datetime import date, timedelta

from django.conf import settings


KYC_DOCUMENTS = (
    ("pan_verification_due_at", "PAN verification review", lambda charity: bool(charity.pan_number)),
    ("registration_valid_until", "Registration certificate", lambda charity: True),
    ("tax_approval_valid_until", "80G approval", lambda charity: bool(charity.is_80g_eligible or charity.tax_approval_number)),
    ("fcra_valid_until", "FCRA approval", lambda charity: bool(charity.accepts_foreign_donations or charity.fcra_status != "NOT_APPLICABLE")),
)


def build_charity_kyc_status(charity, *, today=None, window_days=None):
    today = today or date.today()
    window_days = window_days if window_days is not None else getattr(settings, "KYC_EXPIRY_ALERT_DAYS", 60)
    documents = []
    for field_name, label, required_if in KYC_DOCUMENTS:
        if not required_if(charity):
            continue
        value = getattr(charity, field_name, None)
        if not value:
            status = "MISSING"
            days_remaining = None
        else:
            days_remaining = (value - today).days
            if days_remaining < 0:
                status = "EXPIRED"
            elif days_remaining <= window_days:
                status = "DUE_SOON"
            else:
                status = "CURRENT"
        documents.append(
            {
                "key": field_name,
                "label": label,
                "valid_until": value.isoformat() if value else None,
                "status": status,
                "days_remaining": days_remaining,
            }
        )
    alerts = [document for document in documents if document["status"] != "CURRENT"]
    return {
        "charity_id": charity.id,
        "charity_name": charity.organization_name,
        "alert_count": len(alerts),
        "documents": documents,
        "alerts": alerts,
    }


def build_kyc_alert_report(charities, *, today=None, window_days=None):
    results = [build_charity_kyc_status(charity, today=today, window_days=window_days) for charity in charities]
    alerts = [alert for result in results for alert in result["alerts"]]
    return {
        "window_days": window_days if window_days is not None else getattr(settings, "KYC_EXPIRY_ALERT_DAYS", 60),
        "summary": {
            "charities": len(results),
            "charities_with_alerts": sum(result["alert_count"] > 0 for result in results),
            "alerts": len(alerts),
            "expired": sum(alert["status"] == "EXPIRED" for alert in alerts),
            "due_soon": sum(alert["status"] == "DUE_SOON" for alert in alerts),
            "missing": sum(alert["status"] == "MISSING" for alert in alerts),
        },
        "results": results,
    }
