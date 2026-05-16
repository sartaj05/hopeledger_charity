from django.db.models import Sum
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsSuperAdmin

from .models import Donation, PublicLedgerEntry
from .serializers import (
    DonationCreateSerializer,
    DonationDetailSerializer,
    DonationListSerializer,
    PublicLedgerEntrySerializer,
)


class DonationCreateAPIView(generics.CreateAPIView):
    """
    Mock donation create API.
    Real payment gateway will come later.
    Supports:
    - Help request donation
    - Charity donation
    - Public campaign donation
    """

    serializer_class = DonationCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        donation = serializer.save()

        return Response(
            {
                "message": "Donation completed successfully.",
                "note": "This is mock payment for development. Razorpay integration will come later.",
                "donation": DonationDetailSerializer(donation).data,
            },
            status=status.HTTP_201_CREATED,
        )


class MyDonationHistoryAPIView(generics.ListAPIView):
    """
    Logged-in user sees own donation history.
    """

    serializer_class = DonationListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Donation.objects.filter(
            donor=self.request.user,
        ).select_related(
            "donor",
            "help_request",
            "charity",
            "campaign",
            "campaign__charity",
        )


class MyDonationDetailAPIView(generics.RetrieveAPIView):
    """
    Logged-in user sees own donation detail.
    """

    serializer_class = DonationDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Donation.objects.filter(
            donor=self.request.user,
        ).select_related(
            "donor",
            "help_request",
            "charity",
            "campaign",
            "campaign__charity",
        )


class PublicLedgerListAPIView(generics.ListAPIView):
    """
    Public read-only donation transparency ledger.
    """

    serializer_class = PublicLedgerEntrySerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = PublicLedgerEntry.objects.filter(
            is_public=True,
            donation__status=Donation.DonationStatus.SUCCESS,
        ).select_related("donation")

        donation_type = self.request.query_params.get("donation_type")
        search = self.request.query_params.get("search")

        if donation_type:
            queryset = queryset.filter(donation_type=donation_type)

        if search:
            queryset = queryset.filter(
                transaction_id__icontains=search
            ) | queryset.filter(
                receiver_display_name__icontains=search
            )

        return queryset


class PublicLedgerDetailAPIView(generics.RetrieveAPIView):
    """
    Public can trace donation by transaction id.
    """

    serializer_class = PublicLedgerEntrySerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "transaction_id"

    def get_queryset(self):
        return PublicLedgerEntry.objects.filter(
            is_public=True,
            donation__status=Donation.DonationStatus.SUCCESS,
        ).select_related("donation")


class SuperAdminDonationListAPIView(generics.ListAPIView):
    """
    Custom SuperAdmin dashboard donation list.
    Not Django admin.
    """

    serializer_class = DonationListSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        queryset = Donation.objects.select_related(
            "donor",
            "help_request",
            "charity",
            "campaign",
            "campaign__charity",
        )

        status_filter = self.request.query_params.get("status")
        donation_type = self.request.query_params.get("donation_type")

        if status_filter:
            queryset = queryset.filter(status=status_filter)

        if donation_type:
            queryset = queryset.filter(donation_type=donation_type)

        return queryset


class SuperAdminDonationSummaryAPIView(APIView):
    """
    Donation summary for custom SuperAdmin dashboard.
    """

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        all_success = Donation.objects.filter(status=Donation.DonationStatus.SUCCESS)

        total_amount = all_success.aggregate(total=Sum("amount"))["total"] or 0

        help_request_total = all_success.filter(
            donation_type=Donation.DonationType.HELP_REQUEST
        ).aggregate(total=Sum("amount"))["total"] or 0

        charity_total = all_success.filter(
            donation_type=Donation.DonationType.CHARITY
        ).aggregate(total=Sum("amount"))["total"] or 0

        campaign_total = all_success.filter(
            donation_type=Donation.DonationType.CAMPAIGN
        ).aggregate(total=Sum("amount"))["total"] or 0

        return Response(
            {
                "total_donations": all_success.count(),
                "total_amount": total_amount,
                "total_help_request_donations": help_request_total,
                "total_charity_donations": charity_total,
                "total_campaign_donations": campaign_total,
            },
            status=status.HTTP_200_OK,
        )