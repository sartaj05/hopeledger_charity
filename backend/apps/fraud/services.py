from datetime import timedelta
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.donations.models import Donation, FCRADonorVerification, RefundRequest
from apps.fraud.models import FraudAlert, FraudRule


LARGE_DONATION_LIMIT = Decimal("50000.00")
ANONYMOUS_HIGH_VALUE_LIMIT = Decimal("25000.00")
FREQUENT_DONATION_COUNT_LIMIT = 5
REPEATED_RECEIVER_COUNT_LIMIT = 3
LOOKBACK_HOURS = 24
DUPLICATE_LOOKBACK_MINUTES = 10
UNUSUAL_REFUND_COUNT_LIMIT = 2
UNUSUAL_REFUND_AMOUNT = Decimal("25000.00")


DEFAULT_FRAUD_RULES = {
    FraudAlert.AlertType.LARGE_DONATION: {
        "name": "Large donation",
        "description": "Flag successful donations above the configured amount.",
        "amount_threshold": LARGE_DONATION_LIMIT,
        "count_threshold": None,
        "lookback_hours": LOOKBACK_HOURS,
        "lookback_minutes": DUPLICATE_LOOKBACK_MINUTES,
        "severity": FraudAlert.Severity.HIGH,
        "risk_score": 80,
    },
    FraudAlert.AlertType.ANONYMOUS_HIGH_VALUE: {
        "name": "Anonymous high-value donation",
        "description": "Flag anonymous donations above the configured amount.",
        "amount_threshold": ANONYMOUS_HIGH_VALUE_LIMIT,
        "count_threshold": None,
        "lookback_hours": LOOKBACK_HOURS,
        "lookback_minutes": DUPLICATE_LOOKBACK_MINUTES,
        "severity": FraudAlert.Severity.HIGH,
        "risk_score": 85,
    },
    FraudAlert.AlertType.FREQUENT_DONATIONS: {
        "name": "Frequent donations",
        "description": "Flag users who donate repeatedly within a lookback window.",
        "amount_threshold": None,
        "count_threshold": FREQUENT_DONATION_COUNT_LIMIT,
        "lookback_hours": LOOKBACK_HOURS,
        "lookback_minutes": DUPLICATE_LOOKBACK_MINUTES,
        "severity": FraudAlert.Severity.MEDIUM,
        "risk_score": 65,
    },
    FraudAlert.AlertType.REPEATED_RECEIVER: {
        "name": "Repeated receiver",
        "description": "Flag repeated donations to the same receiver.",
        "amount_threshold": None,
        "count_threshold": REPEATED_RECEIVER_COUNT_LIMIT,
        "lookback_hours": LOOKBACK_HOURS,
        "lookback_minutes": DUPLICATE_LOOKBACK_MINUTES,
        "severity": FraudAlert.Severity.MEDIUM,
        "risk_score": 60,
    },
    FraudAlert.AlertType.DUPLICATE_DONATION: {
        "name": "Duplicate donation",
        "description": "Flag repeated same-amount donations to the same receiver.",
        "amount_threshold": None,
        "count_threshold": 1,
        "lookback_hours": LOOKBACK_HOURS,
        "lookback_minutes": DUPLICATE_LOOKBACK_MINUTES,
        "severity": FraudAlert.Severity.HIGH,
        "risk_score": 75,
    },
    FraudAlert.AlertType.UNUSUAL_REFUND: {
        "name": "Unusual refund activity",
        "description": "Flag high-value or repeated completed refunds.",
        "amount_threshold": UNUSUAL_REFUND_AMOUNT,
        "count_threshold": UNUSUAL_REFUND_COUNT_LIMIT,
        "lookback_hours": LOOKBACK_HOURS,
        "lookback_minutes": DUPLICATE_LOOKBACK_MINUTES,
        "severity": FraudAlert.Severity.HIGH,
        "risk_score": 78,
    },
    FraudAlert.AlertType.BLOCKED_USER_ACTIVITY: {
        "name": "Blocked user activity",
        "description": "Flag donation activity linked to blocked users.",
        "amount_threshold": None,
        "count_threshold": None,
        "lookback_hours": LOOKBACK_HOURS,
        "lookback_minutes": DUPLICATE_LOOKBACK_MINUTES,
        "severity": FraudAlert.Severity.CRITICAL,
        "risk_score": 95,
    },
    FraudAlert.AlertType.FOREIGN_SOURCE_ANOMALY: {
        "name": "Foreign source anomaly",
        "description": "Flag foreign-source donations without approved FCRA verification.",
        "amount_threshold": None,
        "count_threshold": None,
        "lookback_hours": LOOKBACK_HOURS,
        "lookback_minutes": DUPLICATE_LOOKBACK_MINUTES,
        "severity": FraudAlert.Severity.CRITICAL,
        "risk_score": 95,
    },
    FraudAlert.AlertType.UNVERIFIED_ACCOUNT_ACTIVITY: {
        "name": "Unverified account activity",
        "description": "Flag donation activity from unverified accounts.",
        "amount_threshold": None,
        "count_threshold": None,
        "lookback_hours": LOOKBACK_HOURS,
        "lookback_minutes": DUPLICATE_LOOKBACK_MINUTES,
        "severity": FraudAlert.Severity.HIGH,
        "risk_score": 70,
    },
}


def get_fraud_rule(rule_code):
    """Return a persisted rule, creating the safe default on first use."""
    defaults = DEFAULT_FRAUD_RULES[rule_code]
    rule, _created = FraudRule.objects.get_or_create(
        rule_code=rule_code,
        defaults={**defaults, "alert_type": rule_code},
    )
    return rule


def ensure_default_fraud_rules():
    return [get_fraud_rule(rule_code) for rule_code in DEFAULT_FRAUD_RULES]


def get_receiver_key(donation):
    if donation.donation_type == Donation.DonationType.CAMPAIGN and donation.campaign_id:
        return f"CAMPAIGN:{donation.campaign_id}"
    if donation.donation_type == Donation.DonationType.CHARITY and donation.charity_id:
        return f"CHARITY:{donation.charity_id}"
    if (
        donation.donation_type == Donation.DonationType.HELP_REQUEST
        and donation.help_request_id
    ):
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
        status__in=[FraudAlert.Status.OPEN, FraudAlert.Status.REVIEWED],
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
        risk_score=min(max(int(risk_score), 0), 100),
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
    amount = donation.amount or Decimal("0.00")

    large_rule = get_fraud_rule(FraudAlert.AlertType.LARGE_DONATION)
    large_threshold = large_rule.amount_threshold or Decimal("0.00")
    if large_rule.enabled and amount >= large_threshold:
        alert, created = create_alert_once(
            alert_type=FraudAlert.AlertType.LARGE_DONATION,
            severity=large_rule.severity,
            donation=donation,
            user=user,
            title="Large donation detected",
            description=(
                f"Donation {donation.transaction_id} has amount INR {amount}. "
                "This crosses the large donation threshold."
            ),
            risk_score=large_rule.risk_score,
            metadata={
                "amount": str(amount),
                "threshold": str(large_threshold),
                "transaction_id": donation.transaction_id,
            },
        )
        if created:
            created_alerts.append(alert)

    anonymous_rule = get_fraud_rule(FraudAlert.AlertType.ANONYMOUS_HIGH_VALUE)
    anonymous_threshold = anonymous_rule.amount_threshold or Decimal("0.00")
    if (
        anonymous_rule.enabled
        and donation.is_anonymous
        and amount >= anonymous_threshold
    ):
        alert, created = create_alert_once(
            alert_type=FraudAlert.AlertType.ANONYMOUS_HIGH_VALUE,
            severity=anonymous_rule.severity,
            donation=donation,
            user=user,
            title="Anonymous high-value donation detected",
            description=(
                f"Anonymous donation {donation.transaction_id} has amount INR {amount}. "
                "High-value anonymous donations should be reviewed."
            ),
            risk_score=anonymous_rule.risk_score,
            metadata={
                "amount": str(amount),
                "threshold": str(anonymous_threshold),
                "transaction_id": donation.transaction_id,
            },
        )
        if created:
            created_alerts.append(alert)

    if user:
        unverified_rule = get_fraud_rule(
            FraudAlert.AlertType.UNVERIFIED_ACCOUNT_ACTIVITY
        )
        if unverified_rule.enabled and not user.is_verified:
            alert, created = create_alert_once(
                alert_type=FraudAlert.AlertType.UNVERIFIED_ACCOUNT_ACTIVITY,
                severity=unverified_rule.severity,
                donation=donation,
                user=user,
                title="Unverified account donation activity detected",
                description=(
                    f"Unverified account {user.email} completed donation "
                    f"{donation.transaction_id}. Review account verification before settlement."
                ),
                risk_score=unverified_rule.risk_score,
                metadata={"user_id": user.id, "transaction_id": donation.transaction_id},
            )
            if created:
                created_alerts.append(alert)

        blocked_rule = get_fraud_rule(FraudAlert.AlertType.BLOCKED_USER_ACTIVITY)
        if blocked_rule.enabled and getattr(user, "is_blocked", False):
            alert, created = create_alert_once(
                alert_type=FraudAlert.AlertType.BLOCKED_USER_ACTIVITY,
                severity=blocked_rule.severity,
                donation=donation,
                user=user,
                title="Blocked user donation activity detected",
                description=(
                    f"Blocked user {user.email} has donation activity linked "
                    f"to transaction {donation.transaction_id}."
                ),
                risk_score=blocked_rule.risk_score,
                metadata={
                    "user_id": user.id,
                    "email": user.email,
                    "transaction_id": donation.transaction_id,
                },
            )
            if created:
                created_alerts.append(alert)

        duplicate_rule = get_fraud_rule(FraudAlert.AlertType.DUPLICATE_DONATION)
        recent_duplicate_donations = Donation.objects.filter(
            donor=user,
            amount=amount,
            status=Donation.DonationStatus.SUCCESS,
            created_at__gte=now - timedelta(minutes=duplicate_rule.lookback_minutes),
        ).exclude(pk=donation.pk)
        duplicate_count = sum(
            get_receiver_key(item) == get_receiver_key(donation)
            for item in recent_duplicate_donations
        )
        duplicate_limit = duplicate_rule.count_threshold or 1
        if duplicate_rule.enabled and duplicate_count >= duplicate_limit:
            alert, created = create_alert_once(
                alert_type=FraudAlert.AlertType.DUPLICATE_DONATION,
                severity=duplicate_rule.severity,
                donation=donation,
                user=user,
                title="Potential duplicate donation detected",
                description=(
                    f"Donation {donation.transaction_id} matches {duplicate_count} "
                    "recent donation(s) by amount and receiver."
                ),
                risk_score=duplicate_rule.risk_score,
                metadata={
                    "duplicate_count": duplicate_count,
                    "amount": str(amount),
                    "receiver_key": get_receiver_key(donation),
                    "lookback_minutes": duplicate_rule.lookback_minutes,
                },
            )
            if created:
                created_alerts.append(alert)

        frequent_rule = get_fraud_rule(FraudAlert.AlertType.FREQUENT_DONATIONS)
        if frequent_rule.enabled:
            since = now - timedelta(hours=frequent_rule.lookback_hours)
            recent_user_donations = Donation.objects.filter(
                donor=user,
                status=Donation.DonationStatus.SUCCESS,
                donated_at__gte=since,
            ).count()
            frequent_limit = frequent_rule.count_threshold or 1
            if recent_user_donations >= frequent_limit:
                alert, created = create_alert_once(
                    alert_type=FraudAlert.AlertType.FREQUENT_DONATIONS,
                    severity=frequent_rule.severity,
                    donation=donation,
                    user=user,
                    title="Frequent donation activity detected",
                    description=(
                        f"User {user.email} made {recent_user_donations} successful "
                        f"donations in the last {frequent_rule.lookback_hours} hours."
                    ),
                    risk_score=frequent_rule.risk_score,
                    metadata={
                        "user_id": user.id,
                        "email": user.email,
                        "recent_donation_count": recent_user_donations,
                        "lookback_hours": frequent_rule.lookback_hours,
                    },
                )
                if created:
                    created_alerts.append(alert)

    foreign_rule = get_fraud_rule(FraudAlert.AlertType.FOREIGN_SOURCE_ANOMALY)
    if (
        foreign_rule.enabled
        and donation.donor_source_classification == Donation.SourceClassification.FOREIGN
    ):
        verification = FCRADonorVerification.objects.filter(donation=donation).first()
        if not verification or verification.status != FCRADonorVerification.Status.APPROVED:
            alert, created = create_alert_once(
                alert_type=FraudAlert.AlertType.FOREIGN_SOURCE_ANOMALY,
                severity=foreign_rule.severity,
                donation=donation,
                user=user,
                title="Foreign-source donation requires review",
                description=(
                    f"Foreign-source donation {donation.transaction_id} does not have "
                    "an approved FCRA verification record."
                ),
                risk_score=foreign_rule.risk_score,
                metadata={
                    "country_code": donation.donor_country_code,
                    "verification_status": verification.status if verification else None,
                },
            )
            if created:
                created_alerts.append(alert)

    repeated_rule = get_fraud_rule(FraudAlert.AlertType.REPEATED_RECEIVER)
    receiver_key = get_receiver_key(donation)
    if repeated_rule.enabled and receiver_key != "UNKNOWN" and user:
        recent_donations = Donation.objects.filter(
            donor=user,
            status=Donation.DonationStatus.SUCCESS,
            donated_at__gte=now - timedelta(hours=repeated_rule.lookback_hours),
        )
        recent_same_receiver_count = sum(
            get_receiver_key(item) == receiver_key for item in recent_donations
        )
        repeated_limit = repeated_rule.count_threshold or 1
        if recent_same_receiver_count >= repeated_limit:
            alert, created = create_alert_once(
                alert_type=FraudAlert.AlertType.REPEATED_RECEIVER,
                severity=repeated_rule.severity,
                donation=donation,
                user=user,
                title="Repeated donations to same receiver detected",
                description=(
                    f"User made {recent_same_receiver_count} donations to "
                    f"{get_receiver_name(donation)} in the last {repeated_rule.lookback_hours} hours."
                ),
                risk_score=repeated_rule.risk_score,
                metadata={
                    "receiver_key": receiver_key,
                    "receiver_name": get_receiver_name(donation),
                    "recent_same_receiver_count": recent_same_receiver_count,
                    "lookback_hours": repeated_rule.lookback_hours,
                },
            )
            if created:
                created_alerts.append(alert)

    return created_alerts


def scan_refund_for_fraud(refund_request):
    if not refund_request or refund_request.status != RefundRequest.Status.COMPLETED:
        return []

    rule = get_fraud_rule(FraudAlert.AlertType.UNUSUAL_REFUND)
    if not rule.enabled:
        return []

    since = timezone.now() - timedelta(hours=rule.lookback_hours)
    recent_refunds = RefundRequest.objects.filter(
        requester=refund_request.requester,
        status=RefundRequest.Status.COMPLETED,
        processed_at__gte=since,
    ).count()
    amount = refund_request.donation.amount or Decimal("0.00")
    refund_count_limit = rule.count_threshold or 1
    refund_amount_threshold = rule.amount_threshold or Decimal("0.00")
    if recent_refunds < refund_count_limit and amount < refund_amount_threshold:
        return []

    alert, created = create_alert_once(
        alert_type=FraudAlert.AlertType.UNUSUAL_REFUND,
        severity=rule.severity,
        donation=refund_request.donation,
        user=refund_request.requester,
        title="Unusual refund activity detected",
        description=(
            f"Refund request {refund_request.id} is part of unusual refund activity: "
            f"{recent_refunds} refund(s) in the last {rule.lookback_hours} hours."
        ),
        risk_score=rule.risk_score,
        metadata={
            "refund_request_id": refund_request.id,
            "recent_refund_count": recent_refunds,
            "amount": str(amount),
            "lookback_hours": rule.lookback_hours,
            "amount_threshold": str(refund_amount_threshold),
        },
    )
    return [alert] if created else []


def scan_risk_activity(*, limit=None, lookback_hours=None, dry_run=False):
    """Scan bounded recent donation/refund activity for automated risk signals.

    The optional lookback and limit make this safe for recurring scheduler runs.
    A dry run only reports candidates and never creates alerts or default rules.
    """
    donations_queryset = Donation.objects.filter(
        status=Donation.DonationStatus.SUCCESS,
    ).select_related("donor", "campaign", "charity", "help_request")
    refunds_queryset = RefundRequest.objects.filter(
        status=RefundRequest.Status.COMPLETED,
    ).select_related("donation", "requester")

    if lookback_hours is not None:
        since = timezone.now() - timedelta(hours=lookback_hours)
        donations_queryset = donations_queryset.filter(
            Q(donated_at__gte=since)
            | Q(donated_at__isnull=True, created_at__gte=since)
        )
        refunds_queryset = refunds_queryset.filter(processed_at__gte=since)

    if limit is not None:
        donations_queryset = donations_queryset.order_by("-donated_at", "-created_at")[:limit]
        refunds_queryset = refunds_queryset.order_by("-processed_at", "-created_at")[:limit]

    donations = list(donations_queryset)
    recent_refunds = list(refunds_queryset)
    report = {
        "donations_scanned": len(donations),
        "refunds_scanned": len(recent_refunds),
        "created_alerts": 0,
    }
    if dry_run:
        return report

    ensure_default_fraud_rules()
    created_count = 0
    for donation in donations:
        created_count += len(scan_donation_for_fraud(donation))

    for refund_request in recent_refunds:
        created_count += len(scan_refund_for_fraud(refund_request))
    report["created_alerts"] = created_count
    return report


def scan_recent_successful_donations():
    """Preserve the manual scan API while sharing the bounded scanner logic."""
    return scan_risk_activity()["created_alerts"]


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
            severity__in=[FraudAlert.Severity.HIGH, FraudAlert.Severity.CRITICAL],
            status__in=[FraudAlert.Status.OPEN, FraudAlert.Status.REVIEWED],
        ).count(),
    }
