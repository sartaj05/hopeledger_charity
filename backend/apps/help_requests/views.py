from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsNormalUser, IsOwnerOrSuperAdmin, IsSuperAdmin

from .models import HelpRequest, HelpRequestDocument
from .serializers import (
    HelpRequestApprovalSerializer,
    HelpRequestCreateSerializer,
    HelpRequestDetailSerializer,
    HelpRequestDocumentUploadSerializer,
    HelpRequestListSerializer,
    HelpRequestRejectionSerializer,
)


class HelpRequestCreateListAPIView(generics.ListCreateAPIView):
    """
    Normal user can create and list own help requests.
    """

    permission_classes = [permissions.IsAuthenticated, IsNormalUser]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return HelpRequestCreateSerializer

        return HelpRequestListSerializer

    def get_queryset(self):
        return HelpRequest.objects.filter(
            requester=self.request.user
        ).select_related("requester")


class MyHelpRequestDetailAPIView(generics.RetrieveUpdateAPIView):
    """
    Normal user can view/update own help request only while it is still pending.
    """

    serializer_class = HelpRequestDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsNormalUser, IsOwnerOrSuperAdmin]

    def get_queryset(self):
        return HelpRequest.objects.filter(
            requester=self.request.user
        ).prefetch_related("documents").select_related("requester", "verified_by")

    def update(self, request, *args, **kwargs):
        help_request = self.get_object()

        if help_request.verification_status != HelpRequest.VerificationStatus.PENDING:
            return Response(
                {
                    "message": "Only pending help requests can be updated."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return super().update(request, *args, **kwargs)


class HelpRequestDocumentUploadAPIView(generics.CreateAPIView):
    """
    Normal user uploads document for own pending help request.
    """

    serializer_class = HelpRequestDocumentUploadSerializer
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]
    parser_classes = [MultiPartParser, FormParser]

    def perform_create(self, serializer):
        help_request = generics.get_object_or_404(
            HelpRequest,
            pk=self.kwargs["pk"],
            requester=self.request.user,
        )

        if help_request.verification_status != HelpRequest.VerificationStatus.PENDING:
            raise ValueError("Documents can be uploaded only for pending help requests.")

        serializer.save(
            help_request=help_request,
            uploaded_by=self.request.user,
        )

    def create(self, request, *args, **kwargs):
        help_request = generics.get_object_or_404(
            HelpRequest,
            pk=self.kwargs["pk"],
            requester=request.user,
        )

        if help_request.verification_status != HelpRequest.VerificationStatus.PENDING:
            return Response(
                {
                    "message": "Documents can be uploaded only for pending help requests."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return super().create(request, *args, **kwargs)


class PublicVerifiedHelpRequestListAPIView(generics.ListAPIView):
    """
    Public can see only verified and public help requests.
    """

    serializer_class = HelpRequestListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = HelpRequest.objects.filter(
            verification_status=HelpRequest.VerificationStatus.VERIFIED,
            is_public=True,
            is_blocked=False,
        ).select_related("requester")

        category = self.request.query_params.get("category")
        state = self.request.query_params.get("state")
        city = self.request.query_params.get("city")
        search = self.request.query_params.get("search")

        if category:
            queryset = queryset.filter(category=category)

        if state:
            queryset = queryset.filter(state__icontains=state)

        if city:
            queryset = queryset.filter(city__icontains=city)

        if search:
            queryset = queryset.filter(title__icontains=search) | queryset.filter(
                reason__icontains=search
            )

        return queryset


class PublicVerifiedHelpRequestDetailAPIView(generics.RetrieveAPIView):
    """
    Public can see detail of verified help request.
    """

    serializer_class = HelpRequestDetailSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return HelpRequest.objects.filter(
            verification_status=HelpRequest.VerificationStatus.VERIFIED,
            is_public=True,
            is_blocked=False,
        ).prefetch_related("documents").select_related("requester", "verified_by")


class PendingHelpRequestListAPIView(generics.ListAPIView):
    """
    SuperAdmin sees pending help requests.
    """

    serializer_class = HelpRequestListSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        return HelpRequest.objects.filter(
            verification_status=HelpRequest.VerificationStatus.PENDING
        ).select_related("requester")


class SuperAdminHelpRequestDetailAPIView(generics.RetrieveAPIView):
    """
    SuperAdmin sees any help request detail.
    """

    serializer_class = HelpRequestDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    queryset = HelpRequest.objects.prefetch_related("documents").select_related(
        "requester",
        "verified_by",
    )


class VerifyHelpRequestAPIView(APIView):
    """
    SuperAdmin verifies help request and makes it public.
    """

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        serializer = HelpRequestApprovalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        help_request = generics.get_object_or_404(HelpRequest, pk=pk)

        if help_request.verification_status == HelpRequest.VerificationStatus.VERIFIED:
            return Response(
                {"message": "This help request is already verified."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        help_request.verification_status = HelpRequest.VerificationStatus.VERIFIED
        help_request.is_public = True
        help_request.is_blocked = False
        help_request.verified_by = request.user
        help_request.verified_at = timezone.now()
        help_request.rejection_reason = ""
        help_request.save(
            update_fields=[
                "verification_status",
                "is_public",
                "is_blocked",
                "verified_by",
                "verified_at",
                "rejection_reason",
                "updated_at",
            ]
        )

        return Response(
            {
                "message": "Help request verified successfully.",
                "help_request": HelpRequestDetailSerializer(help_request).data,
            },
            status=status.HTTP_200_OK,
        )


class RejectHelpRequestAPIView(APIView):
    """
    SuperAdmin rejects help request.
    """

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        serializer = HelpRequestRejectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        help_request = generics.get_object_or_404(HelpRequest, pk=pk)

        if help_request.verification_status == HelpRequest.VerificationStatus.REJECTED:
            return Response(
                {"message": "This help request is already rejected."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        help_request.verification_status = HelpRequest.VerificationStatus.REJECTED
        help_request.is_public = False
        help_request.verified_by = None
        help_request.verified_at = None
        help_request.rejection_reason = serializer.validated_data["rejection_reason"]
        help_request.save(
            update_fields=[
                "verification_status",
                "is_public",
                "verified_by",
                "verified_at",
                "rejection_reason",
                "updated_at",
            ]
        )

        return Response(
            {
                "message": "Help request rejected successfully.",
                "help_request": HelpRequestDetailSerializer(help_request).data,
            },
            status=status.HTTP_200_OK,
        )


class BlockHelpRequestAPIView(APIView):
    """
    SuperAdmin blocks verified/help request from public donation.
    """

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        help_request = generics.get_object_or_404(HelpRequest, pk=pk)

        help_request.is_blocked = True
        help_request.is_public = False
        help_request.save(update_fields=["is_blocked", "is_public", "updated_at"])

        return Response(
            {"message": "Help request blocked successfully."},
            status=status.HTTP_200_OK,
        )