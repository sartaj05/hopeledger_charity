from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AdminSavedFilter, AuditLog
from apps.audit.models import ReviewAssignment
from apps.audit.services import create_audit_log
from apps.audit.serializers import (
    AuditLogSerializer,
    AdminSavedFilterSerializer,
    BulkReviewActionSerializer,
    ReviewAssignmentSerializer,
)
from apps.common.permissions import IsSuperAdmin, IsVerificationOfficerOrSuperAdmin
from apps.common.pagination import PlatformPageNumberPagination
from apps.notifications.models import Notification
from apps.notifications.services import create_notification


class AuditLogListAPIView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        queryset = AuditLog.objects.select_related("actor").order_by("-created_at")

        search = self.request.query_params.get("search", "").strip()
        action_type = self.request.query_params.get("action_type", "").strip()
        severity = self.request.query_params.get("severity", "").strip()
        target_model = self.request.query_params.get("target_model", "").strip()

        if search:
            queryset = queryset.filter(
                Q(actor__email__icontains=search)
                | Q(actor__username__icontains=search)
                | Q(action_type__icontains=search)
                | Q(target_model__icontains=search)
                | Q(target_display__icontains=search)
                | Q(message__icontains=search)
                | Q(ip_address__icontains=search)
            )

        if action_type:
            queryset = queryset.filter(action_type=action_type)

        if severity:
            queryset = queryset.filter(severity=severity)

        if target_model:
            queryset = queryset.filter(target_model__icontains=target_model)

        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        paginator = PlatformPageNumberPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = self.get_serializer(page, many=True)

        summary = {
            "total_logs": AuditLog.objects.count(),
            "high_logs": AuditLog.objects.filter(severity=AuditLog.Severity.HIGH).count(),
            "critical_logs": AuditLog.objects.filter(severity=AuditLog.Severity.CRITICAL).count(),
            "user_actions": AuditLog.objects.filter(action_type__icontains="USER").count(),
            "charity_actions": AuditLog.objects.filter(action_type__icontains="CHARITY").count(),
            "campaign_actions": AuditLog.objects.filter(action_type__icontains="CAMPAIGN").count(),
            "fraud_actions": AuditLog.objects.filter(action_type__icontains="FRAUD").count(),
            "current_list_count": queryset.count(),
        }

        return Response(
            {
                "message": "Audit logs loaded successfully.",
                "summary": summary,
                "results": serializer.data,
                "count": paginator.page.paginator.count,
                "next": paginator.get_next_link(),
                "previous": paginator.get_previous_link(),
            },
            status=status.HTTP_200_OK,
        )


class AuditLogDetailAPIView(generics.RetrieveAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    queryset = AuditLog.objects.select_related("actor").all()


class AdminSavedFilterListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = AdminSavedFilterSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        queryset = AdminSavedFilter.objects.filter(owner=self.request.user).select_related(
            "owner"
        )
        scope = self.request.query_params.get("scope", "").strip()
        if scope:
            queryset = queryset.filter(scope=scope)
        return queryset

    def perform_create(self, serializer):
        saved_filter = serializer.save(owner=self.request.user)
        create_audit_log(
            request=self.request,
            target=saved_filter,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.LOW,
            message=f"Admin saved filter '{saved_filter.name}' was created.",
            metadata={
                "saved_filter_id": saved_filter.id,
                "scope": saved_filter.scope,
            },
        )


class AdminSavedFilterDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AdminSavedFilterSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        return AdminSavedFilter.objects.filter(owner=self.request.user).select_related(
            "owner"
        )

    def perform_update(self, serializer):
        saved_filter = serializer.save()
        create_audit_log(
            request=self.request,
            target=saved_filter,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.LOW,
            message=f"Admin saved filter '{saved_filter.name}' was updated.",
            metadata={
                "saved_filter_id": saved_filter.id,
                "scope": saved_filter.scope,
            },
        )

    def perform_destroy(self, instance):
        filter_id = instance.id
        instance.delete()
        create_audit_log(
            request=self.request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.LOW,
            target_model="AdminSavedFilter",
            target_id=str(filter_id),
            message=f"Admin saved filter #{filter_id} was deleted.",
            metadata={"saved_filter_id": filter_id},
        )


class AuditActionChoicesAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        return Response(
            {
                "actions": [
                    {"value": value, "label": label}
                    for value, label in AuditLog.ActionType.choices
                ],
                "severities": [
                    {"value": value, "label": label}
                    for value, label in AuditLog.Severity.choices
                ],
            },
            status=status.HTTP_200_OK,
        )


class ReviewQueueAPIView(generics.ListCreateAPIView):
    serializer_class = ReviewAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get_queryset(self):
        _ensure_pending_assignments()
        queryset = ReviewAssignment.objects.select_related("assigned_to")
        target_type = self.request.query_params.get("target_type", "").strip()
        assignment_status = self.request.query_params.get("status", "").strip()
        assigned_to = self.request.query_params.get("assigned_to", "").strip()
        if target_type:
            queryset = queryset.filter(target_type=target_type)
        if assignment_status:
            queryset = queryset.filter(status=assignment_status)
        if assigned_to == "me":
            queryset = queryset.filter(assigned_to=self.request.user)
        elif assigned_to.isdigit():
            queryset = queryset.filter(assigned_to_id=int(assigned_to))
        if self.request.query_params.get("overdue") == "true":
            from django.utils import timezone

            queryset = queryset.exclude(status=ReviewAssignment.Status.COMPLETED).filter(
                due_at__lt=timezone.now()
            )
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        paginator = PlatformPageNumberPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return Response(
            {
                "summary": {
                    "total": queryset.count(),
                    "queued": queryset.filter(status=ReviewAssignment.Status.QUEUED).count(),
                    "in_progress": queryset.filter(status=ReviewAssignment.Status.IN_PROGRESS).count(),
                    "overdue": queryset.exclude(status=ReviewAssignment.Status.COMPLETED).filter(
                        due_at__lt=timezone.now()
                    ).count(),
                },
                "results": ReviewAssignmentSerializer(page, many=True).data,
                "count": paginator.page.paginator.count,
                "next": paginator.get_next_link(),
                "previous": paginator.get_previous_link(),
            },
            status=status.HTTP_200_OK,
        )


class ReviewAssignmentDetailAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = ReviewAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]
    queryset = ReviewAssignment.objects.select_related("assigned_to")


class BulkReviewActionAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def post(self, request):
        serializer = BulkReviewActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        action = serializer.validated_data["action"]
        results = []
        for item in serializer.validated_data["items"]:
            target_type = item["target_type"]
            target_id = item["target_id"]
            try:
                with transaction.atomic():
                    result = _apply_bulk_review_action(
                        request=request,
                        action=action,
                        target_type=target_type,
                        target_id=target_id,
                        rejection_reason=item.get("rejection_reason", "").strip(),
                    )
                results.append(
                    {
                        "target_type": target_type,
                        "target_id": target_id,
                        "success": True,
                        "message": result,
                    }
                )
            except Exception as error:
                results.append(
                    {
                        "target_type": target_type,
                        "target_id": target_id,
                        "success": False,
                        "message": str(error),
                    }
                )

        succeeded = sum(1 for item in results if item["success"])
        return Response(
            {
                "action": action,
                "summary": {
                    "requested": len(results),
                    "succeeded": succeeded,
                    "failed": len(results) - succeeded,
                },
                "results": results,
            },
            status=status.HTTP_200_OK,
        )


def _apply_bulk_review_action(
    *, request, action, target_type, target_id, rejection_reason
):
    if target_type == ReviewAssignment.TargetType.CHARITY:
        from apps.charities.models import CharityOrganization

        charity = CharityOrganization.objects.select_related("user").get(
            pk=target_id
        )
        if charity.verification_status != CharityOrganization.VerificationStatus.PENDING:
            raise ValueError("Charity is no longer pending review.")
        if action == "APPROVE":
            charity.verification_status = CharityOrganization.VerificationStatus.APPROVED
            charity.is_verified = True
            charity.is_blocked = False
            charity.approved_by = request.user
            charity.approved_at = timezone.now()
            charity.rejection_reason = ""
            message = "Charity approved successfully."
            notification_type = Notification.NotificationType.CHARITY_PROFILE_APPROVED
            notification_message = f"Your charity profile '{charity.organization_name}' has been approved."
            audit_action = AuditLog.ActionType.CHARITY_PROFILE_APPROVED
        else:
            charity.verification_status = CharityOrganization.VerificationStatus.REJECTED
            charity.is_verified = False
            charity.approved_by = None
            charity.approved_at = None
            charity.rejection_reason = rejection_reason
            message = "Charity rejected successfully."
            notification_type = Notification.NotificationType.CHARITY_PROFILE_REJECTED
            notification_message = rejection_reason
            audit_action = AuditLog.ActionType.CHARITY_PROFILE_REJECTED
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
        create_audit_log(
            request=request,
            target=charity,
            action_type=audit_action,
            severity=AuditLog.Severity.MEDIUM,
            message=message,
            metadata={"bulk_action": action, "charity_id": charity.id},
        )
        create_notification(
            recipient=charity.user,
            notification_type=notification_type,
            title="Charity profile review update",
            message=notification_message,
            target=charity,
            target_url="/charity/profile",
            metadata={"bulk_action": action, "charity_id": charity.id},
        )
        _complete_review_assignment(target_type, target_id)
        return message

    if target_type == ReviewAssignment.TargetType.CAMPAIGN:
        from apps.charities.models import CharityCampaign

        campaign = CharityCampaign.objects.select_related("charity", "charity__user").get(
            pk=target_id
        )
        if campaign.status != CharityCampaign.CampaignStatus.PENDING:
            raise ValueError("Campaign is no longer pending review.")
        if action == "APPROVE":
            if not campaign.charity.can_receive_donations:
                raise ValueError("Campaign charity is not eligible to receive donations.")
            campaign.status = CharityCampaign.CampaignStatus.ACTIVE
            campaign.is_public = True
            message = "Campaign approved successfully."
            notification_type = Notification.NotificationType.CAMPAIGN_APPROVED
            notification_message = f"Your campaign '{campaign.title}' is now public."
            audit_action = AuditLog.ActionType.CAMPAIGN_APPROVED
        else:
            campaign.status = CharityCampaign.CampaignStatus.REJECTED
            campaign.is_public = False
            message = "Campaign rejected successfully."
            notification_type = Notification.NotificationType.CAMPAIGN_REJECTED
            notification_message = rejection_reason
            audit_action = AuditLog.ActionType.CAMPAIGN_REJECTED
        campaign.save(update_fields=["status", "is_public", "updated_at"])
        create_audit_log(
            request=request,
            target=campaign,
            action_type=audit_action,
            severity=AuditLog.Severity.MEDIUM,
            message=message,
            metadata={"bulk_action": action, "campaign_id": campaign.id},
        )
        create_notification(
            recipient=campaign.charity.user,
            notification_type=notification_type,
            title="Campaign review update",
            message=notification_message,
            target=campaign,
            target_url="/charity/campaigns",
            metadata={"bulk_action": action, "campaign_id": campaign.id},
        )
        _complete_review_assignment(target_type, target_id)
        return message

    if target_type == ReviewAssignment.TargetType.HELP_REQUEST:
        from apps.help_requests.models import HelpRequest

        help_request = HelpRequest.objects.select_related("requester").get(pk=target_id)
        if help_request.verification_status != HelpRequest.VerificationStatus.PENDING:
            raise ValueError("Help request is no longer pending review.")
        if action == "APPROVE":
            documents = help_request.documents.all()
            if not documents.exists():
                raise ValueError("At least one supporting document is required.")
            if documents.filter(is_verified=False).exists():
                raise ValueError("All supporting documents must be verified.")
            help_request.verification_status = HelpRequest.VerificationStatus.VERIFIED
            help_request.is_public = True
            help_request.verified_by = request.user
            help_request.verified_at = timezone.now()
            message = "Help request verified successfully."
            notification_type = Notification.NotificationType.HELP_REQUEST_APPROVED
            notification_message = f"Your help request '{help_request.title}' is now public."
            audit_action = AuditLog.ActionType.HELP_REQUEST_APPROVED
        else:
            help_request.verification_status = HelpRequest.VerificationStatus.REJECTED
            help_request.is_public = False
            help_request.rejection_reason = rejection_reason
            message = "Help request rejected successfully."
            notification_type = Notification.NotificationType.HELP_REQUEST_REJECTED
            notification_message = rejection_reason
            audit_action = AuditLog.ActionType.HELP_REQUEST_REJECTED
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
        create_audit_log(
            request=request,
            target=help_request,
            action_type=audit_action,
            severity=AuditLog.Severity.MEDIUM,
            message=message,
            metadata={"bulk_action": action, "help_request_id": help_request.id},
        )
        create_notification(
            recipient=help_request.requester,
            notification_type=notification_type,
            title="Help request review update",
            message=notification_message,
            target=help_request,
            target_url="/user/help-requests",
            metadata={"bulk_action": action, "help_request_id": help_request.id},
        )
        _complete_review_assignment(target_type, target_id)
        return message

    raise ValueError("Unsupported review target type.")


def _complete_review_assignment(target_type, target_id):
    assignment, _ = ReviewAssignment.objects.get_or_create(
        target_type=target_type,
        target_id=target_id,
    )
    assignment.status = ReviewAssignment.Status.COMPLETED
    assignment.save(update_fields=["status", "updated_at"])


def _ensure_pending_assignments():
    from apps.charities.models import CharityCampaign, CharityOrganization
    from apps.help_requests.models import HelpRequest

    targets = [
        (ReviewAssignment.TargetType.CHARITY, CharityOrganization.objects.filter(
            verification_status=CharityOrganization.VerificationStatus.PENDING
        ).values_list("id", flat=True)),
        (ReviewAssignment.TargetType.CAMPAIGN, CharityCampaign.objects.filter(
            status=CharityCampaign.CampaignStatus.PENDING
        ).values_list("id", flat=True)),
        (ReviewAssignment.TargetType.HELP_REQUEST, HelpRequest.objects.filter(
            verification_status=HelpRequest.VerificationStatus.PENDING
        ).values_list("id", flat=True)),
    ]
    for target_type, target_ids in targets:
        for target_id in target_ids:
            ReviewAssignment.objects.get_or_create(
                target_type=target_type,
                target_id=target_id,
            )
