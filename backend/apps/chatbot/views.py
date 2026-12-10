from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.business_support.models import SupportTicket
from apps.common.permissions import IsSuperAdmin

from .serializers import ChatbotAskSerializer, ChatbotKnowledgeEntrySerializer
from .models import ChatbotKnowledgeEntry
from .services import answer_message


class ChatbotAskAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChatbotAskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data
        result = answer_message(
            validated["message"],
            language=validated.get("language", "EN"),
        )
        ticket = None

        if validated["create_ticket"]:
            ticket_category = validated["ticket_category"]
            if ticket_category == SupportTicket.Category.OTHER:
                ticket_category = result.get("escalation_category", ticket_category)
                ticket_category = {
                    "PAYMENTS": SupportTicket.Category.PAYMENT,
                    "REFUNDS": SupportTicket.Category.PAYMENT,
                    "TAX_RECEIPTS": SupportTicket.Category.DOCUMENT,
                    "FCRA": SupportTicket.Category.CHARITY,
                    "PRIVACY_RIGHTS": SupportTicket.Category.ACCOUNT,
                }.get(result["intent"], ticket_category)
            ticket = SupportTicket.objects.create(
                requester=request.user,
                category=ticket_category,
                priority=validated["ticket_priority"],
                subject=f"Chatbot escalation: {result['intent'].replace('_', ' ').title()}",
                description=(
                    "This ticket was created from the HopeLedger support chatbot.\n\n"
                    f"User message:\n{validated['message']}\n\n"
                    f"Assistant intent: {result['intent']}"
                ),
            )
            create_audit_log(
                request=request,
                target=ticket,
                action_type=AuditLog.ActionType.OTHER,
                severity=AuditLog.Severity.MEDIUM,
                message=f"Chatbot escalation created support ticket #{ticket.id}.",
                metadata={"ticket_id": ticket.id, "intent": result["intent"]},
            )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.LOW,
            target_model="Chatbot",
            target_display=result["intent"],
            message="Support chatbot was used.",
            metadata={"intent": result["intent"], "escalated": bool(ticket)},
        )

        result["ticket_id"] = ticket.id if ticket else None
        if ticket:
            result["reply"] = (
                f"I created support ticket #{ticket.id}. A support reviewer can continue from the Support center. "
                "Do not share passwords, OTPs, or full payment credentials."
            )
        return Response(result, status=status.HTTP_201_CREATED if ticket else status.HTTP_200_OK)


class AdminChatbotKnowledgeListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ChatbotKnowledgeEntrySerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    queryset = ChatbotKnowledgeEntry.objects.select_related("published_by").all()


class AdminChatbotKnowledgeUpdateAPIView(generics.UpdateAPIView):
    serializer_class = ChatbotKnowledgeEntrySerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    queryset = ChatbotKnowledgeEntry.objects.select_related("published_by").all()


class AdminChatbotKnowledgePublishAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        from django.db import transaction
        from django.utils import timezone

        entry = generics.get_object_or_404(ChatbotKnowledgeEntry, pk=pk)
        with transaction.atomic():
            ChatbotKnowledgeEntry.objects.filter(
                intent=entry.intent,
                status=ChatbotKnowledgeEntry.Status.PUBLISHED,
            ).exclude(pk=entry.pk).update(status=ChatbotKnowledgeEntry.Status.ARCHIVED)
            entry.status = ChatbotKnowledgeEntry.Status.PUBLISHED
            entry.published_at = timezone.now()
            entry.published_by = request.user
            entry.save(update_fields=["status", "published_at", "published_by", "updated_at"])

        create_audit_log(
            request=request,
            target=entry,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Chatbot knowledge entry {entry.intent} v{entry.version} was published.",
            metadata={"entry_id": entry.id, "intent": entry.intent, "version": entry.version},
        )
        return Response(ChatbotKnowledgeEntrySerializer(entry).data, status=status.HTTP_200_OK)
