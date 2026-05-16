from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import NotFound, ValidationError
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


def get_user_charity_profile(user):
    try:
        return user.charity_profile
    except CharityOrganization.DoesNotExist:
        return None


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
        charity = get_user_charity_profile(self.request.user)

        if not charity:
            raise NotFound(
                {
                    "message": "No charity organization profile found. Please register your charity first.",
                    "has_charity_profile": False,
                }
            )

        return charity


class PendingCharityListAPIView(generics.ListAPIView):
    """
    SuperAdmin can see pending charity organization profile approvals.
    Kept for old workflow compatibility.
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
    SuperAdmin approves a charity organization profile.
    Kept for old workflow compatibility.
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
        charity.user.is_active = True
        charity.user.is_blocked = False
        charity.user.save(
            update_fields=[
                "is_verified",
                "is_active",
                "is_blocked",
            ]
        )

        return Response(
            {
                "message": "Charity approved successfully.",
                "charity": CharityOrganizationDetailSerializer(charity).data,
            },
            status=status.HTTP_200_OK,
        )


class RejectCharityAPIView(APIView):
    """
    SuperAdmin rejects a charity organization profile.
    Kept for old workflow compatibility.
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
        charity = get_user_charity_profile(request.user)

        if not charity:
            return Response(
                {
                    "message": "No charity organization profile found. Please register your charity first.",
                    "has_charity_profile": False,
                    "dashboard": None,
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
    Created campaigns stay pending until SuperAdmin approves them.
    """

    serializer_class = CharityCampaignSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_queryset(self):
        charity = get_user_charity_profile(self.request.user)

        if not charity:
            return CharityCampaign.objects.none()

        return CharityCampaign.objects.filter(
            charity=charity
        ).select_related("charity").order_by("-created_at")

    def list(self, request, *args, **kwargs):
        charity = get_user_charity_profile(request.user)

        if not charity:
            return Response(
                {
                    "message": "No charity organization profile found. Please register your charity first.",
                    "has_charity_profile": False,
                    "results": [],
                },
                status=status.HTTP_200_OK,
            )

        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        charity = get_user_charity_profile(self.request.user)

        if not charity:
            raise ValidationError(
                {
                    "message": "Please submit your charity profile before creating campaigns."
                }
            )

        if charity.verification_status != CharityOrganization.VerificationStatus.APPROVED:
            raise ValidationError(
                {
                    "message": "Your charity profile must be approved before creating campaigns."
                }
            )

        if not charity.is_verified or charity.is_blocked:
            raise ValidationError(
                {
                    "message": "Your charity profile is not eligible to create campaigns."
                }
            )

        serializer.save(
            charity=charity,
            status=CharityCampaign.CampaignStatus.PENDING,
            is_public=False,
        )


class PublicCampaignListAPIView(generics.ListAPIView):
    """
    Public list of approved and visible charity campaigns.
    Landing page can use this.
    """

    serializer_class = CharityCampaignSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return CharityCampaign.objects.filter(
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
            charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            charity__is_verified=True,
            charity__is_blocked=False,
        ).select_related("charity").order_by("-created_at")


class SuperAdminCampaignListAPIView(APIView):
    """
    SuperAdmin can see all campaigns grouped by status.
    """

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        campaigns = CharityCampaign.objects.select_related("charity").order_by(
            "-created_at"
        )

        pending = campaigns.filter(status=CharityCampaign.CampaignStatus.PENDING)
        active = campaigns.filter(status=CharityCampaign.CampaignStatus.ACTIVE)
        rejected = campaigns.filter(status=CharityCampaign.CampaignStatus.REJECTED)
        completed = campaigns.filter(status=CharityCampaign.CampaignStatus.COMPLETED)

        return Response(
            {
                "message": "Campaign approval records loaded successfully.",
                "summary": {
                    "pending_count": pending.count(),
                    "active_count": active.count(),
                    "rejected_count": rejected.count(),
                    "completed_count": completed.count(),
                    "total_count": campaigns.count(),
                },
                "pending": CharityCampaignSerializer(pending, many=True).data,
                "active": CharityCampaignSerializer(active, many=True).data,
                "rejected": CharityCampaignSerializer(rejected, many=True).data,
                "completed": CharityCampaignSerializer(completed, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class PendingCampaignListAPIView(generics.ListAPIView):
    """
    SuperAdmin can see only pending campaigns.
    """

    serializer_class = CharityCampaignSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        return CharityCampaign.objects.filter(
            status=CharityCampaign.CampaignStatus.PENDING
        ).select_related("charity").order_by("-created_at")


class ApproveCampaignAPIView(APIView):
    """
    SuperAdmin approves campaign.
    Approved campaign becomes public and active.
    """

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        campaign = generics.get_object_or_404(
            CharityCampaign.objects.select_related("charity"),
            pk=pk,
        )

        if campaign.status == CharityCampaign.CampaignStatus.ACTIVE:
            return Response(
                {"message": "This campaign is already active."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        charity = campaign.charity

        if not charity.can_receive_donations:
            return Response(
                {
                    "message": "Campaign cannot be approved because charity is not approved or is blocked."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        campaign.status = CharityCampaign.CampaignStatus.ACTIVE
        campaign.is_public = True
        campaign.save(update_fields=["status", "is_public", "updated_at"])

        return Response(
            {
                "message": "Campaign approved successfully and is now public.",
                "campaign": CharityCampaignSerializer(campaign).data,
            },
            status=status.HTTP_200_OK,
        )


class RejectCampaignAPIView(APIView):
    """
    SuperAdmin rejects campaign.
    """

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        campaign = generics.get_object_or_404(CharityCampaign, pk=pk)

        if campaign.status == CharityCampaign.CampaignStatus.REJECTED:
            return Response(
                {"message": "This campaign is already rejected."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        campaign.status = CharityCampaign.CampaignStatus.REJECTED
        campaign.is_public = False
        campaign.save(update_fields=["status", "is_public", "updated_at"])

        return Response(
            {
                "message": "Campaign rejected successfully.",
                "campaign": CharityCampaignSerializer(campaign).data,
            },
            status=status.HTTP_200_OK,
        )