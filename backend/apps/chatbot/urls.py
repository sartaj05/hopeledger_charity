from django.urls import path

from .views import (
    AdminChatbotKnowledgeListCreateAPIView,
    AdminChatbotKnowledgePublishAPIView,
    AdminChatbotKnowledgeUpdateAPIView,
    ChatbotAskAPIView,
)


app_name = "chatbot"

urlpatterns = [
    path("ask/", ChatbotAskAPIView.as_view(), name="ask"),
    path("admin/knowledge-base/", AdminChatbotKnowledgeListCreateAPIView.as_view(), name="admin_knowledge_base"),
    path("admin/knowledge-base/<int:pk>/", AdminChatbotKnowledgeUpdateAPIView.as_view(), name="admin_knowledge_update"),
    path("admin/knowledge-base/<int:pk>/publish/", AdminChatbotKnowledgePublishAPIView.as_view(), name="admin_knowledge_publish"),
]
