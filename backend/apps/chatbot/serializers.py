from rest_framework import serializers

from apps.business_support.models import SupportTicket


class ChatbotAskSerializer(serializers.Serializer):
    message = serializers.CharField(min_length=1, max_length=1000)
    create_ticket = serializers.BooleanField(default=False)
    ticket_category = serializers.ChoiceField(
        choices=SupportTicket.Category.choices,
        default=SupportTicket.Category.OTHER,
    )
    ticket_priority = serializers.ChoiceField(
        choices=SupportTicket.Priority.choices,
        default=SupportTicket.Priority.MEDIUM,
    )

    def validate_message(self, value):
        return " ".join(value.strip().split())
