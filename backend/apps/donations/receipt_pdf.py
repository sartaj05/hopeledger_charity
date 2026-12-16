from html import escape
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .tax_compliance import receiving_charity_for_donation


def build_tax_receipt_pdf(donation):
    """Render the tax receipt attachment for an eligible completed donation."""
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
    charity = receiving_charity_for_donation(donation)
    charity_name = charity.organization_name if charity else donation.receiver_name
    approval_number = charity.tax_approval_number if charity else ""
    eligibility = "Eligible - 80G approval recorded" if charity and charity.is_80g_eligible else "Not confirmed"

    rows = [
        ("Tax receipt number", donation.tax_receipt_number or donation.transaction_id),
        ("Transaction ID", donation.transaction_id),
        ("Donor", donation.donor.get_full_name() or donation.donor.email),
        ("Donor PAN", donation.donor_pan_number or "Not provided"),
        ("Charity", charity_name),
        ("80G approval", approval_number or "Not provided"),
        ("80G status", eligibility),
        ("Donation date", str(donation.donated_at or donation.created_at)),
        ("Amount", f"INR {donation.amount}"),
    ]
    story = [
        Paragraph("HopeLedger 80G Donation Receipt", styles["Title"]),
        Spacer(1, 8 * mm),
        Paragraph(
            "This receipt is generated from the verified HopeLedger transaction record.",
            styles["BodyText"],
        ),
        Spacer(1, 8 * mm),
        Table(
            [[Paragraph(escape(label), styles["BodyText"]), Paragraph(escape(str(value)), styles["BodyText"])] for label, value in rows],
            colWidths=[45 * mm, 115 * mm],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eaf2f8")),
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#bcccdc")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d9e2ec")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 8),
                ]
            ),
        ),
        Spacer(1, 8 * mm),
        Paragraph(
            "Tax deduction is subject to applicable law and the receiving charity's current approval status.",
            styles["BodyText"],
        ),
    ]
    document.build(story)
    return buffer.getvalue()
