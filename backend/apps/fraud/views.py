from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.common.permissions import IsAdminStepUp, IsSuperAdmin
from apps.fraud.models import (
    FraudAlert,
    FraudAppeal,
    FraudCaseNote,
    FraudRiskProfile,
    FraudRule,
    SettlementHold,
    SettlementHoldAppeal,
)
from apps.fraud.serializers import (
    FraudAlertDetailSerializer,
    FraudAlertListSerializer,
    FraudAppealReviewSerializer,
    FraudAppealSerializer,
    FraudCaseNoteCreateSerializer,
    FraudCaseNoteSerializer,
    FraudResolveSerializer,
    FraudRiskProfileSerializer,
    FraudRuleSerializer,
    SettlementHoldReviewSerializer,
    SettlementHoldSerializer,
    SettlementHoldAppealReviewSerializer,
    SettlementHoldAppealSerializer,
)
from apps.fraud.services import (
    ensure_default_fraud_rules,
    get_fraud_summary,
    scan_recent_successful_donations,
)
from apps.notifications.models import Notification
from apps.notifications.services import notify_superadmins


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

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.FRAUD_ALERT_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="FraudAlert",
            target_display="Fraud alert list",
            message="Fraud alert list was viewed.",
            metadata={
                "result_count": queryset.count(),
                "status": request.query_params.get("status", ""),
                "severity": request.query_params.get("severity", ""),
                "alert_type": request.query_params.get("alert_type", ""),
            },
        )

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
    ).prefetch_related(
        "case_notes__author",
        "appeals__submitted_by",
        "appeals__reviewed_by",
    ).all()

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        alert = self.get_object()
        create_audit_log(
            request=request,
            target=alert,
            action_type=AuditLog.ActionType.FRAUD_ALERT_DETAIL_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Fraud alert #{alert.id} was viewed.",
            metadata={"alert_id": alert.id, "alert_type": alert.alert_type},
        )
        return response


class FraudScanAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request):
        created_count = scan_recent_successful_donations()
        summary = get_fraud_summary()

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            target_model="FraudAlert",
            target_display="Fraud Scan",
            message="SuperAdmin manually ran fraud scan.",
            metadata={
                "created_alerts": created_count,
                "summary": summary,
            },
        )

        if created_count > 0:
            notify_superadmins(
                notification_type=Notification.NotificationType.FRAUD_ALERT_CREATED,
                title="Fraud alerts created",
                message=f"{created_count} new fraud alert(s) were created by manual fraud scan.",
                target_url="/superadmin/fraud",
                metadata={
                    "created_alerts": created_count,
                    "summary": summary,
                },
            )

        return Response(
            {
                "message": "Fraud scan completed successfully.",
                "created_alerts": created_count,
                "summary": summary,
            },
            status=status.HTTP_200_OK,
        )


class FraudMarkReviewedAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        alert = generics.get_object_or_404(
            FraudAlert.objects.select_related("user", "donation"),
            pk=pk,
        )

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
                "reviewed_by": request.user.email,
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
        alert = generics.get_object_or_404(
            FraudAlert.objects.select_related("user", "donation"),
            pk=pk,
        )

        serializer = FraudResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        false_positive = serializer.validated_data.get("false_positive", False)
        resolution_note = serializer.validated_data.get("resolution_note", "")

        alert.resolve(
            resolved_by=request.user,
            note=resolution_note,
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
                "resolution_note": resolution_note,
                "resolved_by": request.user.email,
            },
        )

        return Response(
            {
                "message": (
                    "Fraud alert marked as false positive successfully."
                    if false_positive
                    else "Fraud alert resolved successfully."
                ),
                "alert": FraudAlertDetailSerializer(alert).data,
            },
            status=status.HTTP_200_OK,
        )


class FraudSummaryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.FRAUD_SUMMARY_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="FraudAlert",
            target_display="Fraud summary",
            message="Fraud summary was viewed.",
        )
        return Response(get_fraud_summary(), status=status.HTTP_200_OK)


class FraudRiskProfileListAPIView(generics.ListAPIView):
    serializer_class = FraudRiskProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    pagination_class = None

    def get_queryset(self):
        queryset = FraudRiskProfile.objects.select_related("donor").prefetch_related(
            "settlement_holds__donor",
            "settlement_holds__donation",
        )
        status_filter = self.request.query_params.get("status", "").strip()
        search = self.request.query_params.get("search", "").strip()
        min_score = self.request.query_params.get("min_score", "").strip()

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if search:
            queryset = queryset.filter(
                Q(donor__email__icontains=search)
                | Q(donor__username__icontains=search)
            )
        if min_score:
            try:
                queryset = queryset.filter(risk_score__gte=max(0, int(min_score)))
            except ValueError:
                pass
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.FRAUD_SUMMARY_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="FraudRiskProfile",
            target_display="Composite donor risk profiles",
            message="Composite donor risk profiles were viewed.",
            metadata={"result_count": queryset.count()},
        )
        return Response(
            {
                "message": "Composite donor risk profiles loaded successfully.",
                "results": self.get_serializer(queryset, many=True).data,
                "current_list_count": queryset.count(),
            },
            status=status.HTTP_200_OK,
        )


class FraudRiskProfileDetailAPIView(generics.RetrieveAPIView):
    serializer_class = FraudRiskProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    queryset = FraudRiskProfile.objects.select_related("donor").prefetch_related(
        "settlement_holds__donor",
        "settlement_holds__donation",
    )


class SettlementHoldReviewAPIView(APIView):
    permission_classes = [IsSuperAdmin, IsAdminStepUp]

    def post(self, request, pk):
        hold = generics.get_object_or_404(
            SettlementHold.objects.select_related("donor", "donation", "risk_profile"),
            pk=pk,
        )
        serializer = SettlementHoldReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action = serializer.validated_data["action"]
        review_note = serializer.validated_data.get("review_note", "").strip()
        action_verb = "released" if action == "RELEASE" else "confirmed"

        with transaction.atomic():
            hold.status = (
                SettlementHold.Status.RELEASED
                if action == "RELEASE"
                else SettlementHold.Status.CONFIRMED
            )
            hold.reviewed_by = request.user
            hold.reviewed_at = timezone.now()
            hold.review_note = review_note
            hold.save(
                update_fields=[
                    "status",
                    "reviewed_by",
                    "reviewed_at",
                    "review_note",
                    "updated_at",
                ]
            )
            create_audit_log(
                request=request,
                action_type=AuditLog.ActionType.OTHER,
                severity=AuditLog.Severity.HIGH,
                target=hold,
                message=f"Settlement hold #{hold.id} was {action_verb} by a reviewer.",
                metadata={
                    "hold_id": hold.id,
                    "donation_id": hold.donation_id,
                    "risk_score": hold.risk_score,
                    "action": action,
                    "review_note": review_note,
                    "reviewed_by": request.user.email,
                },
            )

        return Response(
            {
                "message": f"Settlement hold {action_verb} successfully.",
                "hold": SettlementHoldSerializer(hold).data,
            },
            status=status.HTTP_200_OK,
        )


class SettlementHoldAppealListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SettlementHoldAppealSerializer

    def get_hold(self):
        return generics.get_object_or_404(
            SettlementHold.objects.select_related("donor", "donation"),
            pk=self.kwargs["hold_id"],
        )

    def get_queryset(self):
        queryset = SettlementHoldAppeal.objects.filter(
            hold_id=self.kwargs["hold_id"]
        ).select_related("hold", "submitted_by", "reviewed_by")
        if getattr(self.request.user, "role", None) == "SUPERADMIN":
            return queryset
        return queryset.filter(submitted_by=self.request.user)

    def create(self, request, *args, **kwargs):
        hold = self.get_hold()
        is_superadmin = getattr(request.user, "role", None) == "SUPERADMIN"
        if not is_superadmin and hold.donor_id != request.user.id:
            return Response(
                {"message": "Only the donor can appeal this settlement hold."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        appeal = serializer.save(hold=hold, submitted_by=request.user)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            target=appeal,
            message=f"An appeal was submitted for settlement hold #{hold.id}.",
            metadata={"hold_id": hold.id, "appeal_id": appeal.id},
        )
        notify_superadmins(
            notification_type=Notification.NotificationType.GENERAL,
            title="Settlement hold appeal submitted",
            message=f"A donor submitted an appeal for settlement hold #{hold.id}.",
            target=appeal,
            target_url="/superadmin/fraud",
            metadata={"hold_id": hold.id, "appeal_id": appeal.id},
        )
        return Response(
            self.get_serializer(appeal).data,
            status=status.HTTP_201_CREATED,
        )


class SettlementHoldAppealDetailAPIView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SettlementHoldAppealSerializer
    queryset = SettlementHoldAppeal.objects.select_related(
        "hold", "submitted_by", "reviewed_by"
    )

    def retrieve(self, request, *args, **kwargs):
        appeal = self.get_object()
        if (
            getattr(request.user, "role", None) != "SUPERADMIN"
            and appeal.submitted_by_id != request.user.id
        ):
            return Response({"message": "You cannot view this appeal."}, status=403)
        return Response(self.get_serializer(appeal).data)

    def update(self, request, *args, **kwargs):
        if getattr(request.user, "role", None) != "SUPERADMIN":
            return Response(
                {"message": "Only SuperAdmin reviewers can update appeals."},
                status=status.HTTP_403_FORBIDDEN,
            )
        appeal = self.get_object()
        serializer = SettlementHoldAppealReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        appeal.status = serializer.validated_data["status"]
        appeal.response = serializer.validated_data.get("response", "")
        appeal.reviewed_by = request.user
        appeal.reviewed_at = timezone.now()
        appeal.save(
            update_fields=[
                "status",
                "response",
                "reviewed_by",
                "reviewed_at",
                "updated_at",
            ]
        )
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            target=appeal,
            message=f"Settlement hold appeal #{appeal.id} was reviewed.",
            metadata={"hold_id": appeal.hold_id, "appeal_id": appeal.id, "status": appeal.status},
        )
        if appeal.submitted_by:
            from apps.notifications.services import create_notification

            create_notification(
                recipient=appeal.submitted_by,
                notification_type=Notification.NotificationType.GENERAL,
                title="Settlement hold appeal updated",
                message=(
                    f"Your settlement hold appeal is now "
                    f"{appeal.get_status_display()}."
                ),
                target=appeal,
                target_url="/notifications",
                metadata={"hold_id": appeal.hold_id, "appeal_id": appeal.id},
            )
        return Response(self.get_serializer(appeal).data)


class FraudRuleListAPIView(generics.ListAPIView):
    serializer_class = FraudRuleSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    pagination_class = None

    def get_queryset(self):
        ensure_default_fraud_rules()
        return FraudRule.objects.select_related("updated_by").all()


class FraudRuleDetailAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = FraudRuleSerializer
    permission_classes = [IsSuperAdmin, IsAdminStepUp]
    queryset = FraudRule.objects.select_related("updated_by").all()

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)
        create_audit_log(
            request=self.request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            target=self.get_object(),
            message=f"Fraud rule {self.get_object().rule_code} was updated.",
            metadata={
                "rule_code": self.get_object().rule_code,
                "enabled": self.get_object().enabled,
                "updated_by": self.request.user.email,
            },
        )


class FraudCaseNoteListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_alert(self):
        return generics.get_object_or_404(FraudAlert, pk=self.kwargs["alert_id"])

    def get_queryset(self):
        return FraudCaseNote.objects.filter(alert_id=self.kwargs["alert_id"]).select_related(
            "author"
        )

    def get_serializer_class(self):
        return FraudCaseNoteCreateSerializer if self.request.method == "POST" else FraudCaseNoteSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        note = serializer.save(alert=self.get_alert(), author=request.user)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            target=note,
            message=f"A case note was added to fraud alert #{note.alert_id}.",
            metadata={
                "alert_id": note.alert_id,
                "note_id": note.id,
                "is_internal": note.is_internal,
            },
        )
        return Response(
            FraudCaseNoteSerializer(note).data,
            status=status.HTTP_201_CREATED,
        )


class FraudAppealListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_alert(self):
        return generics.get_object_or_404(
            FraudAlert.objects.select_related("user"),
            pk=self.kwargs["alert_id"],
        )

    def get_queryset(self):
        queryset = FraudAppeal.objects.filter(
            alert_id=self.kwargs["alert_id"]
        ).select_related("submitted_by", "reviewed_by")
        if getattr(self.request.user, "role", None) == "SUPERADMIN":
            return queryset
        return queryset.filter(submitted_by=self.request.user)

    def get_serializer_class(self):
        return FraudAppealSerializer

    def create(self, request, *args, **kwargs):
        alert = self.get_alert()
        is_superadmin = getattr(request.user, "role", None) == "SUPERADMIN"
        if not is_superadmin and alert.user_id != request.user.id:
            return Response(
                {"message": "Only the alert owner can submit an appeal."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        appeal = serializer.save(alert=alert, submitted_by=request.user)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            target=appeal,
            message=f"An appeal was submitted for fraud alert #{alert.id}.",
            metadata={"alert_id": alert.id, "appeal_id": appeal.id},
        )
        notify_superadmins(
            notification_type=Notification.NotificationType.GENERAL,
            title="Fraud alert appeal submitted",
            message=f"A new appeal was submitted for fraud alert #{alert.id}.",
            target_url="/superadmin/fraud",
            metadata={"alert_id": alert.id, "appeal_id": appeal.id},
        )
        return Response(
            FraudAppealSerializer(appeal).data,
            status=status.HTTP_201_CREATED,
        )


class FraudAppealDetailAPIView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = FraudAppealSerializer
    queryset = FraudAppeal.objects.select_related(
        "alert", "submitted_by", "reviewed_by"
    ).all()

    def retrieve(self, request, *args, **kwargs):
        appeal = self.get_object()
        is_superadmin = getattr(request.user, "role", None) == "SUPERADMIN"
        if not is_superadmin and appeal.submitted_by_id != request.user.id:
            return Response({"message": "You cannot view this appeal."}, status=403)
        return Response(self.get_serializer(appeal).data)

    def update(self, request, *args, **kwargs):
        if getattr(request.user, "role", None) != "SUPERADMIN":
            return Response(
                {"message": "Only SuperAdmin reviewers can update appeals."},
                status=status.HTTP_403_FORBIDDEN,
            )
        appeal = self.get_object()
        serializer = FraudAppealReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        appeal.status = serializer.validated_data["status"]
        appeal.response = serializer.validated_data.get("response", "")
        appeal.reviewed_by = request.user
        appeal.reviewed_at = timezone.now()
        appeal.save(
            update_fields=[
                "status",
                "response",
                "reviewed_by",
                "reviewed_at",
                "updated_at",
            ]
        )
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            target=appeal,
            message=f"Fraud appeal #{appeal.id} was reviewed.",
            metadata={
                "alert_id": appeal.alert_id,
                "appeal_id": appeal.id,
                "status": appeal.status,
            },
        )
        if appeal.submitted_by:
            from apps.notifications.services import create_notification

            create_notification(
                recipient=appeal.submitted_by,
                notification_type=Notification.NotificationType.GENERAL,
                title="Fraud appeal updated",
                message=f"Your appeal for fraud alert #{appeal.alert_id} is now {appeal.get_status_display()}.",
                target_url="/notifications",
                metadata={"alert_id": appeal.alert_id, "appeal_id": appeal.id},
            )
        return Response(FraudAppealSerializer(appeal).data)
