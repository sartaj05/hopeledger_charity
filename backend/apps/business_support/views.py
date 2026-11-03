from django.utils import timezone
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.common.permissions import IsSuperAdmin

from .models import SupportTicket


class SupportTicketSerializer(serializers.ModelSerializer):
    requester_email = serializers.EmailField(source="requester.email", read_only=True)
    assigned_to_email = serializers.EmailField(source="assigned_to.email", read_only=True)

    class Meta:
        model = SupportTicket
        fields = (
            "id",
            "requester",
            "requester_email",
            "assigned_to",
            "assigned_to_email",
            "category",
            "subject",
            "description",
            "priority",
            "status",
            "resolution_note",
            "resolved_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "requester",
            "requester_email",
            "assigned_to",
            "assigned_to_email",
            "status",
            "resolution_note",
            "resolved_at",
            "created_at",
            "updated_at",
        )


class AdminSupportTicketUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = ("status", "priority", "resolution_note")


class MySupportTicketListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SupportTicket.objects.filter(requester=self.request.user).select_related(
            "requester", "assigned_to"
        )

    def perform_create(self, serializer):
        ticket = serializer.save(requester=self.request.user)
        create_audit_log(
            request=self.request,
            target=ticket,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Support ticket '{ticket.subject}' was created.",
            metadata={"ticket_id": ticket.id, "category": ticket.category},
        )


class MySupportTicketDetailAPIView(generics.RetrieveAPIView):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SupportTicket.objects.filter(requester=self.request.user).select_related(
            "requester", "assigned_to"
        )


class AdminSupportTicketListAPIView(generics.ListAPIView):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        queryset = SupportTicket.objects.select_related("requester", "assigned_to")
        status_filter = self.request.query_params.get("status", "").strip()
        category = self.request.query_params.get("category", "").strip()

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if category:
            queryset = queryset.filter(category=category)

        return queryset


class AdminSupportTicketUpdateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def patch(self, request, pk):
        ticket = generics.get_object_or_404(SupportTicket, pk=pk)
        serializer = AdminSupportTicketUpdateSerializer(
            ticket,
            data=request.data,
            partial=True,
        )

        if "status" in request.data:
            allowed_statuses = {value for value, _label in SupportTicket.Status.choices}
            if request.data["status"] not in allowed_statuses:
                return Response(
                    {"message": "Invalid support ticket status."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        serializer.is_valid(raise_exception=True)
        ticket = serializer.save(
            assigned_to=request.user,
            resolved_at=(
                timezone.now()
                if request.data.get("status") in {
                    SupportTicket.Status.RESOLVED,
                    SupportTicket.Status.CLOSED,
                }
                else ticket.resolved_at
            ),
        )

        create_audit_log(
            request=request,
            target=ticket,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Support ticket '{ticket.subject}' was updated.",
            metadata={"ticket_id": ticket.id, "status": ticket.status},
        )

        return Response(SupportTicketSerializer(ticket).data)
