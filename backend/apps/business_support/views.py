from django.utils import timezone
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema_field

from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.common.permissions import IsSuperAdmin

from apps.accounts.models import User

from .models import SupportTicket, SupportTicketMessage


class SupportTicketSerializer(serializers.ModelSerializer):
    requester_email = serializers.EmailField(source="requester.email", read_only=True)
    assigned_to_email = serializers.EmailField(source="assigned_to.email", read_only=True)
    messages = serializers.SerializerMethodField()
    sla_status = serializers.CharField(read_only=True)
    is_overdue = serializers.SerializerMethodField()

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
            "sla_due_at",
            "first_response_at",
            "escalated_at",
            "escalation_level",
            "sla_status",
            "is_overdue",
            "created_at",
            "updated_at",
            "messages",
        )
        read_only_fields = (
            "id", "requester", "requester_email", "assigned_to", "assigned_to_email",
            "status", "resolution_note", "resolved_at", "sla_due_at", "first_response_at",
            "escalated_at", "escalation_level", "created_at", "updated_at",
        )

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_messages(self, obj):
        return SupportTicketMessageSerializer(
            obj.messages.all(), many=True, context=self.context
        ).data

    @extend_schema_field(bool)
    def get_is_overdue(self, obj) -> bool:
        return obj.sla_status in {"BREACHED", "ESCALATED"}


class SupportTicketMessageSerializer(serializers.ModelSerializer):
    author_email = serializers.EmailField(source="author.email", read_only=True)

    class Meta:
        model = SupportTicketMessage
        fields = ("id", "ticket", "author", "author_email", "body", "created_at", "updated_at")
        read_only_fields = ("id", "ticket", "author", "author_email", "created_at", "updated_at")


class AdminSupportTicketUpdateSerializer(serializers.ModelSerializer):
    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(
            role__in=[User.UserRole.SUPERADMIN, User.UserRole.VERIFICATION_OFFICER]
        ),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = SupportTicket
        fields = ("status", "priority", "resolution_note", "assigned_to")


class SupportTicketReplySerializer(serializers.Serializer):
    body = serializers.CharField(min_length=1, max_length=5000)


class MySupportTicketListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "support"

    def get_queryset(self):
        return SupportTicket.objects.filter(requester=self.request.user).select_related(
            "requester", "assigned_to"
        ).prefetch_related("messages__author")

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
        ).prefetch_related("messages__author")


class AdminSupportTicketListAPIView(generics.ListAPIView):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        queryset = SupportTicket.objects.select_related("requester", "assigned_to").prefetch_related("messages__author")
        status_filter = self.request.query_params.get("status", "").strip()
        category = self.request.query_params.get("category", "").strip()
        sla_status = self.request.query_params.get("sla_status", "").strip().upper()
        assigned_to = self.request.query_params.get("assigned_to", "").strip()

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if category:
            queryset = queryset.filter(category=category)
        if assigned_to:
            queryset = queryset.filter(assigned_to_id=assigned_to)
        if sla_status == "BREACHED":
            queryset = queryset.filter(
                sla_due_at__lte=timezone.now(),
                status__in=[SupportTicket.Status.OPEN, SupportTicket.Status.IN_PROGRESS],
            )
        elif sla_status == "ESCALATED":
            queryset = queryset.filter(escalated_at__isnull=False)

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
        save_kwargs = {
            "assigned_to": serializer.validated_data.get("assigned_to", request.user),
            "resolved_at": (
                timezone.now()
                if request.data.get("status") in {
                    SupportTicket.Status.RESOLVED,
                    SupportTicket.Status.CLOSED,
                }
                else ticket.resolved_at
            ),
        }
        if "priority" in request.data and ticket.status in {
            SupportTicket.Status.OPEN,
            SupportTicket.Status.IN_PROGRESS,
        }:
            save_kwargs["sla_due_at"] = ticket.calculate_sla_due_at(
                base=ticket.created_at or timezone.now(),
            )
        ticket = serializer.save(**save_kwargs)

        create_audit_log(
            request=request,
            target=ticket,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Support ticket '{ticket.subject}' was updated.",
            metadata={"ticket_id": ticket.id, "status": ticket.status},
        )

        return Response(SupportTicketSerializer(ticket).data)


class SupportTicketReplyAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        ticket = generics.get_object_or_404(SupportTicket, pk=pk)
        is_admin = getattr(request.user, "role", None) in {"SUPERADMIN", "VERIFICATION_OFFICER"}
        if ticket.requester_id != request.user.id and not is_admin:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You do not have permission to reply to this ticket.")

        serializer = SupportTicketReplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reply = SupportTicketMessage.objects.create(
            ticket=ticket,
            author=request.user,
            body=serializer.validated_data["body"],
        )
        if is_admin and not ticket.first_response_at:
            ticket.first_response_at = timezone.now()
            if ticket.status == SupportTicket.Status.OPEN:
                ticket.status = SupportTicket.Status.IN_PROGRESS
            ticket.save(update_fields=["first_response_at", "status", "updated_at"])
        create_audit_log(
            request=request,
            target=ticket,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"Support ticket #{ticket.id} received a reply.",
            metadata={"ticket_id": ticket.id, "message_id": reply.id},
        )
        return Response(
            SupportTicketMessageSerializer(reply).data,
            status=status.HTTP_201_CREATED,
        )


class AdminGrievanceSLAReportAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        now = timezone.now()
        tickets = list(
            SupportTicket.objects.select_related("requester", "assigned_to")
        )
        open_tickets = [
            ticket
            for ticket in tickets
            if ticket.status in {SupportTicket.Status.OPEN, SupportTicket.Status.IN_PROGRESS}
        ]
        overdue = [
            ticket
            for ticket in open_tickets
            if ticket.sla_status in {"BREACHED", "ESCALATED"}
        ]
        return Response(
            {
                "generated_at": now,
                "summary": {
                    "total": len(tickets),
                    "open": sum(ticket.status == SupportTicket.Status.OPEN for ticket in tickets),
                    "in_progress": sum(ticket.status == SupportTicket.Status.IN_PROGRESS for ticket in tickets),
                    "resolved": sum(
                        ticket.status
                        in {SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED}
                        for ticket in tickets
                    ),
                    "breached": sum(ticket.sla_status == "BREACHED" for ticket in open_tickets),
                    "escalated": sum(ticket.sla_status == "ESCALATED" for ticket in open_tickets),
                },
                "officers": list(
                    User.objects.filter(
                        role__in=[User.UserRole.SUPERADMIN, User.UserRole.VERIFICATION_OFFICER],
                        is_active=True,
                        is_blocked=False,
                    ).values("id", "email", "role")
                ),
                "overdue": SupportTicketSerializer(overdue, many=True).data,
            },
            status=status.HTTP_200_OK,
        )
