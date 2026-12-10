from rest_framework import serializers

from apps.business_support.models import SupportTicket

from .models import ChatbotKnowledgeEntry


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
    language = serializers.ChoiceField(choices=("EN", "HI"), default="EN")

    def validate_message(self, value):
        return " ".join(value.strip().split())


class ChatbotKnowledgeEntrySerializer(serializers.ModelSerializer):
    published_by_email = serializers.EmailField(source="published_by.email", read_only=True)

    class Meta:
        model = ChatbotKnowledgeEntry
        fields = (
            "id",
            "intent",
            "version",
            "trigger_keywords",
            "response_english",
            "response_hindi",
            "suggested_actions",
            "ticket_category",
            "ticket_priority",
            "requires_escalation",
            "priority",
            "status",
            "published_at",
            "published_by_email",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "status",
            "published_at",
            "published_by_email",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        keywords = attrs.get("trigger_keywords", getattr(self.instance, "trigger_keywords", []))
        actions = attrs.get("suggested_actions", getattr(self.instance, "suggested_actions", []))
        if not isinstance(keywords, list) or not all(isinstance(item, str) and item.strip() for item in keywords):
            raise serializers.ValidationError({"trigger_keywords": "Provide a list of non-empty keywords or phrases."})
        if not isinstance(actions, list) or not all(isinstance(item, str) and item.strip() for item in actions):
            raise serializers.ValidationError({"suggested_actions": "Provide a list of non-empty suggested actions."})
        return attrs
