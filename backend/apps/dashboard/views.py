from datetime import timedelta
from decimal import Decimal
from io import StringIO
from time import perf_counter

from django.conf import settings
from django.core.management import call_command
from django.core.files.storage import default_storage
from django.db import connection
from django.db.models import Count, F, Sum
from django.core.management.base import CommandError
from django.db.models.functions import TruncDate, TruncMonth
from django.utils import timezone

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.charities.models import CharityCampaign, CharityOrganization
from apps.common.permissions import (
    IsAdminStepUp,
    IsSuperAdmin,
    IsVerificationOfficerOrSuperAdmin,
)
from apps.common.backup_verification import BackupMarkerValidationError, verify_backup_marker
from apps.donations.payment_modes import payment_capabilities
from apps.donations.models import Donation
from apps.help_requests.models import HelpRequest
from apps.notifications.models import PushDelivery
from apps.notifications.push import get_push_configuration_errors
from .models import (
    DatabasePerformanceSample,
    Incident,
    IncidentEscalation,
    LaunchReadinessEvidence,
)
from .serializers import (
    IncidentEscalationSerializer,
    IncidentSerializer,
    LaunchReadinessEvidenceSerializer,
)
from .reporting import (
    REPORT_TYPES,
    build_advanced_report,
    parse_report_dates,
    report_download_response,
)

try:
    from apps.audit.models import AuditLog
except Exception:
    AuditLog = None

try:
    from apps.fraud.models import FraudAlert
except Exception:
    FraudAlert = None


def safe_decimal(value):
    return value if value is not None else Decimal("0.00")


def get_pending_charity_account_count():
    return User.objects.filter(
        role=User.UserRole.CHARITY,
        is_verified=False,
        is_active=False,
        is_blocked=False,
    ).count()


def get_pending_charity_profile_count():
    return CharityOrganization.objects.filter(
        verification_status=CharityOrganization.VerificationStatus.PENDING
    ).count()


def get_help_request_verified_count():
    if hasattr(HelpRequest, "VerificationStatus"):
        return HelpRequest.objects.filter(
            verification_status=HelpRequest.VerificationStatus.VERIFIED
        ).count()

    return HelpRequest.objects.filter(is_verified=True).count()


def get_help_request_pending_count():
    if hasattr(HelpRequest, "VerificationStatus"):
        return HelpRequest.objects.filter(
            verification_status=HelpRequest.VerificationStatus.PENDING
        ).count()

    return HelpRequest.objects.filter(is_verified=False).count()


def get_help_request_rejected_count():
    if hasattr(HelpRequest, "VerificationStatus"):
        return HelpRequest.objects.filter(
            verification_status=HelpRequest.VerificationStatus.REJECTED
        ).count()

    return 0


def get_help_request_status_breakdown():
    breakdown = []

    if hasattr(HelpRequest, "VerificationStatus"):
        for value, label in HelpRequest.VerificationStatus.choices:
            breakdown.append(
                {
                    "label": label,
                    "value": HelpRequest.objects.filter(
                        verification_status=value
                    ).count(),
                }
            )

        return breakdown

    if hasattr(HelpRequest, "RequestStatus"):
        for value, label in HelpRequest.RequestStatus.choices:
            breakdown.append(
                {
                    "label": label,
                    "value": HelpRequest.objects.filter(status=value).count(),
                }
            )

        return breakdown

    return [
        {
            "label": "Total",
            "value": HelpRequest.objects.count(),
        }
    ]


class PublicImpactReportAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        try:
            period_days = int(request.query_params.get("days", 365))
        except (TypeError, ValueError):
            period_days = 365

        if period_days not in {30, 90, 365}:
            period_days = 365

        period_start = timezone.now() - timedelta(days=period_days - 1)
        successful_donations = Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS,
            donated_at__gte=period_start,
        )

        help_request_ids = list(
            successful_donations.filter(help_request_id__isnull=False)
            .values_list("help_request_id", flat=True)
            .distinct()
        )
        campaigns_supported = successful_donations.filter(
            campaign_id__isnull=False
        ).values("campaign_id").distinct().count()
        charities_supported = successful_donations.filter(
            charity_id__isnull=False
        ).values("charity_id").distinct().count()

        donation_type_labels = dict(Donation.DonationType.choices)
        donation_type_breakdown = []
        for row in (
            successful_donations.values("donation_type")
            .annotate(count=Count("id"), amount=Sum("amount"))
            .order_by("donation_type")
        ):
            donation_type_breakdown.append(
                {
                    "label": donation_type_labels.get(
                        row["donation_type"], row["donation_type"]
                    ),
                    "type": row["donation_type"],
                    "count": row["count"],
                    "amount": safe_decimal(row["amount"]),
                }
            )

        category_labels = dict(HelpRequest.RequestCategory.choices)
        category_breakdown = []
        for row in (
            successful_donations.filter(help_request__isnull=False)
            .values("help_request__category")
            .annotate(count=Count("id"), amount=Sum("amount"))
            .order_by("help_request__category")
        ):
            category = row["help_request__category"]
            category_breakdown.append(
                {
                    "label": category_labels.get(category, category),
                    "category": category,
                    "count": row["count"],
                    "amount": safe_decimal(row["amount"]),
                }
            )

        monthly_trend = []
        for row in (
            successful_donations.annotate(month=TruncMonth("donated_at"))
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
                    "amount": safe_decimal(row["amount"]),
                }
            )

        total_amount = safe_decimal(
            successful_donations.aggregate(total=Sum("amount"))["total"]
        )
        funded_help_requests = HelpRequest.objects.filter(
            id__in=help_request_ids,
            received_amount__gte=F("required_amount"),
        ).count()

        return Response(
            {
                "message": "Public impact report loaded successfully.",
                "period_days": period_days,
                "period_start": period_start.date().isoformat(),
                "period_end": timezone.now().date().isoformat(),
                "overview": {
                    "successful_donations": successful_donations.count(),
                    "total_amount": total_amount,
                    "donors_reached": successful_donations.values("donor_id")
                    .distinct()
                    .count(),
                    "help_requests_supported": len(help_request_ids),
                    "help_requests_funded": funded_help_requests,
                    "campaigns_supported": campaigns_supported,
                    "charities_supported": charities_supported,
                },
                "donation_type_breakdown": donation_type_breakdown,
                "category_breakdown": category_breakdown,
                "monthly_trend": monthly_trend,
            },
            status=status.HTTP_200_OK,
        )


class DashboardOverviewAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get(self, request):
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DASHBOARD_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Dashboard",
            target_display="SuperAdmin overview",
            message="SuperAdmin dashboard overview was viewed.",
        )
        successful_donations = Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS
        )

        total_donation_amount = safe_decimal(
            successful_donations.aggregate(total=Sum("amount"))["total"]
        )

        help_request_donation_amount = safe_decimal(
            successful_donations.filter(
                donation_type=Donation.DonationType.HELP_REQUEST
            ).aggregate(total=Sum("amount"))["total"]
        )

        charity_donation_amount = safe_decimal(
            successful_donations.filter(
                donation_type=Donation.DonationType.CHARITY
            ).aggregate(total=Sum("amount"))["total"]
        )

        campaign_donation_amount = Decimal("0.00")
        if hasattr(Donation.DonationType, "CAMPAIGN"):
            campaign_donation_amount = safe_decimal(
                successful_donations.filter(
                    donation_type=Donation.DonationType.CAMPAIGN
                ).aggregate(total=Sum("amount"))["total"]
            )

        pending_charity_accounts = get_pending_charity_account_count()
        pending_charity_profiles = get_pending_charity_profile_count()

        data = {
            "total_users": User.objects.count(),
            "total_normal_users": User.objects.filter(
                role=User.UserRole.NORMAL_USER
            ).count(),
            "total_charity_users": User.objects.filter(
                role=User.UserRole.CHARITY
            ).count(),
            "total_superadmins": User.objects.filter(
                role=User.UserRole.SUPERADMIN
            ).count(),

            "total_charities": CharityOrganization.objects.count(),
            "approved_charities": CharityOrganization.objects.filter(
                verification_status=CharityOrganization.VerificationStatus.APPROVED
            ).count(),
            "pending_charities": pending_charity_accounts + pending_charity_profiles,
            "pending_charity_accounts": pending_charity_accounts,
            "pending_charity_profiles": pending_charity_profiles,
            "rejected_charities": CharityOrganization.objects.filter(
                verification_status=CharityOrganization.VerificationStatus.REJECTED
            ).count(),

            "total_campaigns": CharityCampaign.objects.count(),
            "pending_campaigns": CharityCampaign.objects.filter(
                status=CharityCampaign.CampaignStatus.PENDING
            ).count(),
            "active_campaigns": CharityCampaign.objects.filter(
                status=CharityCampaign.CampaignStatus.ACTIVE,
                is_public=True,
            ).count(),
            "rejected_campaigns": CharityCampaign.objects.filter(
                status=CharityCampaign.CampaignStatus.REJECTED
            ).count(),

            "total_help_requests": HelpRequest.objects.count(),
            "verified_help_requests": get_help_request_verified_count(),
            "pending_help_requests": get_help_request_pending_count(),
            "rejected_help_requests": get_help_request_rejected_count(),

            "total_donations": successful_donations.count(),
            "total_donation_amount": total_donation_amount,
            "total_help_request_donation_amount": help_request_donation_amount,
            "total_charity_donation_amount": charity_donation_amount,
            "total_campaign_donation_amount": campaign_donation_amount,
        }

        return Response(
            {
                "message": "Dashboard overview loaded successfully.",
                "overview": data,
            },
            status=status.HTTP_200_OK,
        )


class PendingApprovalsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get(self, request):
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DASHBOARD_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Dashboard",
            target_display="Pending approvals",
            message="Dashboard pending approvals were viewed.",
        )
        pending_charity_accounts = get_pending_charity_account_count()
        pending_charity_profiles = get_pending_charity_profile_count()

        pending_charities = pending_charity_accounts + pending_charity_profiles

        pending_help_requests = get_help_request_pending_count()

        pending_campaigns = CharityCampaign.objects.filter(
            status=CharityCampaign.CampaignStatus.PENDING
        ).count()

        data = {
            "pending_charities": pending_charities,
            "pending_charity_accounts": pending_charity_accounts,
            "pending_charity_profiles": pending_charity_profiles,
            "pending_help_requests": pending_help_requests,
            "pending_campaigns": pending_campaigns,
            "total_pending_approvals": (
                pending_charities + pending_help_requests + pending_campaigns
            ),
        }

        return Response(
            {
                "message": "Pending approvals loaded successfully.",
                "pending_approvals": data,
            },
            status=status.HTTP_200_OK,
        )


class UserStatsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DASHBOARD_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Dashboard",
            target_display="User statistics",
            message="Dashboard user statistics were viewed.",
        )
        data = {
            "total_users": User.objects.count(),
            "active_users": User.objects.filter(
                is_active=True,
                is_verified=True,
                is_blocked=False,
            ).count(),
            "blocked_users": User.objects.filter(is_blocked=True).count(),
            "verified_users": User.objects.filter(is_verified=True).count(),
            "normal_users": User.objects.filter(role=User.UserRole.NORMAL_USER).count(),
            "charity_users": User.objects.filter(role=User.UserRole.CHARITY).count(),
            "verification_officers": User.objects.filter(
                role=User.UserRole.VERIFICATION_OFFICER
            ).count(),
            "superadmins": User.objects.filter(role=User.UserRole.SUPERADMIN).count(),
            "pending_charity_accounts": get_pending_charity_account_count(),
        }

        return Response(
            {
                "message": "User stats loaded successfully.",
                "user_stats": data,
            },
            status=status.HTTP_200_OK,
        )


class DonationStatsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DASHBOARD_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Dashboard",
            target_display="Donation statistics",
            message="Dashboard donation statistics were viewed.",
        )
        successful_donations = Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS
        )

        total_amount = safe_decimal(
            successful_donations.aggregate(total=Sum("amount"))["total"]
        )

        help_request_amount = safe_decimal(
            successful_donations.filter(
                donation_type=Donation.DonationType.HELP_REQUEST
            ).aggregate(total=Sum("amount"))["total"]
        )

        charity_amount = safe_decimal(
            successful_donations.filter(
                donation_type=Donation.DonationType.CHARITY
            ).aggregate(total=Sum("amount"))["total"]
        )

        campaign_amount = Decimal("0.00")
        campaign_donations = 0

        if hasattr(Donation.DonationType, "CAMPAIGN"):
            campaign_queryset = successful_donations.filter(
                donation_type=Donation.DonationType.CAMPAIGN
            )
            campaign_amount = safe_decimal(
                campaign_queryset.aggregate(total=Sum("amount"))["total"]
            )
            campaign_donations = campaign_queryset.count()

        data = {
            "total_donations": Donation.objects.count(),
            "successful_donations": successful_donations.count(),
            "pending_donations": Donation.objects.filter(
                status=Donation.DonationStatus.PENDING
            ).count(),
            "failed_donations": Donation.objects.filter(
                status=Donation.DonationStatus.FAILED
            ).count(),
            "total_amount": total_amount,
            "help_request_amount": help_request_amount,
            "charity_amount": charity_amount,
            "campaign_amount": campaign_amount,
            "campaign_donations": campaign_donations,
        }

        return Response(
            {
                "message": "Donation stats loaded successfully.",
                "donation_stats": data,
            },
            status=status.HTTP_200_OK,
        )


class RecentActivityAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DASHBOARD_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Dashboard",
            target_display="Recent activity",
            message="Dashboard recent activity was viewed.",
            metadata={"limit": request.query_params.get("limit", "10")},
        )
        try:
            limit = int(request.query_params.get("limit", 10))
        except ValueError:
            limit = 10

        recent_users = User.objects.order_by("-date_joined")[:limit]
        recent_pending_charities = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_verified=False,
            is_active=False,
            is_blocked=False,
        ).order_by("-date_joined")[:limit]

        recent_approved_charities = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_verified=True,
            is_active=True,
            is_blocked=False,
        ).order_by("-updated_at")[:limit]

        recent_rejected_charities = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_blocked=True,
        ).order_by("-updated_at")[:limit]

        recent_charity_profiles = CharityOrganization.objects.order_by(
            "-created_at"
        )[:limit]

        recent_campaigns = CharityCampaign.objects.select_related("charity").order_by(
            "-created_at"
        )[:limit]

        recent_help_requests = HelpRequest.objects.order_by("-created_at")[:limit]
        recent_donations = Donation.objects.order_by("-created_at")[:limit]

        activities = []

        for user in recent_users:
            if user.role == User.UserRole.NORMAL_USER:
                activities.append(
                    {
                        "activity_type": "USER_REGISTERED",
                        "title": "New user registered",
                        "description": f"{user.email} registered as normal user.",
                        "created_at": user.date_joined,
                    }
                )

            elif user.role == User.UserRole.SUPERADMIN:
                activities.append(
                    {
                        "activity_type": "SUPERADMIN_CREATED",
                        "title": "SuperAdmin account created",
                        "description": f"{user.email} registered as SuperAdmin.",
                        "created_at": user.date_joined,
                    }
                )

        for user in recent_pending_charities:
            activities.append(
                {
                    "activity_type": "CHARITY_REGISTRATION_PENDING",
                    "title": "New charity registration pending approval",
                    "description": (
                        f"{user.email} registered as charity. "
                        f"Registration No: {user.charity_registration_number}."
                    ),
                    "created_at": user.date_joined,
                }
            )

        for user in recent_approved_charities:
            activities.append(
                {
                    "activity_type": "CHARITY_REGISTRATION_APPROVED",
                    "title": "Charity registration approved",
                    "description": (
                        f"{user.email} charity account was approved. "
                        f"Registration No: {user.charity_registration_number}."
                    ),
                    "created_at": user.updated_at,
                }
            )

        for user in recent_rejected_charities:
            activities.append(
                {
                    "activity_type": "CHARITY_REGISTRATION_REJECTED",
                    "title": "Charity registration rejected",
                    "description": (
                        f"{user.email} charity account was rejected. "
                        f"Registration No: {user.charity_registration_number}."
                    ),
                    "created_at": user.updated_at,
                }
            )

        for charity in recent_charity_profiles:
            activities.append(
                {
                    "activity_type": "CHARITY_PROFILE_SUBMITTED",
                    "title": "Charity profile submitted",
                    "description": (
                        f"{charity.organization_name} submitted charity profile."
                    ),
                    "created_at": charity.created_at,
                }
            )

        for campaign in recent_campaigns:
            activities.append(
                {
                    "activity_type": "CAMPAIGN_CREATED",
                    "title": "Campaign created",
                    "description": (
                        f"{campaign.title} was created by "
                        f"{campaign.charity.organization_name}."
                    ),
                    "created_at": campaign.created_at,
                }
            )

        for help_request in recent_help_requests:
            activities.append(
                {
                    "activity_type": "HELP_REQUEST_CREATED",
                    "title": "New help request created",
                    "description": (
                        f"{help_request.full_name} requested "
                        f"₹{help_request.required_amount}."
                    ),
                    "created_at": help_request.created_at,
                }
            )

        for donation in recent_donations:
            activities.append(
                {
                    "activity_type": "DONATION_CREATED",
                    "title": "New donation recorded",
                    "description": (
                        f"Donation {donation.transaction_id} of "
                        f"₹{donation.amount} was recorded."
                    ),
                    "created_at": donation.created_at,
                }
            )

        activities = sorted(
            activities,
            key=lambda item: item["created_at"] or timezone.now(),
            reverse=True,
        )[:limit]

        return Response(
            {
                "message": "Recent activity loaded successfully.",
                "recent_activity": activities,
            },
            status=status.HTTP_200_OK,
        )


class SuperAdminAnalyticsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.ANALYTICS_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Analytics",
            target_display="SuperAdmin analytics",
            message="SuperAdmin analytics were viewed.",
            metadata={"days": request.query_params.get("days", "7")},
        )
        today = timezone.now().date()
        try:
            period_days = int(request.query_params.get("days", 7))
        except (TypeError, ValueError):
            period_days = 7

        if period_days not in {7, 30, 90}:
            period_days = 7

        period_start = today - timedelta(days=period_days - 1)
        last_30_days = today - timedelta(days=29)

        users = User.objects.all()
        charities = CharityOrganization.objects.all()
        campaigns = CharityCampaign.objects.all()
        help_requests = HelpRequest.objects.all()
        donations = Donation.objects.all()

        successful_donations = donations.filter(
            status=Donation.DonationStatus.SUCCESS
        )
        total_donations_count = donations.count()
        pending_donations_count = donations.filter(
            status=Donation.DonationStatus.PENDING
        ).count()
        failed_donations_count = donations.filter(
            status=Donation.DonationStatus.FAILED
        ).count()

        total_donation_amount = safe_decimal(
            successful_donations.aggregate(total=Sum("amount"))["total"]
        )

        donation_type_rows = (
            successful_donations.values("donation_type")
            .annotate(count=Count("id"), amount=Sum("amount"))
            .order_by("donation_type")
        )

        donation_type_breakdown = [
            {
                "label": row["donation_type"],
                "count": row["count"],
                "amount": safe_decimal(row["amount"]),
            }
            for row in donation_type_rows
        ]

        daily_donation_rows = (
            successful_donations.filter(donated_at__date__gte=period_start)
            .annotate(day=TruncDate("donated_at"))
            .values("day")
            .annotate(count=Count("id"), amount=Sum("amount"))
            .order_by("day")
        )

        daily_map = {
            row["day"]: {
                "count": row["count"],
                "amount": safe_decimal(row["amount"]),
            }
            for row in daily_donation_rows
        }

        daily_donation_trend = []

        for index in range(period_days):
            day = period_start + timedelta(days=index)
            row = daily_map.get(day, {"count": 0, "amount": Decimal("0.00")})

            daily_donation_trend.append(
                {
                    "date": day.isoformat(),
                    "label": day.strftime("%d %b"),
                    "count": row["count"],
                    "amount": row["amount"],
                }
            )

        user_role_breakdown = [
            {
                "label": "Normal Users",
                "value": users.filter(role=User.UserRole.NORMAL_USER).count(),
            },
            {
                "label": "Charities",
                "value": users.filter(role=User.UserRole.CHARITY).count(),
            },
            {
                "label": "Verification Officers",
                "value": users.filter(
                    role=User.UserRole.VERIFICATION_OFFICER
                ).count(),
            },
            {
                "label": "SuperAdmins",
                "value": users.filter(role=User.UserRole.SUPERADMIN).count(),
            },
        ]

        charity_status_breakdown = [
            {
                "label": "Pending",
                "value": charities.filter(
                    verification_status=CharityOrganization.VerificationStatus.PENDING
                ).count(),
            },
            {
                "label": "Approved",
                "value": charities.filter(
                    verification_status=CharityOrganization.VerificationStatus.APPROVED
                ).count(),
            },
            {
                "label": "Rejected",
                "value": charities.filter(
                    verification_status=CharityOrganization.VerificationStatus.REJECTED
                ).count(),
            },
            {
                "label": "Blocked",
                "value": charities.filter(is_blocked=True).count(),
            },
        ]

        campaign_status_breakdown = [
            {
                "label": "Pending",
                "value": campaigns.filter(
                    status=CharityCampaign.CampaignStatus.PENDING
                ).count(),
            },
            {
                "label": "Active",
                "value": campaigns.filter(
                    status=CharityCampaign.CampaignStatus.ACTIVE
                ).count(),
            },
            {
                "label": "Rejected",
                "value": campaigns.filter(
                    status=CharityCampaign.CampaignStatus.REJECTED
                ).count(),
            },
            {
                "label": "Completed",
                "value": campaigns.filter(
                    status=CharityCampaign.CampaignStatus.COMPLETED
                ).count(),
            },
        ]

        fraud_status_breakdown = []
        open_fraud_alerts = 0

        if FraudAlert:
            fraud_alerts = FraudAlert.objects.all()
            open_fraud_alerts = fraud_alerts.filter(
                status=FraudAlert.Status.OPEN
            ).count()

            fraud_status_breakdown = [
                {
                    "label": "Open",
                    "value": fraud_alerts.filter(
                        status=FraudAlert.Status.OPEN
                    ).count(),
                },
                {
                    "label": "Reviewed",
                    "value": fraud_alerts.filter(
                        status=FraudAlert.Status.REVIEWED
                    ).count(),
                },
                {
                    "label": "Resolved",
                    "value": fraud_alerts.filter(
                        status=FraudAlert.Status.RESOLVED
                    ).count(),
                },
                {
                    "label": "False Positive",
                    "value": fraud_alerts.filter(
                        status=FraudAlert.Status.FALSE_POSITIVE
                    ).count(),
                },
            ]

        audit_summary = {
            "total_logs": 0,
            "last_30_days": 0,
            "high_or_critical": 0,
        }

        if AuditLog:
            audit_summary = {
                "total_logs": AuditLog.objects.count(),
                "last_30_days": AuditLog.objects.filter(
                    created_at__date__gte=last_30_days
                ).count(),
                "high_or_critical": AuditLog.objects.filter(
                    severity__in=[
                        AuditLog.Severity.HIGH,
                        AuditLog.Severity.CRITICAL,
                    ]
                ).count(),
            }

        data = {
            "message": "SuperAdmin analytics loaded successfully.",
            "overview": {
                "total_users": users.count(),
                "active_users": users.filter(
                    is_active=True,
                    is_verified=True,
                    is_blocked=False,
                ).count(),
                "blocked_users": users.filter(is_blocked=True).count(),

                "total_charities": charities.count(),
                "approved_charities": charities.filter(
                    verification_status=CharityOrganization.VerificationStatus.APPROVED,
                    is_verified=True,
                    is_blocked=False,
                ).count(),

                "total_campaigns": campaigns.count(),
                "active_campaigns": campaigns.filter(
                    status=CharityCampaign.CampaignStatus.ACTIVE,
                    is_public=True,
                ).count(),

                "total_help_requests": help_requests.count(),
                "pending_help_requests": get_help_request_pending_count(),
                "verified_help_requests": get_help_request_verified_count(),

                "total_donations": successful_donations.count(),
                "total_donation_amount": total_donation_amount,
                "all_donations": total_donations_count,
                "pending_donations": pending_donations_count,
                "failed_donations": failed_donations_count,
                "donation_success_rate": round(
                    (successful_donations.count() / total_donations_count) * 100,
                    2,
                )
                if total_donations_count
                else 0,
                "campaign_goal_amount": safe_decimal(
                    campaigns.aggregate(total=Sum("goal_amount"))["total"]
                ),
                "campaign_collected_amount": safe_decimal(
                    campaigns.aggregate(total=Sum("collected_amount"))["total"]
                ),

                "open_fraud_alerts": open_fraud_alerts,
            },
            "breakdowns": {
                "users_by_role": user_role_breakdown,
                "charities_by_status": charity_status_breakdown,
                "campaigns_by_status": campaign_status_breakdown,
                "help_requests_by_status": get_help_request_status_breakdown(),
                "donations_by_type": donation_type_breakdown,
                "fraud_by_status": fraud_status_breakdown,
            },
            "trends": {
                "daily_donations": daily_donation_trend,
                "period_days": period_days,
                "period_start": period_start.isoformat(),
                "period_end": today.isoformat(),
            },
            "audit": audit_summary,
        }

        return Response(data, status=status.HTTP_200_OK)


class AdvancedReportingAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        report_type = (request.query_params.get("report") or "SUMMARY").upper()
        if report_type not in REPORT_TYPES:
            return Response(
                {
                    "detail": "Unsupported report type.",
                    "available_reports": sorted(REPORT_TYPES),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        start_date, end_date, date_errors = parse_report_dates(request.query_params)
        if date_errors:
            return Response(
                {"detail": "Invalid report date range.", "errors": date_errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        report = build_advanced_report(
            report_type=report_type,
            start_date=start_date,
            end_date=end_date,
        )
        download_format = (request.query_params.get("download") or "json").lower()
        if download_format not in {"json", "csv", "pdf"}:
            return Response(
                {"detail": "download must be json, csv, or pdf."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.ANALYTICS_VIEWED,
            severity=(
                AuditLog.Severity.MEDIUM
                if download_format != "json"
                else AuditLog.Severity.LOW
            ),
            target_model="AdvancedReport",
            target_display=f"{report_type} report",
            message="SuperAdmin advanced reporting data was viewed or exported.",
            metadata={
                "report": report_type,
                "format": download_format,
                "date_from": start_date.isoformat() if start_date else None,
                "date_to": end_date.isoformat() if end_date else None,
            },
        )

        if download_format != "json":
            return report_download_response(report, download_format)
        return Response(report, status=status.HTTP_200_OK)


class ProductionReadinessAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        output = StringIO()
        try:
            call_command("check_production_readiness", stdout=output)
            ready = True
        except CommandError as error:
            ready = False
            failure_summary = str(error)
        else:
            failure_summary = ""

        checks = []
        for line in output.getvalue().splitlines():
            if ": " not in line:
                continue
            label, detail = line.split(": ", 1)
            passed = not any(
                marker in detail.lower()
                for marker in (
                    "not ready",
                    "missing",
                    "unavailable",
                    "pending",
                    "failed",
                    "demo-only",
                )
            )
            checks.append(
                {
                    "key": label.strip().lower().replace(" ", "_"),
                    "label": label.strip().title(),
                    "status": "PASS" if passed else "FAIL",
                    "detail": detail.strip(),
                }
            )

        return Response(
            {
                "ready": ready,
                "payment_mode": settings.PAYMENT_OPERATING_MODE,
                "checks": checks,
                "failure_summary": failure_summary,
            },
            status=status.HTTP_200_OK,
        )


class LaunchReadinessEvidenceListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = LaunchReadinessEvidenceSerializer
    queryset = LaunchReadinessEvidence.objects.select_related("recorded_by")

    def get_permissions(self):
        if self.request.method == "POST":
            return [
                permissions.IsAuthenticated(),
                IsSuperAdmin(),
                IsAdminStepUp(),
            ]
        return [permissions.IsAuthenticated(), IsSuperAdmin()]

    def perform_create(self, serializer):
        serializer.instance = LaunchReadinessEvidence.issue(
            environment=serializer.validated_data["environment"],
            status=serializer.validated_data["status"],
            report=serializer.validated_data["report"],
            git_revision=serializer.validated_data.get("git_revision", ""),
            recorded_by=self.request.user,
        )


class OperationalHealthAPIView(APIView):
    """Return safe live probes and queue thresholds for internal operators."""

    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get(self, request):
        checked_at = timezone.now().isoformat()
        checks = []

        def add_check(key, label, state, detail):
            checks.append(
                {
                    "key": key,
                    "label": label,
                    "status": state,
                    "detail": detail,
                }
            )

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception as error:
            add_check("database", "Database", "FAIL", f"Unavailable ({error.__class__.__name__}).")
        else:
            add_check("database", "Database", "PASS", "Database query succeeded.")

        try:
            storage_ready = default_storage.exists(settings.STORAGE_HEALTHCHECK_KEY)
        except Exception as error:
            storage_ready = False
            storage_detail = f"Storage probe failed ({error.__class__.__name__})."
        else:
            storage_detail = (
                "Healthcheck object is present."
                if storage_ready
                else "Healthcheck object is missing."
            )
        add_check("storage", "Object storage", "PASS" if storage_ready else "FAIL", storage_detail)

        try:
            marker = verify_backup_marker(
                default_storage,
                settings.BACKUP_VERIFICATION_OBJECT,
            )
        except BackupMarkerValidationError as error:
            add_check("backup", "Backup restore", "FAIL", str(error))
        else:
            age = float(marker.get("age_days", 0))
            add_check("backup", "Backup restore", "PASS", f"Verified {age:.1f} days ago.")

        email_backend = str(getattr(settings, "EMAIL_BACKEND", ""))
        smtp_ready = (
            email_backend.endswith("smtp.EmailBackend")
            and bool(getattr(settings, "EMAIL_HOST", ""))
            and int(getattr(settings, "EMAIL_PORT", 0) or 0) > 0
        )
        add_check(
            "email",
            "SMTP email",
            "PASS" if smtp_ready else "WARN",
            "SMTP backend is configured." if smtp_ready else "Receipt email is not configured.",
        )

        push_enabled = bool(getattr(settings, "PUSH_NOTIFICATIONS_ENABLED", False))
        push_errors = get_push_configuration_errors() if push_enabled else []
        push_status = "PASS" if push_enabled and not push_errors else "WARN" if not push_enabled else "FAIL"
        add_check(
            "push",
            "Firebase push",
            push_status,
            "Firebase push is ready."
            if push_status == "PASS"
            else "Push is disabled."
            if not push_enabled
            else "; ".join(push_errors),
        )

        payment = payment_capabilities()
        payment_status = "PASS" if payment.get("live_enabled") else "WARN"
        add_check(
            "payments",
            "Payment settlement",
            payment_status,
            payment.get("message", "Payment capability loaded."),
        )

        pending_approvals = (
            get_pending_charity_account_count()
            + get_pending_charity_profile_count()
            + get_help_request_pending_count()
            + CharityCampaign.objects.filter(status=CharityCampaign.CampaignStatus.PENDING).count()
        )
        failed_donations = Donation.objects.filter(
            status=Donation.DonationStatus.FAILED,
            updated_at__gte=timezone.now() - timedelta(hours=24),
        ).count()
        queued_push = PushDelivery.objects.filter(
            status=PushDelivery.Status.QUEUED,
        ).count()
        failed_push = PushDelivery.objects.filter(
            status=PushDelivery.Status.FAILED,
        ).count()

        thresholds = {
            "pending_approvals": int(getattr(settings, "OPERATIONS_ALERT_PENDING_APPROVALS", 25)),
            "failed_donations_24h": int(getattr(settings, "OPERATIONS_ALERT_FAILED_DONATIONS", 10)),
            "queued_push_deliveries": int(getattr(settings, "OPERATIONS_ALERT_QUEUED_PUSH_DELIVERIES", 50)),
        }
        metrics = {
            "pending_approvals": pending_approvals,
            "failed_donations_24h": failed_donations,
            "queued_push_deliveries": queued_push,
            "failed_push_deliveries": failed_push,
        }
        alerts = []

        def threshold_alert(code, title, metric, severity="MEDIUM"):
            if metrics[metric] >= thresholds[metric]:
                alerts.append(
                    {
                        "code": code,
                        "title": title,
                        "severity": severity,
                        "metric": metric,
                        "value": metrics[metric],
                        "threshold": thresholds[metric],
                    }
                )

        threshold_alert(
            "PENDING_APPROVALS_BACKLOG",
            "Approval backlog is above the configured threshold.",
            "pending_approvals",
        )
        threshold_alert(
            "FAILED_DONATIONS_SPIKE",
            "Failed donations in the last 24 hours are above threshold.",
            "failed_donations_24h",
            severity="HIGH",
        )
        threshold_alert(
            "PUSH_QUEUE_BACKLOG",
            "Queued push deliveries are above the configured threshold.",
            "queued_push_deliveries",
        )

        failed_checks = sum(check["status"] == "FAIL" for check in checks)
        overall = "CRITICAL" if failed_checks else "DEGRADED" if alerts or any(
            check["status"] == "WARN" for check in checks
        ) else "HEALTHY"
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DASHBOARD_VIEWED,
            severity=AuditLog.Severity.MEDIUM if overall != "HEALTHY" else AuditLog.Severity.LOW,
            target_model="OperationalHealth",
            target_display="Operational health dashboard",
            message="Operational health dashboard was viewed.",
            metadata={"overall": overall, "alert_count": len(alerts)},
        )
        return Response(
            {
                "checked_at": checked_at,
                "overall": overall,
                "checks": checks,
                "metrics": metrics,
                "thresholds": thresholds,
                "alerts": alerts,
            },
            status=status.HTTP_200_OK,
        )


def collect_database_performance_sample():
    slow_threshold_ms = max(1, int(getattr(settings, "DATABASE_SLOW_QUERY_THRESHOLD_MS", 250)))
    query_count = 0
    slow_query_count = 0
    started = perf_counter()

    def timing_wrapper(execute, sql, params, many, context):
        nonlocal query_count, slow_query_count
        query_started = perf_counter()
        try:
            return execute(sql, params, many, context)
        finally:
            query_count += 1
            elapsed_ms = (perf_counter() - query_started) * 1000
            if elapsed_ms >= slow_threshold_ms:
                slow_query_count += 1

    try:
        with connection.execute_wrapper(timing_wrapper):
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
    except Exception as error:
        return {
            "latency_ms": None,
            "query_count": query_count,
            "slow_query_count": slow_query_count,
            "status": DatabasePerformanceSample.Status.FAILED,
            "error_code": error.__class__.__name__,
        }

    latency_ms = round((perf_counter() - started) * 1000, 3)
    warn_threshold_ms = max(1, int(getattr(settings, "DATABASE_LATENCY_WARN_MS", 200)))
    critical_threshold_ms = max(
        warn_threshold_ms,
        int(getattr(settings, "DATABASE_LATENCY_CRITICAL_MS", 1000)),
    )
    if latency_ms >= critical_threshold_ms:
        sample_status = DatabasePerformanceSample.Status.FAILED
    elif latency_ms >= warn_threshold_ms or slow_query_count:
        sample_status = DatabasePerformanceSample.Status.DEGRADED
    else:
        sample_status = DatabasePerformanceSample.Status.HEALTHY
    return {
        "latency_ms": latency_ms,
        "query_count": query_count,
        "slow_query_count": slow_query_count,
        "status": sample_status,
        "error_code": "",
    }


def performance_percentile(values, percentile):
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, round((percentile / 100) * (len(ordered) - 1))))
    return round(ordered[index], 3)


class DatabasePerformanceAPIView(APIView):
    """Expose aggregate DB probe performance without exposing SQL or payloads."""

    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get(self, request):
        try:
            lookback_hours = max(1, min(168, int(request.query_params.get("hours", "24"))))
        except (TypeError, ValueError):
            return Response(
                {"detail": "hours must be an integer between 1 and 168."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        sample = collect_database_performance_sample()
        current = DatabasePerformanceSample.objects.create(
            checked_at=now,
            database_alias="default",
            latency_ms=sample["latency_ms"],
            query_count=sample["query_count"],
            slow_query_count=sample["slow_query_count"],
            status=sample["status"],
            error_code=sample["error_code"],
        )
        since = now - timedelta(hours=lookback_hours)
        samples = list(
            DatabasePerformanceSample.objects.filter(
                database_alias="default",
                checked_at__gte=since,
            ).order_by("-checked_at")[:500]
        )
        latency_values = [float(item.latency_ms) for item in samples if item.latency_ms is not None]
        query_values = [item.query_count for item in samples]
        slow_values = [item.slow_query_count for item in samples]
        warn_threshold_ms = int(getattr(settings, "DATABASE_LATENCY_WARN_MS", 200))
        critical_threshold_ms = int(getattr(settings, "DATABASE_LATENCY_CRITICAL_MS", 1000))
        alerts = []
        if current.status == DatabasePerformanceSample.Status.FAILED:
            alerts.append({"code": "DATABASE_PROBE_FAILED", "severity": "CRITICAL"})
        elif current.latency_ms is not None and float(current.latency_ms) >= critical_threshold_ms:
            alerts.append({"code": "DATABASE_LATENCY_CRITICAL", "severity": "CRITICAL", "value_ms": float(current.latency_ms)})
        elif current.latency_ms is not None and float(current.latency_ms) >= warn_threshold_ms:
            alerts.append({"code": "DATABASE_LATENCY_HIGH", "severity": "HIGH", "value_ms": float(current.latency_ms)})
        if current.slow_query_count:
            alerts.append({"code": "SLOW_QUERIES_DETECTED", "severity": "HIGH", "value": current.slow_query_count})

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.ANALYTICS_VIEWED,
            severity=AuditLog.Severity.MEDIUM if alerts else AuditLog.Severity.LOW,
            target_model="DatabasePerformanceSample",
            target_id=str(current.id),
            target_display="Database performance dashboard",
            message="Database performance dashboard was viewed.",
            metadata={"lookback_hours": lookback_hours, "alert_count": len(alerts)},
        )
        return Response(
            {
                "checked_at": now.isoformat(),
                "overall": "CRITICAL" if current.status == DatabasePerformanceSample.Status.FAILED else "DEGRADED" if alerts else "HEALTHY",
                "database": {
                    "alias": "default",
                    "vendor": connection.vendor,
                    "engine": str(connection.settings_dict.get("ENGINE", "")).rsplit(".", 1)[-1],
                },
                "current": {
                    "latency_ms": float(current.latency_ms) if current.latency_ms is not None else None,
                    "query_count": current.query_count,
                    "slow_query_count": current.slow_query_count,
                    "status": current.status,
                    "error_code": current.error_code,
                },
                "summary": {
                    "lookback_hours": lookback_hours,
                    "sample_count": len(samples),
                    "failed_samples": sum(item.status == DatabasePerformanceSample.Status.FAILED for item in samples),
                    "latency_ms": {
                        "p50": performance_percentile(latency_values, 50),
                        "p95": performance_percentile(latency_values, 95),
                        "max": round(max(latency_values), 3) if latency_values else None,
                    },
                    "average_query_count": round(sum(query_values) / len(query_values), 2) if query_values else 0,
                    "slow_query_count": sum(slow_values),
                },
                "thresholds": {
                    "latency_warn_ms": warn_threshold_ms,
                    "latency_critical_ms": critical_threshold_ms,
                    "slow_query_ms": int(getattr(settings, "DATABASE_SLOW_QUERY_THRESHOLD_MS", 250)),
                },
                "alerts": alerts,
                "recent_samples": [
                    {
                        "checked_at": item.checked_at.isoformat(),
                        "latency_ms": float(item.latency_ms) if item.latency_ms is not None else None,
                        "query_count": item.query_count,
                        "slow_query_count": item.slow_query_count,
                        "status": item.status,
                    }
                    for item in samples[:50]
                ],
            },
            status=status.HTTP_200_OK,
        )


class IncidentListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = IncidentSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get_queryset(self):
        queryset = Incident.objects.select_related("owner")
        incident_status = self.request.query_params.get("status", "").strip()
        severity = self.request.query_params.get("severity", "").strip()
        if incident_status:
            queryset = queryset.filter(status=incident_status)
        if severity:
            queryset = queryset.filter(severity=severity)
        return queryset

    def perform_create(self, serializer):
        incident = serializer.save(owner=self.request.user)
        create_audit_log(
            request=self.request,
            target=incident,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Incident {incident.incident_key} was opened.",
            metadata={
                "incident_id": incident.id,
                "incident_key": incident.incident_key,
                "severity": incident.severity,
            },
        )


class IncidentDetailAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = IncidentSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]
    queryset = Incident.objects.select_related("owner")

    def perform_update(self, serializer):
        incident = serializer.save()
        create_audit_log(
            request=self.request,
            target=incident,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Incident {incident.incident_key} was updated.",
            metadata={
                "incident_id": incident.id,
                "status": incident.status,
                "severity": incident.severity,
            },
        )


class IncidentEscalationListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = IncidentEscalationSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get_incident(self):
        return generics.get_object_or_404(Incident, pk=self.kwargs["incident_id"])

    def get_queryset(self):
        return IncidentEscalation.objects.filter(
            incident_id=self.kwargs["incident_id"]
        ).select_related("escalated_by")

    def perform_create(self, serializer):
        incident = self.get_incident()
        escalation = serializer.save(incident=incident, escalated_by=self.request.user)
        create_audit_log(
            request=self.request,
            target=escalation,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Incident {incident.incident_key} was escalated to level {escalation.level}.",
            metadata={
                "incident_id": incident.id,
                "escalation_id": escalation.id,
                "level": escalation.level,
                "channel": escalation.channel,
            },
        )

