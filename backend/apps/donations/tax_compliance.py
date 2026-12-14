from django.utils import timezone

from .models import Donation, TaxComplianceRecord


def financial_year_for(value):
    local_date = timezone.localtime(value).date()
    start_year = local_date.year if local_date.month >= 4 else local_date.year - 1
    return f"{start_year}-{str(start_year + 1)[-2:]}"


def receiving_charity_for_donation(donation):
    charity = getattr(donation, "charity", None)
    if charity:
        return charity
    campaign = getattr(donation, "campaign", None)
    return getattr(campaign, "charity", None) if campaign else None


def ensure_tax_compliance_record(donation):
    """Snapshot eligible donation data for Form 10BD/10BE operations."""
    charity = receiving_charity_for_donation(donation)
    if (
        donation.status != Donation.DonationStatus.SUCCESS
        or not charity
        or not charity.is_80g_eligible
        or not charity.tax_approval_number
    ):
        return None

    donation_date = donation.donated_at or donation.created_at or timezone.now()
    donor_name = (
        donation.donor.get_full_name()
        or donation.donor.username
        or donation.donor.email
    )
    complete = bool(
        donation.donor_pan_number
        and charity.pan_number
        and charity.registration_number
        and charity.tax_approval_number
    )
    defaults = {
        "financial_year": financial_year_for(donation_date),
        "donor_name": donor_name,
        "donor_email": donation.donor.email,
        "donor_pan_number": donation.donor_pan_number or "",
        "donee_name": charity.organization_name,
        "donee_pan_number": charity.pan_number or "",
        "donee_registration_number": charity.registration_number,
        "donee_80g_approval_number": charity.tax_approval_number,
        "donation_amount": donation.amount,
        "donation_date": donation_date,
        "form_10bd_status": (
            TaxComplianceRecord.Form10BDStatus.READY
            if complete
            else TaxComplianceRecord.Form10BDStatus.PENDING_DATA
        ),
    }
    record, _created = TaxComplianceRecord.objects.update_or_create(
        donation=donation,
        defaults=defaults,
    )
    return record
