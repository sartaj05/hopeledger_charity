from django.db.models import Q

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.common.permissions import IsSuperAdmin
from apps.fraud.models import FraudAlert
from apps.fraud.serializers import (
    FraudAlertDetailSerializer,
    FraudAlertListSerializer,
    FraudResolveSerializer,
)
from apps.fraud.services import get_fraud_summary, scan_recent_successful_donations


class FraudAlertListAPIView(generics.ListAPIView):
    serializer_class = FraudAlertListSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        queryset = FraudAlert.objects.select_related(
            "user",
            "donation",
            "reviewed_by",
            "resolved_by",
        ).order_by("-created_at")

        status_filter = self.request.query_params.get("status", "").strip()
        severity = self.request.query_params.get("severity", "").strip()
        alert_type = self.request.query_params.get("alert_type", "").strip()
        search = self.request.query_params.get("search", "").strip()

        if status_filter:
            queryset = queryset.filter(status=status_filter)

        if severity:
            queryset = queryset.filter(severity=severity)

        if alert_type:
            queryset = queryset.filter(alert_type=alert_type)

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
                | Q(user__email__icontains=search)
                | Q(user__username__icontains=search)
                | Q(donation__transaction_id__icontains=search)
            )

        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)

        return Response(
            {
                "message": "Fraud alerts loaded successfully.",
                "summary": get_fraud_summary(),
                "results": serializer.data,
                "current_list_count": queryset.count(),
            },
            status=status.HTTP_200_OK,
        )


class FraudAlertDetailAPIView(generics.RetrieveAPIView):
    serializer_class = FraudAlertDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    queryset = FraudAlert.objects.select_related(
        "user",
        "donation",
        "reviewed_by",
        "resolved_by",
    ).all()


class FraudScanAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request):
        created_count = scan_recent_successful_donations()

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            target_model="FraudAlert",
            target_display="Fraud Scan",
            message="SuperAdmin manually ran fraud scan.",
            metadata={
                "created_alerts": created_count,
                "summary": get_fraud_summary(),
            },
        )

        return Response(
            {
                "message": "Fraud scan completed successfully.",
                "created_alerts": created_count,
                "summary": get_fraud_summary(),
            },
            status=status.HTTP_200_OK,
        )


class FraudMarkReviewedAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        alert = generics.get_object_or_404(FraudAlert, pk=pk)

        if alert.status in [
            FraudAlert.Status.RESOLVED,
            FraudAlert.Status.FALSE_POSITIVE,
        ]:
            return Response(
                {"message": "Resolved alerts cannot be marked as reviewed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        alert.mark_reviewed(request.user)

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.FRAUD_ALERT_REVIEWED,
            severity=AuditLog.Severity.MEDIUM,
            target=alert,
            message=f"Fraud alert #{alert.id} was marked as reviewed.",
            metadata={
                "alert_id": alert.id,
                "alert_type": alert.alert_type,
                "risk_score": alert.risk_score,
                "status": alert.status,
            },
        )

        return Response(
            {
                "message": "Fraud alert marked as reviewed.",
                "alert": FraudAlertDetailSerializer(alert).data,
            },
            status=status.HTTP_200_OK,
        )


class FraudResolveAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        alert = generics.get_object_or_404(FraudAlert, pk=pk)

        serializer = FraudResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        false_positive = serializer.validated_data.get("false_positive", False)

        alert.resolve(
            resolved_by=request.user,
            note=serializer.validated_data.get("resolution_note", ""),
            false_positive=false_positive,
        )

        create_audit_log(
            request=request,
            action_type=(
                AuditLog.ActionType.FRAUD_ALERT_FALSE_POSITIVE
                if false_positive
                else AuditLog.ActionType.FRAUD_ALERT_RESOLVED
            ),
            severity=AuditLog.Severity.MEDIUM,
            target=alert,
            message=(
                f"Fraud alert #{alert.id} was marked as false positive."
                if false_positive
                else f"Fraud alert #{alert.id} was resolved."
            ),
            metadata={
                "alert_id": alert.id,
                "alert_type": alert.alert_type,
                "risk_score": alert.risk_score,
                "status": alert.status,
                "false_positive": false_positive,
                "resolution_note": serializer.validated_data.get("resolution_note", ""),
            },
        )

        return Response(
            {
                "message": "Fraud alert resolved successfully.",
                "alert": FraudAlertDetailSerializer(alert).data,
            },
            status=status.HTTP_200_OK,
        )


class FraudSummaryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        return Response(get_fraud_summary(), status=status.HTTP_200_OK)