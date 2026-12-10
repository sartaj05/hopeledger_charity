from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.models import ReviewAssignment
from apps.audit.serializers import AuditLogSerializer, ReviewAssignmentSerializer
from apps.common.permissions import IsSuperAdmin, IsVerificationOfficerOrSuperAdmin
from apps.common.pagination import PlatformPageNumberPagination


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
