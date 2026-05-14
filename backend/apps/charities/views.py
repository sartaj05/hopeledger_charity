from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.common.permissions import IsCharityUser, IsSuperAdmin

from .models import CharityCampaign, CharityOrganization
from .serializers import (
    CharityApprovalSerializer,
    CharityCampaignSerializer,
    CharityDashboardSerializer,
    CharityOrganizationCreateSerializer,
    CharityOrganizationDetailSerializer,
    CharityOrganizationListSerializer,
    CharityRejectionSerializer,
)


class CharityOrganizationCreateAPIView(generics.CreateAPIView):
    """
    Charity user registers organization.
    Status remains PENDING until SuperAdmin approves it.
    """

    serializer_class = CharityOrganizationCreateSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]


class CharityOrganizationListAPIView(generics.ListAPIView):
    """
    Public list of approved charities only.
    """

    serializer_class = CharityOrganizationListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return CharityOrganization.objects.filter(
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            is_blocked=False,
        ).select_related("user")


class CharityOrganizationDetailAPIView(generics.RetrieveAPIView):
    """
    Public detail of approved charity.
    """

    serializer_class = CharityOrganizationDetailSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return CharityOrganization.objects.filter(
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            is_blocked=False,
        ).select_related("user", "approved_by")


class MyCharityProfileAPIView(generics.RetrieveUpdateAPIView):
    """
    Charity user can view/update own charity profile.
    Approval fields cannot be edited here.
    """

    serializer_class = CharityOrganizationDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_object(self):
        return self.request.user.charity_profile


class PendingCharityListAPIView(generics.ListAPIView):
    """
    SuperAdmin can see pending charity approvals.
    """

    serializer_class = CharityOrganizationListSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        return CharityOrganization.objects.filter(
            verification_status=CharityOrganization.VerificationStatus.PENDING
        ).select_related("user")


class SuperAdminCharityDetailAPIView(generics.RetrieveAPIView):
    """
    SuperAdmin can see any charity detail.
    """

    serializer_class = CharityOrganizationDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    queryset = CharityOrganization.objects.select_related("user", "approved_by").all()


class ApproveCharityAPIView(APIView):
    """
    SuperAdmin approves a charity organization.
    """

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        serializer = CharityApprovalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        charity = generics.get_object_or_404(CharityOrganization, pk=pk)

        if charity.verification_status == CharityOrganization.VerificationStatus.APPROVED:
            return Response(
                {"message": "This charity is already approved."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        charity.verification_status = CharityOrganization.VerificationStatus.APPROVED
        charity.is_verified = True
        charity.is_blocked = False
        charity.approved_by = request.user
        charity.approved_at = timezone.now()
        charity.rejection_reason = ""
        charity.save(
            update_fields=[
                "verification_status",
                "is_verified",
                "is_blocked",
                "approved_by",
                "approved_at",
                "rejection_reason",
                "updated_at",
            ]
        )

        charity.user.is_verified = True
        charity.user.is_blocked = False
        charity.user.save(update_fields=["is_verified", "is_blocked"])

        return Response(
            {
                "message": "Charity approved successfully.",
                "charity": CharityOrganizationDetailSerializer(charity).data,
            },
            status=status.HTTP_200_OK,
        )


class RejectCharityAPIView(APIView):
    """
    SuperAdmin rejects a charity organization.
    """

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        serializer = CharityRejectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        charity = generics.get_object_or_404(CharityOrganization, pk=pk)

        if charity.verification_status == CharityOrganization.VerificationStatus.REJECTED:
            return Response(
                {"message": "This charity is already rejected."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        charity.verification_status = CharityOrganization.VerificationStatus.REJECTED
        charity.is_verified = False
        charity.approved_by = None
        charity.approved_at = None
        charity.rejection_reason = serializer.validated_data["rejection_reason"]
        charity.save(
            update_fields=[
                "verification_status",
                "is_verified",
                "approved_by",
                "approved_at",
                "rejection_reason",
                "updated_at",
            ]
        )

        charity.user.is_verified = False
        charity.user.save(update_fields=["is_verified"])

        return Response(
            {
                "message": "Charity rejected successfully.",
                "charity": CharityOrganizationDetailSerializer(charity).data,
            },
            status=status.HTTP_200_OK,
        )


class CharityDashboardAPIView(APIView):
    """
    Base charity dashboard for approved/pending charity user.
    """

    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get(self, request):
        try:
            charity = request.user.charity_profile
        except CharityOrganization.DoesNotExist:
            return Response(
                {
                    "message": "No charity organization profile found. Please register your charity first.",
                    "has_charity_profile": False,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        charity = (
            CharityOrganization.objects.filter(pk=charity.pk)
            .annotate(
                total_campaigns=Count("campaigns"),
                active_campaigns=Count(
                    "campaigns",
                    filter=Q(campaigns__status=CharityCampaign.CampaignStatus.ACTIVE),
                ),
                pending_campaigns=Count(
                    "campaigns",
                    filter=Q(campaigns__status=CharityCampaign.CampaignStatus.PENDING),
                ),
            )
            .first()
        )

        return Response(
            {
                "message": "Charity dashboard loaded successfully.",
                "has_charity_profile": True,
                "dashboard": CharityDashboardSerializer(charity).data,
            },
            status=status.HTTP_200_OK,
        )


class CharityCampaignCreateListAPIView(generics.ListCreateAPIView):
    """
    Charity user can create/list own campaigns.
    Campaign approval workflow comes later.
    """

    serializer_class = CharityCampaignSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_queryset(self):
        return CharityCampaign.objects.filter(
            charity=self.request.user.charity_profile
        ).select_related("charity")

    def perform_create(self, serializer):
        serializer.save(
            charity=self.request.user.charity_profile,
            status=CharityCampaign.CampaignStatus.PENDING,
            is_public=False,
        )