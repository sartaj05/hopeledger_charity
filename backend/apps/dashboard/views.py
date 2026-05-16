from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.charities.models import CharityOrganization
from apps.common.permissions import IsSuperAdmin
from apps.donations.models import Donation
from apps.help_requests.models import HelpRequest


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


class DashboardOverviewAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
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

            # IMPORTANT:
            # This now includes charity account registrations + charity profiles.
            "pending_charities": pending_charity_accounts + pending_charity_profiles,
            "pending_charity_accounts": pending_charity_accounts,
            "pending_charity_profiles": pending_charity_profiles,

            "rejected_charities": CharityOrganization.objects.filter(
                verification_status=CharityOrganization.VerificationStatus.REJECTED
            ).count(),

            "total_help_requests": HelpRequest.objects.count(),
            "verified_help_requests": HelpRequest.objects.filter(
                verification_status=HelpRequest.VerificationStatus.VERIFIED
            ).count(),
            "pending_help_requests": HelpRequest.objects.filter(
                verification_status=HelpRequest.VerificationStatus.PENDING
            ).count(),
            "rejected_help_requests": HelpRequest.objects.filter(
                verification_status=HelpRequest.VerificationStatus.REJECTED
            ).count(),

            "total_donations": successful_donations.count(),
            "total_donation_amount": total_donation_amount,
            "total_help_request_donation_amount": help_request_donation_amount,
            "total_charity_donation_amount": charity_donation_amount,
        }

        return Response(
            {
                "message": "Dashboard overview loaded successfully.",
                "overview": data,
            },
            status=status.HTTP_200_OK,
        )


class PendingApprovalsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        pending_charity_accounts = get_pending_charity_account_count()
        pending_charity_profiles = get_pending_charity_profile_count()

        pending_charities = pending_charity_accounts + pending_charity_profiles

        pending_help_requests = HelpRequest.objects.filter(
            verification_status=HelpRequest.VerificationStatus.PENDING
        ).count()

        data = {
            "pending_charities": pending_charities,
            "pending_charity_accounts": pending_charity_accounts,
            "pending_charity_profiles": pending_charity_profiles,
            "pending_help_requests": pending_help_requests,
            "total_pending_approvals": pending_charities + pending_help_requests,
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
        data = {
            "total_users": User.objects.count(),
            "active_users": User.objects.filter(is_active=True).count(),
            "blocked_users": User.objects.filter(is_blocked=True).count(),
            "verified_users": User.objects.filter(is_verified=True).count(),
            "normal_users": User.objects.filter(role=User.UserRole.NORMAL_USER).count(),
            "charity_users": User.objects.filter(role=User.UserRole.CHARITY).count(),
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

        recent_charity_profiles = CharityOrganization.objects.order_by("-created_at")[:limit]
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
                    "description": f"{charity.organization_name} submitted charity profile.",
                    "created_at": charity.created_at,
                }
            )

        for help_request in recent_help_requests:
            activities.append(
                {
                    "activity_type": "HELP_REQUEST_CREATED",
                    "title": "New help request created",
                    "description": (
                        f"{help_request.full_name} requested "
                        f"₹{help_request.required_amount} for {help_request.category}."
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
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        try:
            limit = int(request.query_params.get("limit", 10))
        except ValueError:
            limit = 10

        recent_users = User.objects.order_by("-date_joined")[:limit]
        recent_charities = CharityOrganization.objects.order_by("-created_at")[:limit]
        recent_help_requests = HelpRequest.objects.order_by("-created_at")[:limit]
        recent_donations = Donation.objects.order_by("-created_at")[:limit]

        activities = []

        for user in recent_users:
            if user.role == User.UserRole.CHARITY and not user.is_verified:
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
            elif user.role == User.UserRole.CHARITY and user.is_verified:
                activities.append(
                    {
                        "activity_type": "CHARITY_REGISTRATION_APPROVED",
                        "title": "Charity account approved",
                        "description": (
                            f"{user.email} charity account is approved. "
                            f"Registration No: {user.charity_registration_number}."
                        ),
                        "created_at": user.updated_at,
                    }
                )
            else:
                activities.append(
                    {
                        "activity_type": "USER_REGISTERED",
                        "title": "New user registered",
                        "description": f"{user.email} registered as {user.role}.",
                        "created_at": user.date_joined,
                    }
                )
        for charity in recent_charities:
            activities.append(
                {
                    "activity_type": "CHARITY_PROFILE_SUBMITTED",
                    "title": "Charity profile submitted",
                    "description": f"{charity.organization_name} submitted charity profile.",
                    "created_at": charity.created_at,
                }
            )

        for help_request in recent_help_requests:
            activities.append(
                {
                    "activity_type": "HELP_REQUEST_CREATED",
                    "title": "New help request created",
                    "description": f"{help_request.full_name} requested ₹{help_request.required_amount} for {help_request.category}.",
                    "created_at": help_request.created_at,
                }
            )

        for donation in recent_donations:
            activities.append(
                {
                    "activity_type": "DONATION_CREATED",
                    "title": "New donation recorded",
                    "description": f"Donation {donation.transaction_id} of ₹{donation.amount} was recorded.",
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