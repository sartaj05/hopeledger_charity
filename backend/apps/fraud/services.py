from datetime import timedelta
from decimal import Decimal

from django.db.models import Count
from django.utils import timezone

from apps.donations.models import Donation
from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.fraud.models import FraudAlert


LARGE_DONATION_LIMIT = Decimal("50000.00")
ANONYMOUS_HIGH_VALUE_LIMIT = Decimal("25000.00")
FREQUENT_DONATION_COUNT_LIMIT = 5
REPEATED_RECEIVER_COUNT_LIMIT = 3
LOOKBACK_HOURS = 24


def get_receiver_key(donation):
    if donation.donation_type == Donation.DonationType.CAMPAIGN and donation.campaign_id:
        return f"CAMPAIGN:{donation.campaign_id}"

    if donation.donation_type == Donation.DonationType.CHARITY and donation.charity_id:
        return f"CHARITY:{donation.charity_id}"

    if donation.donation_type == Donation.DonationType.HELP_REQUEST and donation.help_request_id:
        return f"HELP_REQUEST:{donation.help_request_id}"

    return "UNKNOWN"


def get_receiver_name(donation):
    return donation.receiver_name or "Unknown Receiver"


def create_alert_once(
    *,
    alert_type,
    severity,
    donation,
    user,
    title,
    description,
    risk_score,
    metadata,
):
    existing = FraudAlert.objects.filter(
        alert_type=alert_type,
        donation=donation,
        status__in=[
            FraudAlert.Status.OPEN,
            FraudAlert.Status.REVIEWED,
        ],
    ).first()

    if existing:
        return existing, False

    alert = FraudAlert.objects.create(
        alert_type=alert_type,
        severity=severity,
        donation=donation,
        user=user,
        title=title,
        description=description,
        risk_score=risk_score,
        metadata=metadata,
    )

    create_audit_log(
        target=alert,
        action_type=AuditLog.ActionType.FRAUD_ALERT_CREATED,
        severity=AuditLog.Severity.MEDIUM,
        message=f"Automatic fraud alert #{alert.id} was created.",
        metadata={
            "alert_id": alert.id,
            "alert_type": alert_type,
            "severity": severity,
            "donation_id": donation.id if donation else None,
            "user_id": user.id if user else None,
            "risk_score": risk_score,
            "source": "automatic_fraud_scan",
        },
    )

    return alert, True


def scan_donation_for_fraud(donation):
    created_alerts = []

    if not donation:
        return created_alerts

    user = donation.donor
    now = timezone.now()
    since = now - timedelta(hours=LOOKBACK_HOURS)

    amount = donation.amount or Decimal("0.00")

    if amount >= LARGE_DONATION_LIMIT:
        alert, created = create_alert_once(
            alert_type=FraudAlert.AlertType.LARGE_DONATION,
            severity=FraudAlert.Severity.HIGH,
            donation=donation,
            user=user,
            title="Large donation detected",
            description=(
                f"Donation {donation.transaction_id} has amount ₹{amount}. "
                f"This crosses the large donation threshold."
            ),
            risk_score=80,
            metadata={
                "amount": str(amount),
                "threshold": str(LARGE_DONATION_LIMIT),
                "transaction_id": donation.transaction_id,
            },
        )

        if created:
            created_alerts.append(alert)

    if donation.is_anonymous and amount >= ANONYMOUS_HIGH_VALUE_LIMIT:
        alert, created = create_alert_once(
            alert_type=FraudAlert.AlertType.ANONYMOUS_HIGH_VALUE,
            severity=FraudAlert.Severity.HIGH,
            donation=donation,
            user=user,
            title="Anonymous high-value donation detected",
            description=(
                f"Anonymous donation {donation.transaction_id} has amount ₹{amount}. "
                f"High-value anonymous donations should be reviewed."
            ),
            risk_score=85,
            metadata={
                "amount": str(amount),
                "threshold": str(ANONYMOUS_HIGH_VALUE_LIMIT),
                "transaction_id": donation.transaction_id,
            },
        )

        if created:
            created_alerts.append(alert)

    if user:
        if getattr(user, "is_blocked", False):
            alert, created = create_alert_once(
                alert_type=FraudAlert.AlertType.BLOCKED_USER_ACTIVITY,
                severity=FraudAlert.Severity.CRITICAL,
                donation=donation,
                user=user,
                title="Blocked user donation activity detected",
                description=(
                    f"Blocked user {user.email} has donation activity linked "
                    f"to transaction {donation.transaction_id}."
                ),
                risk_score=95,
                metadata={
                    "user_id": user.id,
                    "email": user.email,
                    "transaction_id": donation.transaction_id,
                },
            )

            if created:
                created_alerts.append(alert)

        recent_user_donations = Donation.objects.filter(
            donor=user,
            status=Donation.DonationStatus.SUCCESS,
            donated_at__gte=since,
        ).count()

        if recent_user_donations >= FREQUENT_DONATION_COUNT_LIMIT:
            alert, created = create_alert_once(
                alert_type=FraudAlert.AlertType.FREQUENT_DONATIONS,
                severity=FraudAlert.Severity.MEDIUM,
                donation=donation,
                user=user,
                title="Frequent donation activity detected",
                description=(
                    f"User {user.email} made {recent_user_donations} successful "
                    f"donations in the last {LOOKBACK_HOURS} hours."
                ),
                risk_score=65,
                metadata={
                    "user_id": user.id,
                    "email": user.email,
                    "recent_donation_count": recent_user_donations,
                    "lookback_hours": LOOKBACK_HOURS,
                },
            )

            if created:
                created_alerts.append(alert)

    receiver_key = get_receiver_key(donation)

    if receiver_key != "UNKNOWN":
        recent_same_receiver_count = 0

        recent_donations = Donation.objects.filter(
            donor=user,
            status=Donation.DonationStatus.SUCCESS,
            donated_at__gte=since,
        )

        for item in recent_donations:
            if get_receiver_key(item) == receiver_key:
                recent_same_receiver_count += 1

        if recent_same_receiver_count >= REPEATED_RECEIVER_COUNT_LIMIT:
            alert, created = create_alert_once(
                alert_type=FraudAlert.AlertType.REPEATED_RECEIVER,
                severity=FraudAlert.Severity.MEDIUM,
                donation=donation,
                user=user,
                title="Repeated donations to same receiver detected",
                description=(
                    f"User made {recent_same_receiver_count} donations to "
                    f"{get_receiver_name(donation)} in the last {LOOKBACK_HOURS} hours."
                ),
                risk_score=60,
                metadata={
                    "receiver_key": receiver_key,
                    "receiver_name": get_receiver_name(donation),
                    "recent_same_receiver_count": recent_same_receiver_count,
                    "lookback_hours": LOOKBACK_HOURS,
                },
            )

            if created:
                created_alerts.append(alert)

    return created_alerts


def scan_recent_successful_donations():
    donations = Donation.objects.filter(
        status=Donation.DonationStatus.SUCCESS,
    ).select_related(
        "donor",
        "campaign",
        "charity",
        "help_request",
    )

    created_count = 0

    for donation in donations:
        alerts = scan_donation_for_fraud(donation)
        created_count += len(alerts)

    return created_count


def get_fraud_summary():
    return {
        "total_alerts": FraudAlert.objects.count(),
        "open_alerts": FraudAlert.objects.filter(status=FraudAlert.Status.OPEN).count(),
        "reviewed_alerts": FraudAlert.objects.filter(
            status=FraudAlert.Status.REVIEWED
        ).count(),
        "resolved_alerts": FraudAlert.objects.filter(
            status=FraudAlert.Status.RESOLVED
        ).count(),
        "false_positive_alerts": FraudAlert.objects.filter(
            status=FraudAlert.Status.FALSE_POSITIVE
        ).count(),
        "high_alerts": FraudAlert.objects.filter(
            severity__in=[
                FraudAlert.Severity.HIGH,
                FraudAlert.Severity.CRITICAL,
            ],
            status__in=[
                FraudAlert.Status.OPEN,
                FraudAlert.Status.REVIEWED,
            ],
        ).count(),
    }
