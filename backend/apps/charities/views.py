import csv
import mimetypes

from django.conf import settings
from django.db.models import Count, Q, Sum
from django.http import FileResponse
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import escape

from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, permissions, serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.accounts.models import User
from apps.common.permissions import (
    IsCharityUser,
    IsAdminStepUp,
    IsNormalUser,
    IsSuperAdmin,
    IsVerificationOfficerOrSuperAdmin,
)
from apps.notifications.models import Notification
from apps.notifications.services import create_notification, notify_superadmins
from apps.donations.models import Donation

from .models import (
    CampaignContentReport,
    CampaignFAQ,
    CampaignQuestion,
    CharityCampaign,
    CampaignImpactAttachment,
    CampaignImpactUpdate,
    CampaignUpdateSubscription,
    CharityOrganization,
    CharityPayoutAccountChangeRequest,
    CharityBankAccountVerification,
    CharityFinancialStatement,
    CharityVerificationDocument,
    MediaTakedownRequest,
    SavedCharity,
)
from .serializers import (
    CharityApprovalSerializer,
    CharityCampaignSerializer,
    CampaignContentReportCreateSerializer,
    CampaignContentReportSerializer,
    CampaignFAQSerializer,
    CampaignQuestionCreateSerializer,
    CampaignQuestionModerationSerializer,
    CampaignQuestionSerializer,
    PublicCampaignFAQSerializer,
    PublicCampaignQuestionSerializer,
    CampaignImpactAttachmentSerializer,
    CampaignImpactAttachmentUploadSerializer,
    CampaignImpactUpdateSerializer,
    CampaignUpdateSubscriptionSerializer,
    MediaTakedownRequestCreateSerializer,
    MediaTakedownRequestSerializer,
    CharityDashboardSerializer,
    CharityOrganizationCreateSerializer,
    CharityOrganizationDetailSerializer,
    CharityOrganizationListSerializer,
    CharityOrganizationPublicSerializer,
    CharityFinancialStatementSerializer,
    CharityFCRAControlSerializer,
    CharityPaymentOnboardingSerializer,
    CharityPayoutAccountChangeReviewSerializer,
    CharityPayoutAccountChangeSerializer,
    CharityBankAccountVerificationReviewSerializer,
    CharityBankAccountVerificationSerializer,
    SavedCharitySerializer,
    CharityVerificationDocumentReviewSerializer,
    CharityVerificationDocumentSerializer,
    CharityRejectionSerializer,
)
from .kyc import KYC_DOCUMENTS, build_charity_kyc_status, build_kyc_alert_report
from datetime import date, timedelta


def get_user_charity_profile(user):
    try:
        return user.charity_profile
    except CharityOrganization.DoesNotExist:
        return None


class CharityPayoutAccountChangeListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CharityPayoutAccountChangeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = CharityPayoutAccountChangeRequest.objects.select_related(
            "charity", "requested_by", "reviewed_by"
        )
        if self.request.user.role == User.UserRole.CHARITY:
            return queryset.filter(charity__user=self.request.user)
        if self.request.user.role in {
            User.UserRole.SUPERADMIN,
            User.UserRole.VERIFICATION_OFFICER,
        }:
            return queryset
        return queryset.none()

    def perform_create(self, serializer):
        if self.request.user.role != User.UserRole.CHARITY:
            raise serializers.ValidationError("Only charity users can request a payout account change.")
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            raise serializers.ValidationError("A charity profile is required.")
        if (
            charity.payout_change_cooldown_until
            and charity.payout_change_cooldown_until > timezone.now()
        ):
            raise serializers.ValidationError(
                "A payout-account change cooldown is active; try again after it expires."
            )
        if CharityPayoutAccountChangeRequest.objects.filter(
            charity=charity,
            status=CharityPayoutAccountChangeRequest.Status.PENDING,
        ).exists():
            raise serializers.ValidationError("A payout account change is already pending review.")
        serializer.save(charity=charity, requested_by=self.request.user)


class CharityPayoutAccountChangeReviewAPIView(APIView):
    def get_permissions(self):
        return [
            permissions.IsAuthenticated(),
            IsVerificationOfficerOrSuperAdmin(),
            IsAdminStepUp(),
        ]

    def post(self, request, pk):
        change_request = generics.get_object_or_404(
            CharityPayoutAccountChangeRequest.objects.select_related("charity", "requested_by"),
            pk=pk,
        )
        if change_request.status != CharityPayoutAccountChangeRequest.Status.PENDING:
            return Response(
                {"detail": "This payout account change has already been reviewed."},
                status=status.HTTP_409_CONFLICT,
            )
        if change_request.requested_by_id == request.user.id:
            return Response(
                {"detail": "The requester cannot approve their own payout account change."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = CharityPayoutAccountChangeReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decision = serializer.validated_data["status"]
        now = timezone.now()
        change_request.status = decision
        change_request.reviewed_by = request.user
        change_request.reviewed_at = now
        change_request.review_note = serializer.validated_data["review_note"]
        change_request.save(
            update_fields=["status", "reviewed_by", "reviewed_at", "review_note", "updated_at"]
        )
        if decision == CharityPayoutAccountChangeRequest.Status.APPROVED:
            charity = change_request.charity
            charity.payment_merchant_account_id = change_request.proposed_merchant_account_id
            charity.payment_onboarding_status = CharityOrganization.PaymentOnboardingStatus.PENDING
            cooldown_hours = max(0, int(getattr(settings, "PAYOUT_CHANGE_COOLDOWN_HOURS", 24)))
            charity.payout_change_cooldown_until = now + timedelta(hours=cooldown_hours)
            charity.save(
                update_fields=[
                    "payment_merchant_account_id",
                    "payment_onboarding_status",
                    "payout_change_cooldown_until",
                    "updated_at",
                ]
            )
        create_audit_log(
            request=request,
            target=change_request,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_UPDATED,
            severity=AuditLog.Severity.HIGH,
            message=f"Payout account change {decision.lower()} for {change_request.charity.organization_name}.",
            metadata={
                "change_request_id": change_request.id,
                "charity_id": change_request.charity_id,
                "status": decision,
                "dual_control": True,
            },
        )
        return Response(
            CharityPayoutAccountChangeSerializer(change_request).data,
            status=status.HTTP_200_OK,
        )


class CharityBankAccountVerificationListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CharityBankAccountVerificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = CharityBankAccountVerification.objects.select_related(
            "charity", "requested_by", "reviewed_by"
        )
        if self.request.user.role == User.UserRole.CHARITY:
            return queryset.filter(charity__user=self.request.user)
        if self.request.user.role in {
            User.UserRole.SUPERADMIN,
            User.UserRole.VERIFICATION_OFFICER,
        }:
            return queryset
        return queryset.none()

    def perform_create(self, serializer):
        if self.request.user.role != User.UserRole.CHARITY:
            raise serializers.ValidationError(
                "Only charity users can submit a bank-account verification."
            )
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            raise serializers.ValidationError("A charity profile is required.")
        if CharityBankAccountVerification.objects.filter(
            charity=charity,
            status=CharityBankAccountVerification.Status.PENDING,
        ).exists():
            raise serializers.ValidationError(
                "A bank-account verification is already pending review."
            )
        verification = serializer.save(
            charity=charity,
            requested_by=self.request.user,
            status=CharityBankAccountVerification.Status.PENDING,
        )
        charity.bank_account_verification_status = (
            CharityOrganization.BankAccountVerificationStatus.PENDING
        )
        charity.bank_account_verified_at = None
        charity.save(
            update_fields=[
                "bank_account_verification_status",
                "bank_account_verified_at",
                "updated_at",
            ]
        )
        create_audit_log(
            request=self.request,
            actor=self.request.user,
            target=verification,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_UPDATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Charity {charity.organization_name} submitted bank-account verification.",
            metadata={"event": "BANK_ACCOUNT_VERIFICATION_SUBMITTED", "charity_id": charity.id},
        )


class CharityBankAccountVerificationReviewAPIView(APIView):
    def get_permissions(self):
        return [
            permissions.IsAuthenticated(),
            IsVerificationOfficerOrSuperAdmin(),
            IsAdminStepUp(),
        ]

    def post(self, request, pk):
        verification = generics.get_object_or_404(
            CharityBankAccountVerification.objects.select_related("charity"),
            pk=pk,
        )
        if verification.status != CharityBankAccountVerification.Status.PENDING:
            return Response(
                {"detail": "This bank-account verification has already been reviewed."},
                status=status.HTTP_409_CONFLICT,
            )
        serializer = CharityBankAccountVerificationReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decision = serializer.validated_data["status"]
        now = timezone.now()
        verification.status = decision
        verification.reviewed_by = request.user
        verification.reviewed_at = now
        verification.failure_reason = serializer.validated_data["failure_reason"]
        verification.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "failure_reason",
                "updated_at",
            ]
        )
        charity = verification.charity
        if decision == CharityBankAccountVerification.Status.VERIFIED:
            charity.bank_account_verification_status = (
                CharityOrganization.BankAccountVerificationStatus.VERIFIED
            )
            charity.bank_account_verified_at = now
        else:
            charity.bank_account_verification_status = (
                CharityOrganization.BankAccountVerificationStatus.FAILED
            )
            charity.bank_account_verified_at = None
        charity.save(
            update_fields=[
                "bank_account_verification_status",
                "bank_account_verified_at",
                "updated_at",
            ]
        )
        create_audit_log(
            request=request,
            actor=request.user,
            target=verification,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_UPDATED,
            severity=AuditLog.Severity.HIGH,
            message=f"Bank-account verification {decision.lower()} for {charity.organization_name}.",
            metadata={
                "event": "BANK_ACCOUNT_VERIFICATION_REVIEWED",
                "charity_id": charity.id,
                "verification_id": verification.id,
                "status": decision,
            },
        )
        return Response(
            CharityBankAccountVerificationSerializer(verification).data,
            status=status.HTTP_200_OK,
        )


def build_charity_impact_dashboard(charity):
    successful_donations = Donation.objects.filter(
        status=Donation.DonationStatus.SUCCESS,
    ).filter(Q(charity=charity) | Q(campaign__charity=charity))
    donation_totals = successful_donations.aggregate(
        amount=Sum("amount"),
        count=Count("id"),
    )

    campaign_rows = []
    reported_spend = 0
    published_updates = 0
    milestones_completed = 0
    for campaign in charity.campaigns.all().order_by("-created_at"):
        campaign_donations = Donation.objects.filter(
            campaign=campaign,
            status=Donation.DonationStatus.SUCCESS,
        )
        updates = campaign.impact_updates.filter(is_published=True)
        spend = updates.aggregate(total=Sum("amount_spent"))["total"] or 0
        update_count = updates.count()
        completed_milestones = updates.filter(milestone_percent__gte=100).count()
        reported_spend += spend
        published_updates += update_count
        milestones_completed += completed_milestones
        goal = campaign.goal_amount or 0
        collected = campaign.collected_amount or 0
        campaign_rows.append(
            {
                "id": campaign.id,
                "title": campaign.title,
                "status": campaign.status,
                "goal_amount": str(goal),
                "collected_amount": str(collected),
                "progress_percentage": round(float(collected / goal * 100), 2)
                if goal
                else 0,
                "successful_donations": campaign_donations.count(),
                "unique_donors": campaign_donations.values("donor_id").distinct().count(),
                "published_updates": update_count,
                "milestones_completed": completed_milestones,
                "reported_spend": str(spend),
            }
        )

    attachments = CampaignImpactAttachment.objects.filter(
        impact_update__campaign__charity=charity,
        impact_update__is_published=True,
    )
    return {
        "successful_donations": donation_totals["count"] or 0,
        "unique_donors": successful_donations.values("donor_id").distinct().count(),
        "total_received_amount": str(donation_totals["amount"] or 0),
        "reported_spend": str(reported_spend),
        "published_updates": published_updates,
        "milestones_completed": milestones_completed,
        "public_photos": attachments.filter(
            attachment_type=CampaignImpactAttachment.AttachmentType.PHOTO,
            is_public=True,
            consent_status=CampaignImpactAttachment.ConsentStatus.CONFIRMED,
        ).count(),
        "expense_proofs": attachments.filter(
            attachment_type=CampaignImpactAttachment.AttachmentType.EXPENSE_PROOF,
        ).count(),
        "campaigns": campaign_rows,
    }


class CharityOrganizationCreateAPIView(generics.CreateAPIView):
    serializer_class = CharityOrganizationCreateSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def perform_create(self, serializer):
        charity = serializer.save(user=self.request.user)

        create_audit_log(
            request=self.request,
            target=charity,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Charity profile '{charity.organization_name}' was created.",
            metadata={
                "charity_id": charity.id,
                "user_id": charity.user_id,
                "organization_name": charity.organization_name,
            },
        )

        notify_superadmins(
            notification_type=Notification.NotificationType.GENERAL,
            title="New charity profile submitted",
            message=f"{charity.organization_name} submitted an organization profile for approval.",
            target=charity,
            target_url="/superadmin/charities",
            metadata={
                "charity_id": charity.id,
                "organization_name": charity.organization_name,
                "user_id": charity.user_id,
            },
        )


class CharityOrganizationListAPIView(generics.ListAPIView):
    serializer_class = CharityOrganizationListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = CharityOrganization.objects.filter(
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            is_blocked=False,
        ).select_related("user")

        search = (self.request.query_params.get("search") or self.request.query_params.get("q") or "").strip()
        state = self.request.query_params.get("state", "").strip()
        ordering = self.request.query_params.get("ordering", "newest").strip().lower()

        if search:
            queryset = queryset.filter(
                Q(organization_name__icontains=search)
                | Q(mission__icontains=search)
                | Q(city__icontains=search)
                | Q(state__icontains=search)
                | Q(registration_number__icontains=search)
            )
        if state:
            queryset = queryset.filter(state__iexact=state)

        ordering_map = {
            "newest": "-created_at",
            "oldest": "created_at",
            "name": "organization_name",
            "received": "-total_received_amount",
        }
        return queryset.order_by(ordering_map.get(ordering, "-created_at"))

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        items = response.data.get("results", response.data) if isinstance(response.data, dict) else response.data
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CHARITY_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="CharityOrganization",
            target_display="Approved charity list",
            message="Approved charity list was viewed.",
            metadata={"result_count": len(items) if isinstance(items, list) else 0},
        )
        return response


class CharityOrganizationDetailAPIView(generics.RetrieveAPIView):
    serializer_class = CharityOrganizationPublicSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return CharityOrganization.objects.filter(
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            is_blocked=False,
        ).select_related("user", "approved_by")

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        charity = self.get_object()
        create_audit_log(
            request=request,
            target=charity,
            action_type=AuditLog.ActionType.CHARITY_DETAIL_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Charity profile '{charity.organization_name}' was viewed.",
            metadata={"charity_id": charity.id, "public_view": True},
        )
        return response


class PublicCharityImpactReportExportAPIView(APIView):
    """Export aggregate public impact evidence without donor or private files."""

    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        charity = generics.get_object_or_404(
            CharityOrganization.objects.prefetch_related("campaigns"),
            pk=pk,
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            is_blocked=False,
        )
        successful_donations = Donation.objects.filter(
            status=Donation.DonationStatus.SUCCESS,
        ).filter(Q(charity=charity) | Q(campaign__charity=charity))
        totals = successful_donations.aggregate(
            amount=Sum("amount"),
            count=Count("id"),
        )
        public_updates = CampaignImpactUpdate.objects.filter(
            campaign__charity=charity,
            campaign__status__in=[
                CharityCampaign.CampaignStatus.ACTIVE,
                CharityCampaign.CampaignStatus.COMPLETED,
            ],
            campaign__is_public=True,
            is_published=True,
        ).select_related("campaign").prefetch_related("attachments")
        reported_spend = public_updates.aggregate(total=Sum("amount_spent"))["total"] or 0
        public_photos = CampaignImpactAttachment.objects.filter(
            impact_update__in=public_updates,
            attachment_type=CampaignImpactAttachment.AttachmentType.PHOTO,
            is_public=True,
            consent_status=CampaignImpactAttachment.ConsentStatus.CONFIRMED,
        ).count()

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="charity-impact-{charity.id}.csv"'
        )
        writer = csv.writer(response)
        writer.writerow(
            [
                "record_type",
                "charity_id",
                "charity_name",
                "campaign_id",
                "campaign_title",
                "metric",
                "value",
                "amount",
                "milestone_percent",
                "published_at",
            ]
        )
        summary = (
            ("successful_donations", totals["count"] or 0, "", ""),
            (
                "unique_donors",
                successful_donations.values("donor_id").distinct().count(),
                "",
                "",
            ),
            ("total_received_amount", "", str(totals["amount"] or 0), ""),
            ("reported_public_update_spend", "", str(reported_spend), ""),
            ("public_consented_photos", public_photos, "", ""),
        )
        for metric, value, amount, published_at in summary:
            writer.writerow(
                [
                    "SUMMARY",
                    charity.id,
                    charity.organization_name,
                    "",
                    "",
                    metric,
                    value,
                    amount,
                    "",
                    published_at,
                ]
            )

        for campaign in charity.campaigns.filter(
            status__in=[
                CharityCampaign.CampaignStatus.ACTIVE,
                CharityCampaign.CampaignStatus.COMPLETED,
            ],
            is_public=True,
        ).order_by("id"):
            campaign_donations = successful_donations.filter(campaign=campaign)
            writer.writerow(
                [
                    "CAMPAIGN",
                    charity.id,
                    charity.organization_name,
                    campaign.id,
                    campaign.title,
                    "successful_donations",
                    campaign_donations.count(),
                    "",
                    "",
                    "",
                ]
            )
            for update in public_updates.filter(campaign=campaign).order_by(
                "published_at", "id"
            ):
                photo_count = sum(
                    attachment.attachment_type
                    == CampaignImpactAttachment.AttachmentType.PHOTO
                    and attachment.is_public
                    and attachment.consent_status
                    == CampaignImpactAttachment.ConsentStatus.CONFIRMED
                    for attachment in update.attachments.all()
                )
                writer.writerow(
                    [
                        "IMPACT_UPDATE",
                        charity.id,
                        charity.organization_name,
                        campaign.id,
                        campaign.title,
                        f"{update.title} (public_photos={photo_count})",
                        update.milestone_label,
                        str(update.amount_spent or ""),
                        update.milestone_percent,
                        update.published_at.isoformat() if update.published_at else "",
                    ]
                )
        return response


class SavedCharityListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = SavedCharitySerializer
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]

    def get_queryset(self):
        return SavedCharity.objects.filter(
            user=self.request.user,
            charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            charity__is_verified=True,
            charity__is_blocked=False,
        ).select_related("charity")


class SavedCharityDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = SavedCharitySerializer
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]
    lookup_field = "charity_id"
    lookup_url_kwarg = "charity_id"

    def get_queryset(self):
        return SavedCharity.objects.filter(user=self.request.user).select_related(
            "charity"
        )


@extend_schema_view(
    get=extend_schema(operation_id="public_charity_financial_statements_list")
)
class PublicCharityFinancialStatementListAPIView(generics.ListAPIView):
    serializer_class = CharityFinancialStatementSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return CharityFinancialStatement.objects.filter(
            charity_id=self.kwargs["charity_id"],
            charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            charity__is_verified=True,
            charity__is_blocked=False,
            is_published=True,
        ).select_related("charity")


@extend_schema_view(
    get=extend_schema(operation_id="charity_financial_statements_list")
)
class CharityFinancialStatementListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CharityFinancialStatementSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_queryset(self):
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            return CharityFinancialStatement.objects.none()
        return CharityFinancialStatement.objects.filter(charity=charity).select_related(
            "charity"
        )

    def perform_create(self, serializer):
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            raise ValidationError({"message": "Register a charity profile first."})
        serializer.save(charity=charity)


class CharityFinancialStatementDetailAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = CharityFinancialStatementSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_queryset(self):
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            return CharityFinancialStatement.objects.none()
        return CharityFinancialStatement.objects.filter(charity=charity).select_related(
            "charity"
        )


class CharityFinancialStatementPublishAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def post(self, request, pk):
        charity = get_user_charity_profile(request.user)
        statement = generics.get_object_or_404(
            CharityFinancialStatement,
            pk=pk,
            charity=charity,
        )
        if not statement.is_published:
            statement.is_published = True
            statement.published_at = timezone.now()
            statement.save(update_fields=["is_published", "published_at", "updated_at"])
            create_audit_log(
                request=request,
                target=statement,
                action_type=AuditLog.ActionType.OTHER,
                severity=AuditLog.Severity.MEDIUM,
                message=f"Financial statement #{statement.id} was published.",
                metadata={
                    "statement_id": statement.id,
                    "charity_id": statement.charity_id,
                    "financial_year": statement.financial_year,
                },
            )
        return Response(
            CharityFinancialStatementSerializer(statement).data,
            status=status.HTTP_200_OK,
        )


class CampaignUpdateSubscriptionListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CampaignUpdateSubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]

    def get_queryset(self):
        return CampaignUpdateSubscription.objects.filter(
            user=self.request.user,
        ).select_related("campaign", "campaign__charity")


class CampaignUpdateSubscriptionDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]

    def get_subscription(self, request, campaign_id):
        return CampaignUpdateSubscription.objects.filter(
            user=request.user,
            campaign_id=campaign_id,
        ).select_related("campaign", "campaign__charity").first()

    def get(self, request, campaign_id):
        subscription = self.get_subscription(request, campaign_id)
        if not subscription:
            return Response(
                {
                    "campaign_id": campaign_id,
                    "subscribed": False,
                    "notify_push": True,
                },
                status=status.HTTP_200_OK,
            )
        return Response(
            CampaignUpdateSubscriptionSerializer(subscription).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request, campaign_id):
        payload = request.data.copy()
        payload["campaign_id"] = campaign_id
        serializer = CampaignUpdateSubscriptionSerializer(
            data=payload,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        subscription = serializer.save()
        return Response(
            CampaignUpdateSubscriptionSerializer(subscription).data,
            status=status.HTTP_201_CREATED,
        )

    def patch(self, request, campaign_id):
        subscription = self.get_subscription(request, campaign_id)
        if not subscription:
            return self.post(request, campaign_id)
        serializer = CampaignUpdateSubscriptionSerializer(
            subscription,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        return Response(
            CampaignUpdateSubscriptionSerializer(serializer.save()).data,
            status=status.HTTP_200_OK,
        )

    def delete(self, request, campaign_id):
        subscription = self.get_subscription(request, campaign_id)
        if subscription:
            subscription.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CharityCertificateDownloadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        charity = generics.get_object_or_404(CharityOrganization, pk=pk)
        is_owner = charity.user_id == request.user.id
        is_reviewer = getattr(request.user, "role", None) in {
            "SUPERADMIN",
            "VERIFICATION_OFFICER",
        }

        if not is_owner and not is_reviewer:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("You do not have permission to download this certificate.")

        if not charity.certificate_document:
            raise NotFound("Charity certificate has not been uploaded.")

        create_audit_log(
            request=request,
            target=charity,
            action_type=AuditLog.ActionType.CHARITY_DETAIL_VIEWED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Charity certificate for '{charity.organization_name}' was downloaded.",
            metadata={"charity_id": charity.id, "certificate_download": True},
        )

        filename = charity.certificate_document.name.rsplit("/", 1)[-1]
        content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        return FileResponse(
            charity.certificate_document.open("rb"),
            as_attachment=True,
            filename=filename,
            content_type=content_type,
        )


class CharityVerificationDocumentListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CharityVerificationDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = CharityVerificationDocument.objects.select_related("charity", "uploaded_by", "reviewed_by")
        if getattr(self.request.user, "role", None) in {"SUPERADMIN", "VERIFICATION_OFFICER"}:
            return queryset
        return queryset.filter(charity__user=self.request.user)

    def perform_create(self, serializer):
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            raise NotFound("Create a charity profile before uploading documents.")
        document = serializer.save(charity=charity, uploaded_by=self.request.user)
        create_audit_log(
            request=self.request,
            target=document,
            action_type=AuditLog.ActionType.DOCUMENT_UPLOADED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Charity verification document '{document.title}' was uploaded.",
            metadata={"charity_id": charity.id, "document_id": document.id},
        )


class CharityVerificationDocumentDownloadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        document = generics.get_object_or_404(
            CharityVerificationDocument.objects.select_related("charity"), pk=pk
        )
        allowed = document.charity.user_id == request.user.id or getattr(request.user, "role", None) in {"SUPERADMIN", "VERIFICATION_OFFICER"}
        if not allowed:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You do not have permission to download this document.")
        filename = document.file.name.rsplit("/", 1)[-1]
        create_audit_log(
            request=request,
            target=document,
            action_type=AuditLog.ActionType.DOCUMENT_LIST_VIEWED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Charity verification document {document.id} was downloaded.",
            metadata={"charity_id": document.charity_id, "document_id": document.id},
        )
        return FileResponse(document.file.open("rb"), as_attachment=True, filename=filename, content_type=mimetypes.guess_type(filename)[0] or "application/octet-stream")


class CharityVerificationDocumentReviewAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def post(self, request, pk):
        document = generics.get_object_or_404(CharityVerificationDocument, pk=pk)
        serializer = CharityVerificationDocumentReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document.review_status = serializer.validated_data["review_status"]
        document.rejection_reason = serializer.validated_data.get("rejection_reason", "")
        document.reviewed_by = request.user
        document.reviewed_at = timezone.now()
        document.save(update_fields=["review_status", "rejection_reason", "reviewed_by", "reviewed_at", "updated_at"])
        create_audit_log(
            request=request,
            target=document,
            action_type=AuditLog.ActionType.DOCUMENT_VERIFIED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Charity verification document '{document.title}' was reviewed.",
            metadata={"review_status": document.review_status, "charity_id": document.charity_id},
        )
        return Response(CharityVerificationDocumentSerializer(document, context={"request": request}).data)


class MyCharityProfileAPIView(generics.RetrieveUpdateAPIView):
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

    def perform_update(self, serializer):
        charity = serializer.save()

        create_audit_log(
            request=self.request,
            target=charity,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_UPDATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Charity profile '{charity.organization_name}' was updated.",
            metadata={
                "charity_id": charity.id,
                "user_id": charity.user_id,
                "organization_name": charity.organization_name,
            },
        )

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        charity = self.get_object()
        create_audit_log(
            request=request,
            target=charity,
            action_type=AuditLog.ActionType.CHARITY_DETAIL_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Charity owner viewed profile '{charity.organization_name}'.",
            metadata={"charity_id": charity.id, "owner_view": True},
        )
        return response


class PendingCharityListAPIView(generics.ListAPIView):
    serializer_class = CharityOrganizationListSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get_queryset(self):
        return CharityOrganization.objects.filter(
            verification_status=CharityOrganization.VerificationStatus.PENDING
        ).select_related("user")

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CHARITY_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="CharityOrganization",
            target_display="Pending charity list",
            message="Pending charity list was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data)},
        )
        return response


class SuperAdminCharityDetailAPIView(generics.RetrieveAPIView):
    serializer_class = CharityOrganizationDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    queryset = CharityOrganization.objects.select_related("user", "approved_by").all()

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        charity = self.get_object()
        create_audit_log(
            request=request,
            target=charity,
            action_type=AuditLog.ActionType.CHARITY_DETAIL_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"SuperAdmin viewed charity profile '{charity.organization_name}'.",
            metadata={"charity_id": charity.id, "admin_view": True},
        )
        return response


class CharityPaymentOnboardingAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def post(self, request, pk):
        charity = generics.get_object_or_404(CharityOrganization, pk=pk)
        serializer = CharityPaymentOnboardingSerializer(
            data=request.data,
            context={"charity": charity},
        )
        serializer.is_valid(raise_exception=True)

        charity.payment_onboarding_status = serializer.validated_data[
            "payment_onboarding_status"
        ]
        charity.payment_merchant_account_id = serializer.validated_data[
            "payment_merchant_account_id"
        ]
        charity.save(
            update_fields=[
                "payment_onboarding_status",
                "payment_merchant_account_id",
                "updated_at",
            ]
        )
        create_audit_log(
            request=request,
            target=charity,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_UPDATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Payment onboarding was updated for '{charity.organization_name}'.",
            metadata={
                "charity_id": charity.id,
                "payment_onboarding_status": charity.payment_onboarding_status,
                "merchant_account_configured": bool(charity.payment_merchant_account_id),
            },
        )
        return Response(
            CharityOrganizationDetailSerializer(
                charity,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )


class CharityFCRAControlAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def post(self, request, pk):
        charity = generics.get_object_or_404(CharityOrganization, pk=pk)
        serializer = CharityFCRAControlSerializer(
            data=request.data,
            context={"charity": charity},
        )
        serializer.is_valid(raise_exception=True)
        charity.fcra_status = serializer.validated_data["fcra_status"]
        charity.fcra_registration_number = serializer.validated_data[
            "fcra_registration_number"
        ]
        charity.fcra_prior_permission_reference = serializer.validated_data[
            "fcra_prior_permission_reference"
        ]
        charity.accepts_foreign_donations = serializer.validated_data[
            "accepts_foreign_donations"
        ]
        charity.save(
            update_fields=[
                "fcra_status",
                "fcra_registration_number",
                "fcra_prior_permission_reference",
                "accepts_foreign_donations",
                "updated_at",
            ]
        )
        create_audit_log(
            request=request,
            target=charity,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_UPDATED,
            severity=AuditLog.Severity.HIGH,
            message=f"FCRA controls were updated for '{charity.organization_name}'.",
            metadata={
                "charity_id": charity.id,
                "fcra_status": charity.fcra_status,
                "accepts_foreign_donations": charity.accepts_foreign_donations,
                "has_registration_number": bool(charity.fcra_registration_number),
                "has_prior_permission_reference": bool(
                    charity.fcra_prior_permission_reference
                ),
            },
        )
        return Response(
            CharityOrganizationDetailSerializer(
                charity,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )


class ApproveCharityAPIView(APIView):
    permission_classes = [IsAdminStepUp]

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
                "updated_at",
            ]
        )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_APPROVED,
            severity=AuditLog.Severity.MEDIUM,
            target=charity,
            message=f"Charity profile '{charity.organization_name}' was approved.",
            metadata={
                "charity_id": charity.id,
                "user_id": charity.user_id,
                "verification_status": charity.verification_status,
            },
        )

        create_notification(
            recipient=charity.user,
            notification_type=Notification.NotificationType.CHARITY_PROFILE_APPROVED,
            title="Charity profile approved",
            message=f"Your charity profile '{charity.organization_name}' has been approved.",
            target=charity,
            target_url="/charity/dashboard",
            metadata={
                "charity_id": charity.id,
                "organization_name": charity.organization_name,
            },
        )

        return Response(
            {
                "message": "Charity approved successfully.",
                "charity": CharityOrganizationDetailSerializer(charity).data,
            },
            status=status.HTTP_200_OK,
        )


class RejectCharityAPIView(APIView):
    permission_classes = [IsAdminStepUp]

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
        charity.is_blocked = True
        charity.approved_by = None
        charity.approved_at = None
        charity.rejection_reason = serializer.validated_data["rejection_reason"]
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

        charity.user.is_verified = False
        charity.user.is_active = False
        charity.user.is_blocked = True
        charity.user.save(
            update_fields=[
                "is_verified",
                "is_active",
                "is_blocked",
                "updated_at",
            ]
        )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_REJECTED,
            severity=AuditLog.Severity.HIGH,
            target=charity,
            message=f"Charity profile '{charity.organization_name}' was rejected.",
            metadata={
                "charity_id": charity.id,
                "user_id": charity.user_id,
                "verification_status": charity.verification_status,
                "rejection_reason": charity.rejection_reason,
            },
        )

        create_notification(
            recipient=charity.user,
            notification_type=Notification.NotificationType.CHARITY_PROFILE_REJECTED,
            title="Charity profile rejected",
            message=charity.rejection_reason or "Your charity profile was rejected by SuperAdmin.",
            target=charity,
            target_url="/charity/profile",
            metadata={
                "charity_id": charity.id,
                "organization_name": charity.organization_name,
                "rejection_reason": charity.rejection_reason,
            },
        )

        return Response(
            {
                "message": "Charity rejected successfully.",
                "charity": CharityOrganizationDetailSerializer(charity).data,
            },
            status=status.HTTP_200_OK,
        )


class CharityDashboardAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get(self, request):
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CHARITY_DASHBOARD_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="CharityDashboard",
            target_display="Charity dashboard",
            message="Charity dashboard was viewed.",
        )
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
                "impact_dashboard": build_charity_impact_dashboard(charity),
            },
            status=status.HTTP_200_OK,
        )


class CharityKYCAlertAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role == request.user.UserRole.CHARITY:
            charity = get_user_charity_profile(request.user)
            if not charity:
                return Response({"detail": "Charity profile is required."}, status=status.HTTP_404_NOT_FOUND)
            return Response(build_kyc_alert_report([charity]), status=status.HTTP_200_OK)
        if request.user.role in {request.user.UserRole.SUPERADMIN, request.user.UserRole.VERIFICATION_OFFICER}:
            charities = CharityOrganization.objects.filter(is_blocked=False).order_by("organization_name")
            return Response(build_kyc_alert_report(charities), status=status.HTTP_200_OK)
        return Response({"detail": "You do not have permission to view KYC expiry alerts."}, status=status.HTTP_403_FORBIDDEN)


class SuperAdminCharityKYCExpiryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def patch(self, request, pk):
        charity = generics.get_object_or_404(CharityOrganization, pk=pk)
        allowed_fields = {field for field, _label, _required in KYC_DOCUMENTS}
        updates = {}
        for field in allowed_fields:
            if field not in request.data:
                continue
            value = request.data.get(field)
            if value in {None, ""}:
                updates[field] = None
                continue
            try:
                updates[field] = date.fromisoformat(str(value))
            except ValueError:
                return Response({"detail": f"{field} must be an ISO date (YYYY-MM-DD)."}, status=status.HTTP_400_BAD_REQUEST)
        if not updates:
            return Response({"detail": "Provide at least one KYC expiry date."}, status=status.HTTP_400_BAD_REQUEST)
        for field, value in updates.items():
            setattr(charity, field, value)
        charity.save(update_fields=[*updates.keys(), "updated_at"])
        return Response(build_charity_kyc_status(charity), status=status.HTTP_200_OK)


class CharityCampaignCreateListAPIView(generics.ListCreateAPIView):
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

        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CAMPAIGN_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="CharityCampaign",
            target_display="Charity campaign list",
            message="Charity campaign list was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data)},
        )
        return response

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

        campaign = serializer.save(
            charity=charity,
            status=CharityCampaign.CampaignStatus.PENDING,
            is_public=False,
        )

        create_audit_log(
            request=self.request,
            target=campaign,
            action_type=AuditLog.ActionType.CAMPAIGN_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Campaign '{campaign.title}' was created and submitted for approval.",
            metadata={
                "campaign_id": campaign.id,
                "charity_id": charity.id,
                "user_id": self.request.user.id,
                "status": campaign.status,
            },
        )

        notify_superadmins(
            notification_type=Notification.NotificationType.GENERAL,
            title="New campaign pending approval",
            message=f"{charity.organization_name} created campaign '{campaign.title}'.",
            target=campaign,
            target_url="/superadmin/campaigns",
            metadata={
                "campaign_id": campaign.id,
                "campaign_title": campaign.title,
                "charity_id": charity.id,
                "organization_name": charity.organization_name,
            },
        )


class CharityCampaignDetailAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = CharityCampaignSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_queryset(self):
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            return CharityCampaign.objects.none()
        return CharityCampaign.objects.filter(charity=charity).select_related("charity")

    def perform_update(self, serializer):
        campaign = self.get_object()
        if campaign.status not in {
            CharityCampaign.CampaignStatus.PENDING,
            CharityCampaign.CampaignStatus.REJECTED,
        }:
            raise ValidationError(
                {"message": "Only pending or rejected campaigns can be edited."}
            )

        updated_campaign = serializer.save(
            status=CharityCampaign.CampaignStatus.PENDING,
            is_public=False,
        )
        create_audit_log(
            request=self.request,
            target=updated_campaign,
            action_type=AuditLog.ActionType.CAMPAIGN_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Charity campaign '{updated_campaign.title}' was updated and resubmitted.",
            metadata={
                "campaign_id": updated_campaign.id,
                "event": "CAMPAIGN_UPDATED",
                "status": updated_campaign.status,
            },
        )
        notify_superadmins(
            notification_type=Notification.NotificationType.GENERAL,
            title="Campaign resubmitted for review",
            message=f"Campaign '{updated_campaign.title}' was updated by its charity.",
            target=updated_campaign,
            target_url="/superadmin/campaigns",
            metadata={"campaign_id": updated_campaign.id},
        )


class CampaignFAQListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CampaignFAQSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_campaign(self):
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            raise NotFound("No charity organization profile found.")
        return generics.get_object_or_404(
            CharityCampaign.objects.select_related("charity"),
            pk=self.kwargs["campaign_id"],
            charity=charity,
        )

    def get_queryset(self):
        return CampaignFAQ.objects.filter(campaign=self.get_campaign()).select_related(
            "created_by"
        )

    def perform_create(self, serializer):
        campaign = self.get_campaign()
        faq = serializer.save(campaign=campaign, created_by=self.request.user)
        create_audit_log(
            request=self.request,
            target=faq,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Campaign FAQ {faq.id} was created.",
            metadata={"campaign_id": campaign.id, "faq_id": faq.id},
        )


class CampaignFAQDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CampaignFAQSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_queryset(self):
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            return CampaignFAQ.objects.none()
        return CampaignFAQ.objects.filter(campaign__charity=charity).select_related(
            "campaign", "created_by"
        )

    def perform_update(self, serializer):
        faq = serializer.save()
        create_audit_log(
            request=self.request,
            target=faq,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Campaign FAQ {faq.id} was updated.",
            metadata={"campaign_id": faq.campaign_id, "faq_id": faq.id},
        )


class PublicCampaignQAAAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get_campaign(self, pk):
        return generics.get_object_or_404(
            CharityCampaign.objects.select_related("charity"),
            pk=pk,
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
            charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            charity__is_verified=True,
            charity__is_blocked=False,
        )

    def get(self, request, pk):
        campaign = self.get_campaign(pk)
        faqs = CampaignFAQ.objects.filter(
            campaign=campaign,
            is_published=True,
        )
        questions = CampaignQuestion.objects.filter(
            campaign=campaign,
            status=CampaignQuestion.Status.APPROVED,
        ).select_related("asked_by")
        return Response(
            {
                "campaign_id": campaign.id,
                "faqs": PublicCampaignFAQSerializer(faqs, many=True).data,
                "questions": PublicCampaignQuestionSerializer(questions, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class CampaignQuestionCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsNormalUser]
    throttle_scope = "submission"

    def post(self, request, pk):
        campaign = generics.get_object_or_404(
            CharityCampaign.objects.select_related("charity", "charity__user"),
            pk=pk,
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
            charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            charity__is_verified=True,
            charity__is_blocked=False,
        )
        serializer = CampaignQuestionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        question = CampaignQuestion.objects.create(
            campaign=campaign,
            asked_by=request.user,
            question=serializer.validated_data["question"],
        )
        create_notification(
            recipient=campaign.charity.user,
            notification_type=Notification.NotificationType.SYSTEM_ALERT,
            title="New donor campaign question",
            message=f"A donor asked a question about your campaign '{campaign.title}'.",
            target=question,
            target_url="/charity/campaigns",
            metadata={"campaign_id": campaign.id, "question_id": question.id},
        )
        notify_superadmins(
            notification_type=Notification.NotificationType.SYSTEM_ALERT,
            title="New donor campaign question",
            message=f"A donor question is awaiting moderation for '{campaign.title}'.",
            target=question,
            target_url="/superadmin/campaign-questions",
            metadata={"campaign_id": campaign.id, "question_id": question.id},
        )
        create_audit_log(
            request=request,
            target=question,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"A donor submitted a question for campaign '{campaign.title}'.",
            metadata={"campaign_id": campaign.id, "question_id": question.id},
        )
        return Response(
            CampaignQuestionSerializer(question).data,
            status=status.HTTP_201_CREATED,
        )


def can_moderate_campaign_question(user, question):
    return (
        user.role in {
            User.UserRole.SUPERADMIN,
            User.UserRole.VERIFICATION_OFFICER,
        }
        or (
            user.role == User.UserRole.CHARITY
            and question.campaign.charity.user_id == user.id
        )
    )


class CampaignQuestionModerationListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role not in {
            User.UserRole.SUPERADMIN,
            User.UserRole.VERIFICATION_OFFICER,
            User.UserRole.CHARITY,
        }:
            return Response({"detail": "Moderation access is required."}, status=status.HTTP_403_FORBIDDEN)
        questions = CampaignQuestion.objects.select_related(
            "campaign", "campaign__charity", "asked_by", "moderated_by"
        )
        if request.user.role == User.UserRole.CHARITY:
            questions = questions.filter(campaign__charity__user=request.user)
        status_filter = request.query_params.get("status", "").strip().upper()
        if status_filter:
            valid_statuses = {value for value, _label in CampaignQuestion.Status.choices}
            if status_filter not in valid_statuses:
                raise ValidationError({"status": "Invalid campaign question status."})
            questions = questions.filter(status=status_filter)
        return Response(
            {"results": CampaignQuestionSerializer(questions[:500], many=True).data},
            status=status.HTTP_200_OK,
        )


class CampaignQuestionModerationDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        question = generics.get_object_or_404(
            CampaignQuestion.objects.select_related(
                "campaign", "campaign__charity", "asked_by"
            ),
            pk=pk,
        )
        if not can_moderate_campaign_question(request.user, question):
            return Response({"detail": "Moderation access is required."}, status=status.HTTP_403_FORBIDDEN)
        serializer = CampaignQuestionModerationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        next_status = serializer.validated_data["status"]
        question.status = next_status
        question.answer = serializer.validated_data["answer"]
        question.moderation_note = serializer.validated_data["moderation_note"]
        question.moderated_by = request.user
        question.moderated_at = timezone.now()
        question.published_at = timezone.now() if next_status == CampaignQuestion.Status.APPROVED else None
        question.save(
            update_fields=[
                "status",
                "answer",
                "moderation_note",
                "moderated_by",
                "moderated_at",
                "published_at",
                "updated_at",
            ]
        )
        if question.asked_by:
            create_notification(
                recipient=question.asked_by,
                notification_type=Notification.NotificationType.SYSTEM_ALERT,
                title="Campaign question moderated",
                message=(
                    f"Your question about '{question.campaign.title}' was "
                    f"{question.get_status_display().lower()}."
                ),
                target=question,
                target_url="/user/campaigns",
                metadata={"campaign_id": question.campaign_id, "question_id": question.id, "status": question.status},
            )
        create_audit_log(
            request=request,
            target=question,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Campaign question {question.id} was moderated as {question.status}.",
            metadata={"campaign_id": question.campaign_id, "question_id": question.id, "status": question.status},
        )
        return Response(CampaignQuestionSerializer(question).data, status=status.HTTP_200_OK)


class CampaignImpactUpdateListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CampaignImpactUpdateSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_campaign(self):
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            raise NotFound("No charity organization profile found.")
        return generics.get_object_or_404(
            CharityCampaign.objects.select_related("charity"),
            pk=self.kwargs["campaign_id"],
            charity=charity,
        )

    def get_queryset(self):
        return CampaignImpactUpdate.objects.filter(
            campaign=self.get_campaign()
        ).prefetch_related("attachments")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["campaign"] = self.get_campaign()
        return context

    def perform_create(self, serializer):
        campaign = self.get_campaign()
        if campaign.status not in {
            CharityCampaign.CampaignStatus.ACTIVE,
            CharityCampaign.CampaignStatus.COMPLETED,
        }:
            raise ValidationError(
                {"message": "Impact updates can be added only to active or completed campaigns."}
            )
        update = serializer.save()
        subscriptions = CampaignUpdateSubscription.objects.filter(
            campaign=campaign,
        ).select_related("user")
        for subscription in subscriptions:
            create_notification(
                recipient=subscription.user,
                notification_type=Notification.NotificationType.CAMPAIGN_IMPACT_UPDATE,
                title=f"New update from {campaign.title}",
                message=update.title,
                target=campaign,
                target_url=f"/campaigns/{campaign.id}",
                metadata={
                    "campaign_id": campaign.id,
                    "impact_update_id": update.id,
                    "subscription_id": subscription.id,
                },
                enqueue_push=subscription.notify_push,
            )


class CampaignImpactUpdateDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CampaignImpactUpdateSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_queryset(self):
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            return CampaignImpactUpdate.objects.none()
        return CampaignImpactUpdate.objects.filter(
            pk=self.kwargs["pk"],
            campaign__charity=charity,
        ).select_related("campaign", "campaign__charity")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["campaign"] = self.get_object().campaign
        return context


class CampaignImpactAttachmentCreateAPIView(generics.CreateAPIView):
    serializer_class = CampaignImpactAttachmentUploadSerializer
    permission_classes = [permissions.IsAuthenticated, IsCharityUser]

    def get_update(self):
        charity = get_user_charity_profile(self.request.user)
        if not charity:
            raise NotFound("No charity organization profile found.")
        return generics.get_object_or_404(
            CampaignImpactUpdate.objects.select_related("campaign"),
            pk=self.kwargs["update_id"],
            campaign__charity=charity,
        )

    def perform_create(self, serializer):
        update = self.get_update()
        serializer.save(impact_update=update, uploaded_by=self.request.user)


class CampaignImpactAttachmentDownloadAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        attachment = generics.get_object_or_404(
            CampaignImpactAttachment.objects.select_related(
                "impact_update__campaign__charity"
            ),
            pk=pk,
        )
        campaign = attachment.impact_update.campaign
        is_public = (
            attachment.is_public
            and attachment.impact_update.is_published
            and campaign.status
            in {
                CharityCampaign.CampaignStatus.ACTIVE,
                CharityCampaign.CampaignStatus.COMPLETED,
            }
            and campaign.is_public
            and campaign.charity.verification_status
            == CharityOrganization.VerificationStatus.APPROVED
            and campaign.charity.is_verified
            and not campaign.charity.is_blocked
        )
        user = request.user
        is_reviewer = (
            user.is_authenticated
            and getattr(user, "role", None)
            in {"SUPERADMIN", "VERIFICATION_OFFICER"}
        )
        is_owner = user.is_authenticated and campaign.charity.user_id == user.id
        if not is_public and not is_owner and not is_reviewer:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied(
                "You do not have permission to download this impact attachment."
            )
        if not attachment.file:
            raise NotFound("Impact attachment is not available.")
        response = FileResponse(
            attachment.file.open("rb"),
            content_type=mimetypes.guess_type(attachment.file.name)[0]
            or "application/octet-stream",
        )
        response["Content-Disposition"] = (
            f'inline; filename="{attachment.file.name.rsplit("/", 1)[-1]}"'
        )
        return response


class BeneficiaryConsentTimelineExportAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, campaign_id):
        campaign = generics.get_object_or_404(
            CharityCampaign.objects.select_related("charity", "charity__user"),
            pk=campaign_id,
        )
        is_owner = campaign.charity.user_id == request.user.id
        is_reviewer = request.user.role in {
            User.UserRole.SUPERADMIN,
            User.UserRole.VERIFICATION_OFFICER,
        }
        if not is_owner and not is_reviewer:
            return Response(
                {"detail": "Only the charity owner or an authorized reviewer can export consent history."},
                status=status.HTTP_403_FORBIDDEN,
            )

        attachments = list(
            CampaignImpactAttachment.objects.filter(
                impact_update__campaign=campaign,
            )
            .select_related("impact_update", "uploaded_by")
            .prefetch_related("takedown_requests__requested_by", "takedown_requests__reviewed_by")
        )
        attachment_ids = [str(attachment.id) for attachment in attachments]
        takedown_ids = [
            str(takedown.id)
            for attachment in attachments
            for takedown in attachment.takedown_requests.all()
        ]
        audit_logs = AuditLog.objects.filter(
            target_model__in=["CampaignImpactAttachment", "MediaTakedownRequest"],
            target_id__in=[*attachment_ids, *takedown_ids],
        ).select_related("actor")

        events = []
        for attachment in attachments:
            base = {
                "campaign_id": campaign.id,
                "campaign_title": campaign.title,
                "impact_update_id": attachment.impact_update_id,
                "impact_update_title": attachment.impact_update.title,
                "attachment_id": attachment.id,
                "attachment_type": attachment.attachment_type,
                "consent_status": attachment.consent_status,
                "consent_reference": attachment.consent_reference,
                "is_public": attachment.is_public,
                "takedown_status": "",
                "review_note": "",
            }
            events.append(
                {
                    **base,
                    "occurred_at": attachment.created_at,
                    "event_type": "CONSENT_RECORDED",
                    "actor_email": attachment.uploaded_by.email if attachment.uploaded_by else "",
                    "audit_message": "Beneficiary media consent state was recorded with the attachment.",
                }
            )
            for takedown in attachment.takedown_requests.all():
                request_actor = takedown.requested_by.email if takedown.requested_by else takedown.requester_email
                events.append(
                    {
                        **base,
                        "occurred_at": takedown.created_at,
                        "event_type": "TAKEDOWN_REQUESTED",
                        "actor_email": request_actor,
                        "takedown_status": takedown.status,
                        "review_note": takedown.reviewer_note,
                        "audit_message": takedown.reason,
                    }
                )
                if takedown.reviewed_at:
                    events.append(
                        {
                            **base,
                            "occurred_at": takedown.reviewed_at,
                            "event_type": "TAKEDOWN_REVIEWED",
                            "actor_email": takedown.reviewed_by.email if takedown.reviewed_by else "",
                            "consent_status": attachment.consent_status,
                            "is_public": attachment.is_public,
                            "takedown_status": takedown.status,
                            "review_note": takedown.reviewer_note,
                            "audit_message": "Media takedown request was reviewed.",
                        }
                    )

        for audit in audit_logs:
            events.append(
                {
                    "campaign_id": campaign.id,
                    "campaign_title": campaign.title,
                    "impact_update_id": "",
                    "impact_update_title": "",
                    "attachment_id": audit.metadata.get("attachment_id", ""),
                    "attachment_type": "",
                    "consent_status": "",
                    "consent_reference": "",
                    "is_public": "",
                    "occurred_at": audit.created_at,
                    "event_type": "AUDIT_LOG",
                    "actor_email": audit.actor.email if audit.actor else "",
                    "takedown_status": audit.metadata.get("status", ""),
                    "review_note": "",
                    "audit_message": audit.message,
                }
            )

        events.sort(key=lambda event: event["occurred_at"])
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="beneficiary-consent-timeline-campaign-{campaign.id}.csv"'
        )
        writer = csv.writer(response)
        writer.writerow(
            [
                "Occurred At",
                "Event Type",
                "Campaign ID",
                "Campaign Title",
                "Impact Update ID",
                "Impact Update Title",
                "Attachment ID",
                "Attachment Type",
                "Consent Status",
                "Consent Reference",
                "Is Public",
                "Takedown Status",
                "Actor Email",
                "Review Note",
                "Audit Message",
            ]
        )
        for event in events:
            writer.writerow(
                [
                    event["occurred_at"].isoformat(),
                    event["event_type"],
                    event["campaign_id"],
                    event["campaign_title"],
                    event["impact_update_id"],
                    event["impact_update_title"],
                    event["attachment_id"],
                    event["attachment_type"],
                    event["consent_status"],
                    event["consent_reference"],
                    event["is_public"],
                    event["takedown_status"],
                    event["actor_email"],
                    event["review_note"],
                    event["audit_message"],
                ]
            )
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            target=campaign,
            message=f"Beneficiary consent timeline exported for campaign '{campaign.title}'.",
            metadata={"campaign_id": campaign.id, "event_count": len(events), "export": "consent_timeline"},
        )
        return response


class PublicMediaTakedownRequestAPIView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "support"

    def post(self, request, pk):
        attachment = generics.get_object_or_404(
            CampaignImpactAttachment.objects.select_related(
                "impact_update__campaign__charity"
            ),
            pk=pk,
            is_public=True,
            impact_update__is_published=True,
            impact_update__campaign__is_public=True,
            impact_update__campaign__charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            impact_update__campaign__charity__is_verified=True,
            impact_update__campaign__charity__is_blocked=False,
        )
        serializer = MediaTakedownRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reporter = request.user if request.user.is_authenticated else None
        requester_email = serializer.validated_data.get("requester_email", "")
        if reporter and not requester_email:
            requester_email = reporter.email
        report = serializer.save(
            attachment=attachment,
            requested_by=reporter,
            requester_email=requester_email,
        )
        create_audit_log(
            request=request,
            target=report,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"A media takedown request was submitted for attachment #{attachment.id}.",
            metadata={
                "takedown_request_id": report.id,
                "attachment_id": attachment.id,
                "campaign_id": attachment.impact_update.campaign_id,
                "authenticated_requester": bool(reporter),
            },
        )
        return Response(
            {
                "message": "Thank you. The media takedown request was submitted for review.",
                "request_id": report.id,
            },
            status=status.HTTP_201_CREATED,
        )


class MediaTakedownRequestListAPIView(generics.ListAPIView):
    serializer_class = MediaTakedownRequestSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get_queryset(self):
        queryset = MediaTakedownRequest.objects.select_related(
            "attachment",
            "attachment__impact_update__campaign",
            "attachment__impact_update__campaign__charity",
            "requested_by",
            "reviewed_by",
        )
        status_filter = self.request.query_params.get("status", "").strip().upper()
        if status_filter:
            valid_statuses = {value for value, _label in MediaTakedownRequest.Status.choices}
            if status_filter not in valid_statuses:
                raise ValidationError({"status": "Invalid media takedown status."})
            queryset = queryset.filter(status=status_filter)
        return queryset


class MediaTakedownRequestReviewAPIView(APIView):
    permission_classes = [IsAdminStepUp]

    def patch(self, request, pk):
        takedown = generics.get_object_or_404(
            MediaTakedownRequest.objects.select_related(
                "attachment",
                "attachment__impact_update__campaign",
                "attachment__impact_update__campaign__charity__user",
            ),
            pk=pk,
        )
        serializer = MediaTakedownRequestSerializer(
            takedown,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        next_status = serializer.validated_data.get("status", takedown.status)
        takedown = serializer.save(
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
        )
        if next_status == MediaTakedownRequest.Status.REMOVED:
            attachment = takedown.attachment
            attachment.is_public = False
            if attachment.attachment_type == CampaignImpactAttachment.AttachmentType.PHOTO:
                attachment.consent_status = CampaignImpactAttachment.ConsentStatus.WITHDRAWN
            attachment.save(update_fields=["is_public", "consent_status", "updated_at"])
            create_notification(
                recipient=attachment.impact_update.campaign.charity.user,
                notification_type=Notification.NotificationType.GENERAL,
                title="Impact media removed after review",
                message=f"A public media attachment for '{attachment.impact_update.campaign.title}' was removed after a takedown review.",
                target=attachment.impact_update.campaign,
                target_url=f"/charity/campaigns/{attachment.impact_update.campaign_id}/impact-updates",
                metadata={
                    "campaign_id": attachment.impact_update.campaign_id,
                    "attachment_id": attachment.id,
                    "takedown_request_id": takedown.id,
                },
            )
        create_audit_log(
            request=request,
            target=takedown,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Media takedown request #{takedown.id} was moderated as {takedown.status}.",
            metadata={
                "takedown_request_id": takedown.id,
                "attachment_id": takedown.attachment_id,
                "status": takedown.status,
                "attachment_is_public": takedown.attachment.is_public,
            },
        )
        return Response(MediaTakedownRequestSerializer(takedown).data)


class PublicCampaignListAPIView(generics.ListAPIView):
    serializer_class = CharityCampaignSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = CharityCampaign.objects.filter(
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
            charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            charity__is_verified=True,
            charity__is_blocked=False,
        ).select_related("charity")

        search = (self.request.query_params.get("search") or self.request.query_params.get("q") or "").strip()
        state = self.request.query_params.get("state", "").strip()
        charity_id = self.request.query_params.get("charity_id", "").strip()
        ordering = self.request.query_params.get("ordering", "newest").strip().lower()

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
                | Q(charity__organization_name__icontains=search)
            )
        if state:
            queryset = queryset.filter(charity__state__iexact=state)
        if charity_id:
            try:
                queryset = queryset.filter(charity_id=int(charity_id))
            except (TypeError, ValueError):
                raise ValidationError({"charity_id": "charity_id must be a number."})

        ordering_map = {
            "newest": "-created_at",
            "oldest": "created_at",
            "progress": "-collected_amount",
            "goal": "-goal_amount",
        }
        return queryset.order_by(ordering_map.get(ordering, "-created_at"))

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CAMPAIGN_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="CharityCampaign",
            target_display="Public campaign list",
            message="Public campaign list was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data)},
        )
        return response


class PublicCampaignDetailAPIView(generics.RetrieveAPIView):
    serializer_class = CharityCampaignSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return CharityCampaign.objects.filter(
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
            charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            charity__is_verified=True,
            charity__is_blocked=False,
        ).select_related("charity")

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        campaign = self.get_object()
        create_audit_log(
            request=request,
            target=campaign,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.LOW,
            message=f"Public campaign '{campaign.title}' was viewed.",
            metadata={"campaign_id": campaign.id, "public_view": True},
        )
        return response


class CampaignSharePreviewAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        campaign = generics.get_object_or_404(
            CharityCampaign.objects.select_related("charity"),
            pk=pk,
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
            charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            charity__is_verified=True,
            charity__is_blocked=False,
        )
        share_url = f"{settings.FRONTEND_BASE_URL.rstrip('/')}/campaigns/{campaign.id}"
        title = f"{campaign.title} · {campaign.charity.organization_name}"
        description = campaign.description[:240]
        image_url = ""
        if campaign.image:
            image_url = request.build_absolute_uri(campaign.image.url)
        image_tag = (
            f'<meta property="og:image" content="{escape(image_url)}">'
            if image_url
            else ""
        )
        html = f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{escape(share_url)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{escape(share_url)}">
{image_tag}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{escape(title)}">
<meta name="twitter:description" content="{escape(description)}">
</head><body>
<p>Opening HopeLedger campaign…</p>
<script>window.location.replace({share_url!r});</script>
</body></html>"""
        return HttpResponse(html, content_type="text/html; charset=utf-8")


class PublicCampaignContentReportAPIView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "submission"

    def post(self, request, pk):
        campaign = generics.get_object_or_404(
            CharityCampaign.objects.select_related("charity"),
            pk=pk,
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
            charity__verification_status=CharityOrganization.VerificationStatus.APPROVED,
            charity__is_verified=True,
            charity__is_blocked=False,
        )
        reporter = request.user if request.user.is_authenticated else None
        if reporter and CampaignContentReport.objects.filter(
            campaign=campaign,
            reported_by=reporter,
            reason=request.data.get("reason"),
            status__in=[
                CampaignContentReport.Status.OPEN,
                CampaignContentReport.Status.UNDER_REVIEW,
            ],
        ).exists():
            return Response(
                {"message": "You already reported this concern for the campaign."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = CampaignContentReportCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        report = serializer.save(campaign=campaign, reported_by=reporter)
        create_audit_log(
            request=request,
            target=report,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"A public content report was submitted for campaign '{campaign.title}'.",
            metadata={
                "report_id": report.id,
                "campaign_id": campaign.id,
                "reason": report.reason,
                "authenticated_reporter": bool(reporter),
            },
        )
        return Response(
            {
                "message": "Thank you. The campaign report was submitted for review.",
                "report_id": report.id,
            },
            status=status.HTTP_201_CREATED,
        )


class CampaignContentReportListAPIView(generics.ListAPIView):
    serializer_class = CampaignContentReportSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get_queryset(self):
        queryset = CampaignContentReport.objects.select_related(
            "campaign", "campaign__charity", "reported_by", "reviewed_by"
        )
        status_filter = self.request.query_params.get("status", "").strip().upper()
        if status_filter:
            valid_statuses = {value for value, _label in CampaignContentReport.Status.choices}
            if status_filter not in valid_statuses:
                raise ValidationError({"status": "Invalid moderation report status."})
            queryset = queryset.filter(status=status_filter)
        return queryset


class CampaignContentReportReviewAPIView(APIView):
    permission_classes = [IsAdminStepUp]

    def patch(self, request, pk):
        report = generics.get_object_or_404(
            CampaignContentReport.objects.select_related(
                "campaign", "campaign__charity", "campaign__charity__user"
            ),
            pk=pk,
        )
        serializer = CampaignContentReportSerializer(
            report,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        next_status = serializer.validated_data.get("status", report.status)
        report = serializer.save(
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
        )

        if next_status == CampaignContentReport.Status.ACTIONED:
            campaign = report.campaign
            campaign.is_public = False
            if campaign.status in {
                CharityCampaign.CampaignStatus.ACTIVE,
                CharityCampaign.CampaignStatus.PENDING,
            }:
                campaign.status = CharityCampaign.CampaignStatus.REJECTED
                campaign.save(update_fields=["status", "is_public", "updated_at"])
            else:
                campaign.save(update_fields=["is_public", "updated_at"])
            create_notification(
                recipient=campaign.charity.user,
                notification_type=Notification.NotificationType.CAMPAIGN_REJECTED,
                title="Campaign taken down after review",
                message=f"Your campaign '{campaign.title}' is no longer public after a content review.",
                target=campaign,
                target_url="/charity/campaigns",
                metadata={"campaign_id": campaign.id, "report_id": report.id},
            )

        create_audit_log(
            request=request,
            target=report,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Campaign content report #{report.id} was moderated as {report.status}.",
            metadata={
                "report_id": report.id,
                "campaign_id": report.campaign_id,
                "status": report.status,
                "campaign_is_public": report.campaign.is_public,
            },
        )
        return Response(CampaignContentReportSerializer(report).data)


class SuperAdminCampaignListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get(self, request):
        campaigns = CharityCampaign.objects.select_related("charity").order_by(
            "-created_at"
        )

        pending = campaigns.filter(status=CharityCampaign.CampaignStatus.PENDING)
        active = campaigns.filter(status=CharityCampaign.CampaignStatus.ACTIVE)
        rejected = campaigns.filter(status=CharityCampaign.CampaignStatus.REJECTED)
        completed = campaigns.filter(status=CharityCampaign.CampaignStatus.COMPLETED)

        response = Response(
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
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CAMPAIGN_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="CharityCampaign",
            target_display="SuperAdmin campaign list",
            message="SuperAdmin campaign list was viewed.",
            metadata={"result_count": campaigns.count(), "admin_view": True},
        )
        return response


class PendingCampaignListAPIView(generics.ListAPIView):
    serializer_class = CharityCampaignSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get_queryset(self):
        return CharityCampaign.objects.filter(
            status=CharityCampaign.CampaignStatus.PENDING
        ).select_related("charity").order_by("-created_at")

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CAMPAIGN_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="CharityCampaign",
            target_display="Pending campaign list",
            message="Pending campaign list was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data)},
        )
        return response


class ApproveCampaignAPIView(APIView):
    permission_classes = [IsAdminStepUp]

    def post(self, request, pk):
        campaign = generics.get_object_or_404(
            CharityCampaign.objects.select_related("charity", "charity__user"),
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

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CAMPAIGN_APPROVED,
            severity=AuditLog.Severity.MEDIUM,
            target=campaign,
            message=f"Campaign '{campaign.title}' was approved and made public.",
            metadata={
                "campaign_id": campaign.id,
                "charity_id": campaign.charity_id,
                "status": campaign.status,
                "is_public": campaign.is_public,
            },
        )

        create_notification(
            recipient=campaign.charity.user,
            notification_type=Notification.NotificationType.CAMPAIGN_APPROVED,
            title="Campaign approved",
            message=f"Your campaign '{campaign.title}' has been approved and is now public.",
            target=campaign,
            target_url="/charity/campaigns",
            metadata={
                "campaign_id": campaign.id,
                "campaign_title": campaign.title,
                "charity_id": campaign.charity_id,
            },
        )

        return Response(
            {
                "message": "Campaign approved successfully and is now public.",
                "campaign": CharityCampaignSerializer(campaign).data,
            },
            status=status.HTTP_200_OK,
        )


class RejectCampaignAPIView(APIView):
    permission_classes = [IsAdminStepUp]

    def post(self, request, pk):
        campaign = generics.get_object_or_404(
            CharityCampaign.objects.select_related("charity", "charity__user"),
            pk=pk,
        )

        if campaign.status == CharityCampaign.CampaignStatus.REJECTED:
            return Response(
                {"message": "This campaign is already rejected."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        campaign.status = CharityCampaign.CampaignStatus.REJECTED
        campaign.is_public = False
        campaign.save(update_fields=["status", "is_public", "updated_at"])

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CAMPAIGN_REJECTED,
            severity=AuditLog.Severity.MEDIUM,
            target=campaign,
            message=f"Campaign '{campaign.title}' was rejected.",
            metadata={
                "campaign_id": campaign.id,
                "charity_id": campaign.charity_id,
                "status": campaign.status,
                "is_public": campaign.is_public,
            },
        )

        create_notification(
            recipient=campaign.charity.user,
            notification_type=Notification.NotificationType.CAMPAIGN_REJECTED,
            title="Campaign rejected",
            message=f"Your campaign '{campaign.title}' was rejected by SuperAdmin.",
            target=campaign,
            target_url="/charity/campaigns",
            metadata={
                "campaign_id": campaign.id,
                "campaign_title": campaign.title,
                "charity_id": campaign.charity_id,
            },
        )

        return Response(
            {
                "message": "Campaign rejected successfully.",
                "campaign": CharityCampaignSerializer(campaign).data,
            },
            status=status.HTTP_200_OK,
        )
