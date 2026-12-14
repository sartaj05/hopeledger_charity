import mimetypes

from django.db.models import Q, Sum
from django.http import FileResponse
from django.utils import timezone

from rest_framework import generics, permissions, serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, extend_schema_view

from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.common.permissions import IsSuperAdmin, IsVerificationOfficerOrSuperAdmin
from apps.notifications.models import Notification
from apps.notifications.services import create_notification, notify_superadmins

from .models import HelpRequest, HelpRequestDocument
from .serializers import (
    HelpRequestCreateSerializer,
    HelpRequestDetailSerializer,
    HelpRequestDocumentSerializer,
    HelpRequestDocumentUploadSerializer,
    HelpRequestListSerializer,
    HelpRequestRejectionSerializer,
    HelpRequestVerificationSerializer,
)


def get_help_request_pending_queryset():
    return HelpRequest.objects.filter(
        verification_status=HelpRequest.VerificationStatus.PENDING,
        is_blocked=False,
    )


def get_help_request_verified_queryset():
    return HelpRequest.objects.filter(
        verification_status=HelpRequest.VerificationStatus.VERIFIED,
        is_public=True,
        is_blocked=False,
    )


def get_help_request_rejected_queryset():
    return HelpRequest.objects.filter(
        verification_status=HelpRequest.VerificationStatus.REJECTED,
    )


def set_help_request_verified(help_request, request):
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


def set_help_request_rejected(help_request, rejection_reason):
    help_request.verification_status = HelpRequest.VerificationStatus.REJECTED
    help_request.is_public = False
    help_request.is_blocked = False
    help_request.rejection_reason = rejection_reason

    help_request.save(
        update_fields=[
            "verification_status",
            "is_public",
            "is_blocked",
            "rejection_reason",
            "updated_at",
        ]
    )


def set_help_request_blocked(help_request):
    help_request.is_blocked = True
    help_request.is_public = False

    help_request.save(
        update_fields=[
            "is_blocked",
            "is_public",
            "updated_at",
        ]
    )


class HelpRequestCreateListAPIView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "submission"

    def get_serializer_class(self):
        if self.request.method == "POST":
            return HelpRequestCreateSerializer

        return HelpRequestListSerializer

    def get_queryset(self):
        return HelpRequest.objects.filter(
            requester=self.request.user
        ).prefetch_related("documents").order_by("-created_at")

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="HelpRequest",
            target_display="My help request list",
            message="User help request list was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data)},
        )
        return response

    def perform_create(self, serializer):
        help_request = serializer.save()

        create_audit_log(
            request=self.request,
            target=help_request,
            action_type=AuditLog.ActionType.HELP_REQUEST_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Help request '{help_request.title}' was created.",
            metadata={
                "help_request_id": help_request.id,
                "requester_id": self.request.user.id,
                "required_amount": str(help_request.required_amount),
            },
        )

        notify_superadmins(
            notification_type=Notification.NotificationType.GENERAL,
            title="New help request pending verification",
            message=(
                f"{help_request.full_name} submitted help request "
                f"'{help_request.title}'."
            ),
            target=help_request,
            target_url="/superadmin/help-requests",
            metadata={
                "help_request_id": help_request.id,
                "requester_id": self.request.user.id,
                "requester_email": self.request.user.email,
                "required_amount": str(help_request.required_amount),
            },
        )


class MyHelpRequestListAPIView(generics.ListAPIView):
    serializer_class = HelpRequestListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return HelpRequest.objects.filter(
            requester=self.request.user
        ).prefetch_related("documents").order_by("-created_at")

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="HelpRequest",
            target_display="My help request list",
            message="User help request list was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data)},
        )
        return response


class MyHelpRequestDetailAPIView(generics.RetrieveAPIView):
    serializer_class = HelpRequestDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return HelpRequest.objects.filter(requester=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        help_request = self.get_object()
        create_audit_log(
            request=request,
            target=help_request,
            action_type=AuditLog.ActionType.HELP_REQUEST_DETAIL_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Help request '{help_request.title}' was viewed.",
            metadata={"help_request_id": help_request.id},
        )
        return response


class CloseMyHelpRequestAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        help_request = generics.get_object_or_404(
            HelpRequest,
            pk=pk,
            requester=request.user,
        )
        if help_request.verification_status == HelpRequest.VerificationStatus.CLOSED:
            return Response(
                {"message": "This help request is already closed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        help_request.verification_status = HelpRequest.VerificationStatus.CLOSED
        help_request.is_public = False
        help_request.save(
            update_fields=["verification_status", "is_public", "updated_at"]
        )
        create_audit_log(
            request=request,
            target=help_request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Help request '{help_request.title}' was closed by its requester.",
            metadata={
                "event": "HELP_REQUEST_CLOSED_BY_REQUESTER",
                "help_request_id": help_request.id,
                "received_amount": str(help_request.received_amount),
            },
        )
        notify_superadmins(
            notification_type=Notification.NotificationType.GENERAL,
            title="Help request closed by requester",
            message=f"Help request '{help_request.title}' is no longer accepting donations.",
            target=help_request,
            target_url="/superadmin/help-requests",
            metadata={"help_request_id": help_request.id},
        )
        return Response(
            {"message": "Help request closed successfully."},
            status=status.HTTP_200_OK,
        )


class PublicVerifiedHelpRequestListAPIView(generics.ListAPIView):
    serializer_class = HelpRequestListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = get_help_request_verified_queryset()

        search = (self.request.query_params.get("search") or self.request.query_params.get("q") or "").strip()
        category = self.request.query_params.get("category", "").strip()
        state = self.request.query_params.get("state", "").strip()
        urgent = self.request.query_params.get("urgent", "").strip().lower()
        ordering = self.request.query_params.get("ordering", "newest").strip().lower()

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(full_name__icontains=search)
                | Q(reason__icontains=search)
                | Q(city__icontains=search)
                | Q(state__icontains=search)
            )

        if category:
            queryset = queryset.filter(category=category)
        if state:
            queryset = queryset.filter(state__iexact=state)
        if urgent in {"true", "1", "yes"}:
            queryset = queryset.filter(is_urgent=True)
        elif urgent in {"false", "0", "no"}:
            queryset = queryset.filter(is_urgent=False)

        ordering_map = {
            "newest": "-created_at",
            "oldest": "created_at",
            "urgent": "-is_urgent",
            "amount": "-required_amount",
        }
        return queryset.order_by(ordering_map.get(ordering, "-created_at"))

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="HelpRequest",
            target_display="Public verified help request list",
            message="Public verified help request list was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data), "public_view": True},
        )
        return response


class PublicVerifiedHelpRequestDetailAPIView(generics.RetrieveAPIView):
    serializer_class = HelpRequestDetailSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return get_help_request_verified_queryset()

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        help_request = self.get_object()
        create_audit_log(
            request=request,
            target=help_request,
            action_type=AuditLog.ActionType.HELP_REQUEST_DETAIL_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Public help request '{help_request.title}' was viewed.",
            metadata={"help_request_id": help_request.id, "public_view": True},
        )
        return response


# Backward-compatible aliases, because route names already changed once.
PublicHelpRequestListAPIView = PublicVerifiedHelpRequestListAPIView
PublicHelpRequestDetailAPIView = PublicVerifiedHelpRequestDetailAPIView


class HelpRequestDocumentUploadAPIView(generics.CreateAPIView):
    serializer_class = HelpRequestDocumentUploadSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "upload"

    def create(self, request, *args, **kwargs):
        try:
            return super().create(request, *args, **kwargs)
        except serializers.ValidationError as exc:
            create_audit_log(
                request=request,
                action_type=AuditLog.ActionType.DOCUMENT_UPLOAD_FAILED,
                severity=AuditLog.Severity.MEDIUM,
                target_model="HelpRequestDocument",
                target_display=f"Help request {kwargs.get('pk')}",
                message="Help request document upload failed validation.",
                metadata={
                    "help_request_id": kwargs.get("pk"),
                    "error_type": exc.__class__.__name__,
                },
            )
            raise

    def perform_create(self, serializer):
        help_request_id = self.kwargs.get("pk")

        help_request = generics.get_object_or_404(
            HelpRequest,
            id=help_request_id,
            requester=self.request.user,
        )

        document = serializer.save(
            help_request=help_request,
            uploaded_by=self.request.user,
        )

        create_audit_log(
            request=self.request,
            target=document,
            action_type=AuditLog.ActionType.DOCUMENT_UPLOADED,
            severity=AuditLog.Severity.MEDIUM,
            message=f"A supporting document was uploaded for help request {help_request.id}.",
            metadata={
                "help_request_id": help_request.id,
                "document_id": document.id,
                "document_type": document.document_type,
            },
        )


class VerifyHelpRequestDocumentAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def post(self, request, pk, document_id):
        help_request = generics.get_object_or_404(HelpRequest, pk=pk)
        document = generics.get_object_or_404(
            HelpRequestDocument,
            pk=document_id,
            help_request=help_request,
        )

        if not document.is_verified:
            document.is_verified = True
            document.save(update_fields=["is_verified", "updated_at"])
            create_audit_log(
                request=request,
                target=document,
                action_type=AuditLog.ActionType.DOCUMENT_VERIFIED,
                severity=AuditLog.Severity.MEDIUM,
                message=f"Supporting document for help request {help_request.id} was verified.",
                metadata={
                    "help_request_id": help_request.id,
                    "document_id": document.id,
                    "document_type": document.document_type,
                },
            )

        return Response(
            {
                "message": "Supporting document verified successfully.",
                "document": HelpRequestDocumentSerializer(document).data,
            },
            status=status.HTTP_200_OK,
        )


class HelpRequestDocumentListAPIView(generics.ListAPIView):
    serializer_class = HelpRequestDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        help_request_id = self.kwargs.get("pk") or self.kwargs.get("request_id")

        help_request = generics.get_object_or_404(
            HelpRequest,
            id=help_request_id,
        )

        is_owner = help_request.requester == self.request.user
        is_superadmin = (
            self.request.user.is_authenticated
            and getattr(self.request.user, "role", None) == "SUPERADMIN"
        )

        if not is_owner and not is_superadmin:
            raise PermissionDenied(
                "You do not have permission to view these documents."
            )

        return HelpRequestDocument.objects.filter(
            help_request=help_request
        ).order_by("-created_at")

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        request_id = self.kwargs.get("pk") or self.kwargs.get("request_id")
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.DOCUMENT_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="HelpRequestDocument",
            target_display=f"Documents for help request {request_id}",
            message="Help request document list was viewed.",
            metadata={"help_request_id": request_id},
        )
        return response


class HelpRequestDocumentDownloadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk, document_id):
        help_request = generics.get_object_or_404(HelpRequest, pk=pk)
        is_owner = help_request.requester_id == request.user.id
        is_reviewer = getattr(request.user, "role", None) in {
            "SUPERADMIN",
            "VERIFICATION_OFFICER",
        }

        if not is_owner and not is_reviewer:
            raise PermissionDenied(
                "You do not have permission to download this document."
            )

        document = generics.get_object_or_404(
            HelpRequestDocument,
            pk=document_id,
            help_request=help_request,
        )
        filename = document.file.name.rsplit("/", 1)[-1]
        content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

        create_audit_log(
            request=request,
            target=document,
            action_type=AuditLog.ActionType.DOCUMENT_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Supporting document {document.id} was downloaded.",
            metadata={"help_request_id": help_request.id, "document_id": document.id},
        )

        return FileResponse(
            document.file.open("rb"),
            as_attachment=True,
            filename=filename,
            content_type=content_type,
        )


@extend_schema_view(get=extend_schema(operation_id="superadmin_help_request_summary"))
class SuperAdminHelpRequestListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get(self, request):
        help_requests = HelpRequest.objects.select_related("requester").order_by(
            "-created_at"
        )

        pending = get_help_request_pending_queryset().select_related(
            "requester"
        ).order_by("-created_at")

        verified = HelpRequest.objects.filter(
            verification_status=HelpRequest.VerificationStatus.VERIFIED
        ).select_related("requester").order_by("-updated_at")

        rejected = get_help_request_rejected_queryset().select_related(
            "requester"
        ).order_by("-updated_at")

        blocked_count = HelpRequest.objects.filter(is_blocked=True).count()

        response = Response(
            {
                "message": "Help request records loaded successfully.",
                "summary": {
                    "total_count": help_requests.count(),
                    "pending_count": pending.count(),
                    "verified_count": verified.count(),
                    "rejected_count": rejected.count(),
                    "blocked_count": blocked_count,
                },
                "pending": HelpRequestListSerializer(pending, many=True).data,
                "verified": HelpRequestListSerializer(verified, many=True).data,
                "rejected": HelpRequestListSerializer(rejected, many=True).data,
            },
            status=status.HTTP_200_OK,
        )
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="HelpRequest",
            target_display="SuperAdmin help request list",
            message="SuperAdmin help request list was viewed.",
            metadata={"result_count": help_requests.count(), "admin_view": True},
        )
        return response


class PendingHelpRequestListAPIView(generics.ListAPIView):
    serializer_class = HelpRequestListSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get_queryset(self):
        return get_help_request_pending_queryset().select_related(
            "requester"
        ).order_by("-created_at")

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="HelpRequest",
            target_display="Pending help request list",
            message="Pending help request list was viewed.",
            metadata={"result_count": len(response.data.get("results", [])) if isinstance(response.data, dict) else len(response.data), "admin_view": True},
        )
        return response


@extend_schema_view(get=extend_schema(operation_id="superadmin_help_request_detail"))
class SuperAdminHelpRequestDetailAPIView(generics.RetrieveAPIView):
    serializer_class = HelpRequestDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    queryset = HelpRequest.objects.select_related(
        "requester",
        "verified_by",
    ).prefetch_related("documents").all()

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        help_request = self.get_object()
        create_audit_log(
            request=request,
            target=help_request,
            action_type=AuditLog.ActionType.HELP_REQUEST_DETAIL_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"SuperAdmin viewed help request '{help_request.title}'.",
            metadata={"help_request_id": help_request.id, "admin_view": True},
        )
        return response


class VerifyHelpRequestAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def post(self, request, pk):
        serializer = HelpRequestVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        help_request = generics.get_object_or_404(
            HelpRequest.objects.select_related("requester"),
            pk=pk,
        )

        if help_request.verification_status == HelpRequest.VerificationStatus.VERIFIED:
            return Response(
                {"message": "This help request is already verified."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        documents = help_request.documents.all()
        if not documents.exists():
            return Response(
                {"message": "At least one supporting document is required before approval."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if documents.filter(is_verified=False).exists():
            return Response(
                {"message": "All uploaded supporting documents must be verified before approval."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        set_help_request_verified(help_request, request)

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_APPROVED,
            severity=AuditLog.Severity.MEDIUM,
            target=help_request,
            message=f"Help request '{help_request.title}' was verified.",
            metadata={
                "help_request_id": help_request.id,
                "requester_id": help_request.requester_id,
                "required_amount": str(help_request.required_amount),
                "note": serializer.validated_data.get("note", ""),
            },
        )

        create_notification(
            recipient=help_request.requester,
            notification_type=Notification.NotificationType.HELP_REQUEST_APPROVED,
            title="Help request verified",
            message=(
                f"Your help request '{help_request.title}' has been verified "
                "and is now public."
            ),
            target=help_request,
            target_url="/user/help-requests",
            metadata={
                "help_request_id": help_request.id,
                "required_amount": str(help_request.required_amount),
                "note": serializer.validated_data.get("note", ""),
            },
        )

        return Response(
            {
                "message": "Help request verified successfully.",
                "help_request": HelpRequestDetailSerializer(help_request).data,
            },
            status=status.HTTP_200_OK,
        )


class RejectHelpRequestAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def post(self, request, pk):
        serializer = HelpRequestRejectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        help_request = generics.get_object_or_404(
            HelpRequest.objects.select_related("requester"),
            pk=pk,
        )

        rejection_reason = serializer.validated_data["rejection_reason"]

        set_help_request_rejected(help_request, rejection_reason)

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_REJECTED,
            severity=AuditLog.Severity.HIGH,
            target=help_request,
            message=f"Help request '{help_request.title}' was rejected.",
            metadata={
                "help_request_id": help_request.id,
                "requester_id": help_request.requester_id,
                "rejection_reason": rejection_reason,
            },
        )

        create_notification(
            recipient=help_request.requester,
            notification_type=Notification.NotificationType.HELP_REQUEST_REJECTED,
            title="Help request rejected",
            message=rejection_reason,
            target=help_request,
            target_url="/user/help-requests",
            metadata={
                "help_request_id": help_request.id,
                "rejection_reason": rejection_reason,
            },
        )

        return Response(
            {
                "message": "Help request rejected successfully.",
                "help_request": HelpRequestDetailSerializer(help_request).data,
            },
            status=status.HTTP_200_OK,
        )


class BlockHelpRequestAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        help_request = generics.get_object_or_404(
            HelpRequest.objects.select_related("requester"),
            pk=pk,
        )

        set_help_request_blocked(help_request)

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_REJECTED,
            severity=AuditLog.Severity.HIGH,
            target=help_request,
            message=f"Help request '{help_request.title}' was blocked.",
            metadata={
                "help_request_id": help_request.id,
                "requester_id": help_request.requester_id,
            },
        )

        create_notification(
            recipient=help_request.requester,
            notification_type=Notification.NotificationType.SYSTEM_ALERT,
            title="Help request blocked",
            message=f"Your help request '{help_request.title}' has been blocked.",
            target=help_request,
            target_url="/user/help-requests",
            metadata={
                "help_request_id": help_request.id,
            },
        )

        return Response(
            {
                "message": "Help request blocked successfully.",
                "help_request": HelpRequestDetailSerializer(help_request).data,
            },
            status=status.HTTP_200_OK,
        )


class HelpRequestStatsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_STATS_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="HelpRequest",
            target_display="Help request statistics",
            message="Help request statistics were viewed.",
        )
        total_required = HelpRequest.objects.aggregate(
            total=Sum("required_amount")
        )["total"] or 0

        total_received = HelpRequest.objects.aggregate(
            total=Sum("received_amount")
        )["total"] or 0

        data = {
            "total_help_requests": HelpRequest.objects.count(),
            "pending_help_requests": get_help_request_pending_queryset().count(),
            "verified_help_requests": HelpRequest.objects.filter(
                verification_status=HelpRequest.VerificationStatus.VERIFIED
            ).count(),
            "rejected_help_requests": get_help_request_rejected_queryset().count(),
            "blocked_help_requests": HelpRequest.objects.filter(
                is_blocked=True
            ).count(),
            "total_required_amount": total_required,
            "total_received_amount": total_received,
        }

        return Response(
            {
                "message": "Help request stats loaded successfully.",
                "stats": data,
            },
            status=status.HTTP_200_OK,
        )
